import { afterEach, expect, test, vi } from "vitest"

import {
  applyEvent,
  ask,
  bffError,
  citationHref,
  createSseParser,
  parseCitation,
  type BffEvent,
  type Turn,
} from "@/lib/bff"

const SITE = "https://ret.example/"
const CITATION = {
  n: 1,
  url: "https://ret.example/dok/lta-2017-1002/#p2-stk2",
  page_title: "Funktionærloven",
  section_title: "§ 2, stk. 2",
  quote: "Opsigelse fra arbejdsgiverens side",
  status: "Teksten er som udstedt.",
}
const TURN: Turn = {
  id: "t",
  question: "?",
  answer: "",
  citations: [],
  status: "running",
}

afterEach(() => vi.unstubAllGlobals())

test("the parser joins events across chunks, CRLF, comments and multi-line data", () => {
  const parse = createSseParser()
  expect([
    ...parse('event: meta\r\ndata: {"conversation":"t1"}\r'),
    ...parse('\n\r\n: keepalive\n\nevent: delta\ndata: {"text":'),
    ...parse('"Hej"}\n\ndata: {"a":\ndata: 1}\n\n'),
  ]).toEqual([
    { event: "meta", data: { conversation: "t1" } },
    { event: "delta", data: { text: "Hej" } },
    { event: "message", data: { a: 1 } },
  ])
})

test("the parser drops frames that are not JSON objects", () => {
  expect(createSseParser()("data: nej\n\ndata: 42\n\ndata: null\n\n")).toEqual(
    []
  )
})

test("the parser refuses an endless line", () => {
  expect(() =>
    createSseParser()("data: " + "x".repeat(4 * 1024 * 1024))
  ).toThrow()
})

test("a turn collects stage, text and citations, and done is authoritative", () => {
  const events: BffEvent[] = [
    { event: "status", data: { stage: "searching" } },
    { event: "status", data: { stage: "unknown" } },
    { event: "citation", data: { ...CITATION, n: 2 } },
    { event: "delta", data: { text: "Tre " } },
    { event: "delta", data: { text: "måneder [1]" } },
  ]
  const streamed = events.reduce(applyEvent, TURN)
  expect(streamed).toMatchObject({
    stage: "searching",
    answer: "Tre måneder [1]",
    status: "running",
  })
  const done = applyEvent(streamed, {
    event: "done",
    data: { answer: "Seks måneder [1]", citations: [CITATION] },
  })
  expect(done).toMatchObject({ answer: "Seks måneder [1]", status: "done" })
  expect(done.citations.map((c) => c.n)).toEqual([1, 2])
})

test("only http(s) addresses under the site become links", () => {
  for (const url of [
    SITE,
    CITATION.url,
    "https://ret.example/da/s%C3%A6rlige/#x",
  ]) {
    expect(citationHref(url, SITE)).toBe(url)
  }
  for (const url of [
    "javascript:alert(1)",
    "JAVASCRIPT:alert(1)",
    " javascript:alert(1)",
    "java\tscript:alert(1)",
    "vbscript:x",
    "data:text/html,x",
    "blob:https://ret.example/x",
    "&#106;avascript:alert(1)",
    "//evil.example/",
    "/dok/x/",
    "https://evil.example/",
    "https://ret.example.evil.example/",
    "https://ret.example@evil.example/",
    "https://user:pw@ret.example/",
    "http://ret.example/",
    "https://ret.example:444/",
    "ftp://ret.example/",
    "",
  ]) {
    expect(citationHref(url, SITE), url).toBeNull()
  }
  expect(
    citationHref("https://ret.example/andet/", "https://ret.example/lov/")
  ).toBeNull()
  expect(
    citationHref(
      "https://ret.example/lov/../andet/",
      "https://ret.example/lov/"
    )
  ).toBeNull()
  expect(citationHref(CITATION.url, "")).toBeNull()
})

test("a citation needs a number and an address; its texts become one line", () => {
  expect(
    parseCitation({ ...CITATION, page_title: "a\n\n b", extra: 1 })
  ).toEqual({ ...CITATION, page_title: "a b" })
  for (const bad of [
    null,
    {},
    { n: 0, url: "x" },
    { n: 1000, url: "x" },
    { n: 1.5, url: "x" },
    { n: 1, url: 5 },
  ]) {
    expect(parseCitation(bad)).toBeNull()
  }
})

test("a refusal shows the BFF's message, else a text for its status", () => {
  const read = (...args: Parameters<typeof bffError>) => {
    const { message, retryAfter } = bffError(...args)
    return [message, retryAfter]
  }
  expect(read(429, { message: "For mange", retry_after: 30 })).toEqual([
    "For mange",
    30,
  ])
  expect(read(429, null, "12")).toEqual([
    "Der er stillet for mange spørgsmål lige nu.",
    12,
  ])
  expect(read(502, "<html>")).toEqual([
    "Assistenten er ikke tilgængelig lige nu. Prøv igen senere.",
    null,
  ])
  expect(read(400, {})).toEqual(["Noget gik galt. Prøv igen.", null])
  expect(read(429, { retry_after: 1e9 })[1]).toBe(86400)
  expect(read(429, { retry_after: -1 })[1]).toBeNull()
})

test("ask posts only the question and the conversation, and streams the events", async () => {
  const fetch = vi.fn(
    async () =>
      new Response('event: delta\ndata: {"text":"æ"}\n\n', {
        headers: { "content-type": "text/event-stream; charset=utf-8" },
      })
  )
  vi.stubGlobal("fetch", fetch)
  const events = []
  for await (const event of ask("Hvad?", "token", new AbortController().signal))
    events.push(event)
  expect(events).toEqual([{ event: "delta", data: { text: "æ" } }])
  const [url, init] = fetch.mock.calls[0] as unknown as [string, RequestInit]
  expect(url).toBe("/api/chat")
  expect(init.credentials).toBe("omit")
  expect(JSON.parse(init.body as string)).toEqual({
    message: "Hvad?",
    conversation: "token",
  })
})

test("ask turns an answer that is not a stream into an error", async () => {
  vi.stubGlobal("fetch", async () =>
    Response.json({ message: "Vent lidt.", retry_after: 7 }, { status: 429 })
  )
  await expect(
    ask("Hvad?", null, new AbortController().signal).next()
  ).rejects.toMatchObject({ message: "Vent lidt.", retryAfter: 7 })
})
