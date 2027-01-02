import { Children, type MouseEvent, type ReactNode } from "react"
import { BookOpenTextIcon, TriangleAlertIcon } from "lucide-react"
import Markdown, { type Components } from "react-markdown"

import { buttonVariants } from "@/components/ui/button"
import {
  HoverCard,
  HoverCardContent,
  HoverCardTrigger,
} from "@/components/ui/hover-card"
import {
  Trace,
  TraceCollapsible,
  TraceCollapsibleContent,
  TraceCollapsibleTrigger,
  TraceIcon,
  TraceLine,
  TraceTitle,
} from "@/components/ui/trace"
import { citationHref, type Citation } from "@/lib/bff"
import { cn } from "@/lib/utils"
import { texts } from "@/texts"

const MARKER = /(\[\d{1,3}\])/

type Props = {
  text: string
  citations: Citation[]
  siteUrl: string
  onOpen: (url: string) => void
}

function locator({ page_title, section_title }: Citation) {
  return section_title === page_title ? "" : section_title
}

function label(citation: Citation) {
  return [citation.page_title, locator(citation)].filter(Boolean).join(", ")
}

function Status({ children }: { children: string }) {
  return (
    <span className="flex gap-1.5 text-foreground">
      <TriangleAlertIcon
        aria-hidden
        className="mt-0.5 size-4 shrink-0 text-destructive"
      />
      {children}
    </span>
  )
}

/** A plain click moves the site's page; a modified click keeps its browser meaning. */
function openOnSite(href: string, onOpen: Props["onOpen"]) {
  return {
    href,
    target: "_blank",
    rel: "noopener",
    onClick: (event: MouseEvent) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) {
        return
      }
      event.preventDefault()
      onOpen(href)
    },
  }
}

function InlineCitation({
  citation,
  href,
  onOpen,
}: {
  citation: Citation
  href: string
  onOpen: Props["onOpen"]
}) {
  return (
    <HoverCard>
      <HoverCardTrigger
        delay={200}
        closeDelay={100}
        className={buttonVariants({
          variant: "secondary",
          size: "xs",
          className:
            "mx-0.5 h-5 min-w-5 px-1 align-baseline tabular-nums hover:bg-primary/20",
        })}
        aria-label={texts.source(citation.n, label(citation))}
        {...openOnSite(href, onOpen)}
      >
        {citation.n}
      </HoverCardTrigger>
      <HoverCardContent
        side="top"
        className="flex w-72 max-w-[calc(100vw-2rem)] flex-col gap-1"
      >
        <div className="font-medium">{citation.page_title}</div>
        {locator(citation) && <div>{locator(citation)}</div>}
        {citation.quote && (
          <p className="line-clamp-5 text-muted-foreground">{citation.quote}</p>
        )}
        {citation.status && <Status>{citation.status}</Status>}
      </HoverCardContent>
    </HoverCard>
  )
}

function Sources({ citations, siteUrl, onOpen }: Omit<Props, "text">) {
  return (
    <Trace>
      <TraceCollapsible defaultOpen>
        <TraceCollapsibleTrigger>
          <TraceLine>
            <TraceIcon>
              <BookOpenTextIcon />
            </TraceIcon>
            <TraceTitle>{texts.sources(citations.length)}</TraceTitle>
          </TraceLine>
        </TraceCollapsibleTrigger>
        <TraceCollapsibleContent>
          <Trace role="list">
            {citations.map((citation) => {
              const href = citationHref(citation.url, siteUrl)
              const line = (
                <TraceLine className="items-baseline">
                  <span className="min-w-4 text-right tabular-nums">
                    {citation.n}
                  </span>
                  <span className="flex min-w-0 flex-col">
                    <TraceTitle
                      className={cn(
                        "whitespace-normal",
                        href && "text-primary hover:underline"
                      )}
                    >
                      {citation.page_title}
                    </TraceTitle>
                    {locator(citation) && <span>{locator(citation)}</span>}
                    {citation.status && <Status>{citation.status}</Status>}
                  </span>
                </TraceLine>
              )
              return (
                <div key={citation.n} role="listitem">
                  {href ? <a {...openOnSite(href, onOpen)}>{line}</a> : line}
                </div>
              )
            })}
          </Trace>
        </TraceCollapsibleContent>
      </TraceCollapsible>
    </Trace>
  )
}

export function Answer({ text, citations, siteUrl, onOpen }: Props) {
  function cite(children: ReactNode) {
    return Children.map(children, (child) =>
      typeof child !== "string"
        ? child
        : child.split(MARKER).map((part, index) => {
            const citation =
              MARKER.test(part) && citations.find(({ n }) => part === `[${n}]`)
            const href = citation && citationHref(citation.url, siteUrl)
            return href ? (
              <InlineCitation
                key={index}
                citation={citation}
                href={href}
                onOpen={onOpen}
              />
            ) : (
              part
            )
          })
    )
  }

  const heading: Components["h1"] = ({ children }) => (
    <p className="font-medium">{cite(children)}</p>
  )
  const components: Components = {
    p: ({ children }) => <p>{cite(children)}</p>,
    li: ({ children }) => <li>{cite(children)}</li>,
    strong: ({ children }) => (
      <strong className="font-semibold">{cite(children)}</strong>
    ),
    ul: ({ children }) => (
      <ul className="flex list-disc flex-col gap-1 pl-5">{children}</ul>
    ),
    ol: ({ children, start }) => (
      <ol start={start} className="flex list-decimal flex-col gap-1 pl-5">
        {children}
      </ol>
    ),
    code: ({ children }) => (
      <code className="rounded-sm bg-muted px-1 font-mono">{children}</code>
    ),
    h1: heading,
    h2: heading,
    h3: heading,
    h4: heading,
    h5: heading,
    h6: heading,
  }

  return (
    <>
      <div className="flex flex-col gap-3 leading-relaxed">
        <Markdown
          allowedElements={Object.keys(components)}
          unwrapDisallowed
          components={components}
        >
          {text}
        </Markdown>
      </div>
      {citations.length > 0 && (
        <Sources citations={citations} siteUrl={siteUrl} onOpen={onOpen} />
      )}
    </>
  )
}
