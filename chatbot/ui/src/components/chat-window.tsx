import { useEffect, useRef, useState, type FormEvent } from "react"
import { ArrowUpIcon, SquareIcon, SquarePenIcon, XIcon } from "lucide-react"

import { Answer } from "@/components/answer"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupTextarea,
} from "@/components/ui/input-group"
import { Marker, MarkerContent } from "@/components/ui/marker"
import { Message, MessageContent } from "@/components/ui/message"
import {
  MessageScroller,
  MessageScrollerButton,
  MessageScrollerContent,
  MessageScrollerItem,
  MessageScrollerProvider,
  MessageScrollerViewport,
} from "@/components/ui/message-scroller"
import { Spinner } from "@/components/ui/spinner"
import { TraceIcon, TraceLine, TraceTitle } from "@/components/ui/trace"
import { useChat } from "@/hooks/use-chat"
import type { Turn } from "@/lib/bff"
import type { ToSite } from "@/messages"
import { texts } from "@/texts"

function working({ stage }: Turn) {
  return stage ? texts.stages[stage] : texts.starting
}

function announcement(turn: Turn | undefined) {
  if (!turn) return ""
  if (turn.status === "running") return working(turn)
  return turn.note ?? texts.ready(turn.citations.length)
}

export function ChatWindow({
  siteUrl,
  maxChars,
  post,
}: {
  siteUrl: string
  maxChars: number
  post: (message: ToSite) => void
}) {
  const { turns, running, blocked, send, stop, reset } = useChat()
  const [text, setText] = useState("")
  const form = useRef<HTMLFormElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") post({ type: "close" })
    }
    addEventListener("keydown", onKeyDown)
    return () => removeEventListener("keydown", onKeyDown)
  }, [post])

  async function submit(question: string) {
    if (!question || running || blocked) return
    setText("")
    input.current?.focus()
    const answered = await send(question)
    if (!answered) setText((current) => current || question)
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    void submit(text.trim())
  }

  return (
    <main className="flex h-dvh flex-col">
      <header className="flex items-center gap-1 border-b px-4 py-2">
        <h1 className="mr-auto text-base font-medium">{texts.title}</h1>
        {turns.length > 0 && (
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              reset()
              input.current?.focus()
            }}
          >
            <SquarePenIcon data-icon="inline-start" />
            {texts.reset}
          </Button>
        )}
        <Button
          variant="ghost"
          size="icon"
          aria-label={texts.close}
          onClick={() => post({ type: "close" })}
        >
          <XIcon />
        </Button>
      </header>

      {turns.length === 0 ? (
        <Empty className="overflow-y-auto">
          <EmptyHeader>
            <EmptyTitle>{texts.emptyTitle}</EmptyTitle>
            <EmptyDescription>{texts.emptyText}</EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            {texts.suggestions.map((suggestion) => (
              <Button
                key={suggestion}
                variant="outline"
                className="h-auto w-full py-2 text-left whitespace-normal"
                disabled={blocked}
                onClick={() => void submit(suggestion)}
              >
                <span className="w-full">{suggestion}</span>
              </Button>
            ))}
          </EmptyContent>
        </Empty>
      ) : (
        <MessageScrollerProvider autoScroll defaultScrollPosition="end">
          <MessageScroller className="h-auto flex-1">
            <MessageScrollerViewport aria-label={texts.conversation}>
              <MessageScrollerContent aria-busy={running} className="p-4">
                {turns.flatMap((turn) => [
                  <MessageScrollerItem
                    key={`${turn.id}-question`}
                    messageId={`${turn.id}-question`}
                    scrollAnchor
                  >
                    <Message align="end">
                      <MessageContent>
                        <Bubble align="end">
                          <BubbleContent className="whitespace-pre-wrap">
                            {turn.question}
                          </BubbleContent>
                        </Bubble>
                      </MessageContent>
                    </Message>
                  </MessageScrollerItem>,
                  <MessageScrollerItem
                    key={`${turn.id}-answer`}
                    messageId={`${turn.id}-answer`}
                  >
                    <Message>
                      <MessageContent>
                        <Answer
                          text={turn.answer}
                          citations={turn.citations}
                          siteUrl={siteUrl}
                          onOpen={(url) => post({ type: "navigate", url })}
                        />
                        {turn.status === "running" && (
                          <TraceLine status="running">
                            <TraceIcon>
                              <Spinner />
                            </TraceIcon>
                            <TraceTitle>{working(turn)}</TraceTitle>
                          </TraceLine>
                        )}
                        {turn.note && (
                          <Marker>
                            <MarkerContent>{turn.note}</MarkerContent>
                          </Marker>
                        )}
                      </MessageContent>
                    </Message>
                  </MessageScrollerItem>,
                ])}
              </MessageScrollerContent>
            </MessageScrollerViewport>
            <MessageScrollerButton aria-label={texts.toEnd} />
          </MessageScroller>
        </MessageScrollerProvider>
      )}

      <form
        ref={form}
        onSubmit={onSubmit}
        className="flex flex-col gap-2 border-t p-3"
      >
        <InputGroup>
          <InputGroupTextarea
            ref={input}
            value={text}
            maxLength={maxChars}
            rows={1}
            className="max-h-40 min-h-10"
            aria-label={texts.placeholder}
            placeholder={texts.placeholder}
            onChange={(event) => setText(event.target.value)}
            onKeyDown={(event) => {
              if (
                event.key === "Enter" &&
                !event.shiftKey &&
                !event.nativeEvent.isComposing
              ) {
                event.preventDefault()
                form.current?.requestSubmit()
              }
            }}
          />
          <InputGroupAddon align="inline-end" className="self-end">
            {running ? (
              <InputGroupButton
                key="stop"
                size="icon-sm"
                variant="secondary"
                aria-label={texts.stop}
                onClick={stop}
              >
                <SquareIcon />
              </InputGroupButton>
            ) : (
              <InputGroupButton
                key="send"
                type="submit"
                size="icon-sm"
                variant="default"
                aria-label={texts.send}
                disabled={blocked || !text.trim()}
              >
                <ArrowUpIcon />
              </InputGroupButton>
            )}
          </InputGroupAddon>
        </InputGroup>
        <p className="text-xs text-muted-foreground">{texts.disclaimer}</p>
      </form>

      <p role="status" className="sr-only">
        {announcement(turns.at(-1))}
      </p>
    </main>
  )
}
