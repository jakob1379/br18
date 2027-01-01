import { useEffect, useRef, useState } from "react"

import { applyEvent, ask, bffError, BffError, type Turn } from "@/lib/bff"
import { texts } from "@/texts"

const STORAGE_KEY = "legalbot:chat"
const MAX_TURNS = 20

type Chat = { conversation: string | null; turns: Turn[] }

function load(): Chat {
  try {
    const saved = JSON.parse(
      sessionStorage.getItem(STORAGE_KEY) ?? "null"
    ) as Chat | null
    if (saved && Array.isArray(saved.turns)) {
      return {
        ...saved,
        turns: saved.turns.map((turn) =>
          turn.status === "running"
            ? { ...turn, status: "failed", note: texts.interrupted }
            : turn
        ),
      }
    }
  } catch {
    // Blocked or damaged storage: start a new conversation.
  }
  return { conversation: null, turns: [] }
}

export function useChat() {
  const [chat, setChat] = useState(load)
  const [blocked, setBlocked] = useState(false)
  const controller = useRef<AbortController>(null)
  const running = chat.turns.at(-1)?.status === "running"

  useEffect(() => {
    try {
      sessionStorage.setItem(STORAGE_KEY, JSON.stringify(chat))
    } catch {
      // The conversation still works; it is only lost on the next page load.
    }
  }, [chat])

  /** Resolves to false when the question got no answer and may be asked again. */
  async function send(question: string): Promise<boolean> {
    const { signal } = (controller.current = new AbortController())
    const turn: Turn = {
      id: crypto.randomUUID(),
      question,
      answer: "",
      citations: [],
      status: "running",
    }
    const update = (change: (turn: Turn) => Turn) =>
      setChat((chat) => ({
        ...chat,
        turns: chat.turns.map((t) => (t.id === turn.id ? change(t) : t)),
      }))

    setChat((chat) => ({
      ...chat,
      turns: [...chat.turns, turn].slice(-MAX_TURNS),
    }))
    try {
      for await (const event of ask(question, chat.conversation, signal)) {
        if (signal.aborted) break
        if (event.event === "error") throw bffError(0, event.data)
        const { conversation } = event.data
        if (event.event === "meta" && typeof conversation === "string") {
          setChat((chat) => ({ ...chat, conversation }))
        }
        update((turn) => applyEvent(turn, event))
        if (event.event === "done") return true
      }
      if (!signal.aborted) throw new BffError(texts.interrupted)
    } catch (error) {
      if (!signal.aborted) {
        const { message, retryAfter } =
          error instanceof BffError ? error : new BffError(texts.offline)
        const note = message + (retryAfter ? texts.retryIn(retryAfter) : "")
        update((turn) => ({ ...turn, status: "failed", note }))
        if (retryAfter) {
          setBlocked(true)
          setTimeout(() => setBlocked(false), retryAfter * 1000)
        }
        return false
      }
    }
    update((turn) => ({ ...turn, status: "stopped", note: texts.stopped }))
    return true
  }

  return {
    turns: chat.turns,
    running,
    blocked,
    send,
    stop: () => controller.current?.abort(),
    reset: () => {
      controller.current?.abort()
      setChat({ conversation: null, turns: [] })
    },
  }
}
