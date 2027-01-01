import { texts } from "@/texts"

const MAX_SSE_BUFFER = 4 * 1024 * 1024
const MAX_RETRY_SECONDS = 86400
const STAGES = ["searching", "reading", "reasoning", "writing"] as const

export type Stage = (typeof STAGES)[number]

export type Citation = {
  n: number
  url: string
  page_title: string
  section_title: string
  quote: string
  status: string
}

export type Turn = {
  id: string
  question: string
  answer: string
  citations: Citation[]
  status: "running" | "done" | "stopped" | "failed"
  stage?: Stage
  note?: string
}

export type BffEvent = { event: string; data: Record<string, unknown> }

export class BffError extends Error {
  readonly retryAfter: number | null

  constructor(message: string, retryAfter: number | null = null) {
    super(message)
    this.retryAfter = retryAfter
  }
}

export function parseCitation(value: unknown): Citation | null {
  if (!value || typeof value !== "object") return null
  const raw = value as Record<string, unknown>
  const { n, url } = raw
  if (typeof url !== "string" || !Number.isInteger(n)) return null
  if ((n as number) < 1 || (n as number) > 999) return null
  const text = (key: string, max: number) =>
    typeof raw[key] === "string"
      ? raw[key].replace(/\s+/g, " ").trim().slice(0, max)
      : ""
  return {
    n: n as number,
    url,
    page_title: text("page_title", 300),
    section_title: text("section_title", 300),
    quote: text("quote", 600),
    status: text("status", 300),
  }
}

/** The one link rule: an http(s) URL on the site's origin, under its path. */
export function citationHref(url: string, siteUrl: string): string | null {
  if (!/^https?:\/\//i.test(url)) return null
  try {
    const site = new URL(siteUrl)
    const target = new URL(url)
    if (target.origin !== site.origin) return null
    if (target.username || target.password) return null
    return target.pathname.startsWith(site.pathname) ? target.href : null
  } catch {
    return null
  }
}

/** Incremental `text/event-stream` parser: returns the events each chunk completes. */
export function createSseParser(): (chunk: string) => BffEvent[] {
  let buffer = ""
  let event = ""
  let data: string[] = []

  function dispatch(out: BffEvent[]) {
    if (data.length) {
      try {
        const value: unknown = JSON.parse(data.join("\n"))
        if (value && typeof value === "object") {
          out.push({
            event: event || "message",
            data: value as Record<string, unknown>,
          })
        }
      } catch {
        // A frame that is not JSON carries nothing the window can show.
      }
    }
    event = ""
    data = []
  }

  return (chunk) => {
    const out: BffEvent[] = []
    buffer += chunk
    // A final \r may be the first half of a \r\n that the next chunk completes.
    const lines = buffer.split(/\r\n|\n|\r(?!$)/)
    buffer = lines.pop() ?? ""
    if (buffer.length > MAX_SSE_BUFFER) throw new Error("SSE line too long")
    for (const line of lines) {
      if (line === "") dispatch(out)
      else if (line.startsWith("event:")) event = line.slice(6).trim()
      else if (line.startsWith("data:"))
        data.push(line.slice(5).replace(/^ /, ""))
    }
    return out
  }
}

export function applyEvent(turn: Turn, { event, data }: BffEvent): Turn {
  switch (event) {
    case "status": {
      const stage = STAGES.find((known) => known === data.stage)
      return stage ? { ...turn, stage } : turn
    }
    case "delta":
      return typeof data.text === "string"
        ? { ...turn, answer: turn.answer + data.text }
        : turn
    case "citation":
      return addCitations(turn, [data])
    case "done": {
      const done = addCitations(
        turn,
        Array.isArray(data.citations) ? data.citations : []
      )
      const answer = typeof data.answer === "string" ? data.answer : turn.answer
      return { ...done, answer, status: "done" }
    }
    default:
      return turn
  }
}

function addCitations(turn: Turn, values: unknown[]): Turn {
  const byNumber = new Map(turn.citations.map((c) => [c.n, c]))
  for (const value of values) {
    const citation = parseCitation(value)
    if (citation) byNumber.set(citation.n, citation)
  }
  const citations = [...byNumber.values()].sort((a, b) => a.n - b.n)
  return { ...turn, citations }
}

/** The error for an `error` event (status 0) or for a response that is not a stream. */
export function bffError(
  status: number,
  body: unknown,
  retryHeader: string | null = null
): BffError {
  const data = (body && typeof body === "object" ? body : {}) as Record<
    string,
    unknown
  >
  const message =
    typeof data.message === "string" && data.message.trim()
      ? data.message.slice(0, 300)
      : (texts.refused[status] ??
        (status >= 500 ? texts.unavailable : texts.failed))
  const retry = Number(data.retry_after ?? retryHeader)
  return new BffError(
    message,
    Number.isInteger(retry) && retry > 0
      ? Math.min(retry, MAX_RETRY_SECONDS)
      : null
  )
}

export async function loadConfig(signal: AbortSignal) {
  const response = await fetch("/api/config", {
    credentials: "omit",
    cache: "no-store",
    signal,
  })
  if (!response.ok) throw bffError(response.status, null)
  const { site_url, max_message_chars } = (await response.json()) as {
    site_url: string
    max_message_chars: number
  }
  return { siteUrl: new URL(site_url).href, maxChars: max_message_chars }
}

export async function* ask(
  message: string,
  conversation: string | null,
  signal: AbortSignal
): AsyncGenerator<BffEvent> {
  const response = await fetch("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "text/event-stream",
    },
    credentials: "omit",
    cache: "no-store",
    body: JSON.stringify({ message, conversation }),
    signal,
  })
  const type = response.headers.get("content-type") ?? ""
  if (!response.ok || !response.body || !type.includes("text/event-stream")) {
    throw bffError(
      response.status,
      await response.json().catch(() => null),
      response.headers.get("retry-after")
    )
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  const parse = createSseParser()
  try {
    for (;;) {
      const { value, done } = await reader.read()
      if (done) return
      yield* parse(value)
    }
  } finally {
    reader.cancel().catch(() => {})
  }
}
