import { renderToStaticMarkup } from "react-dom/server"
import { expect, test } from "vitest"

import { Answer } from "@/components/answer"
import type { Citation } from "@/lib/bff"

const SITE = "https://ret.example/"
const LAW: Citation = {
  n: 1,
  url: "https://ret.example/dok/lta-2017-1002/#p2-stk2",
  page_title: "Funktionærloven",
  section_title: "§ 2, stk. 2",
  quote: "",
  status: "",
}

function render(text: string, citations: Citation[] = [LAW]) {
  const html = renderToStaticMarkup(
    <Answer
      text={text}
      citations={citations}
      siteUrl={SITE}
      onOpen={() => {}}
    />
  )
  return {
    html,
    hrefs: [...html.matchAll(/href="([^"]*)"/g)].map(([, href]) => href),
  }
}

const HOSTILE = [
  "[x](javascript:alert(1))",
  "[x](JaVaScRiPt:alert(1))",
  "[x](&#106;avascript:alert(1))",
  "[x](&#x6A;avascript&#x3A;alert(1))",
  "[x](java\tscript:alert(1))",
  "[x]( javascript:alert(1))",
  "[x](vbscript:msgbox(1))",
  "[x](data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==)",
  "[x](https://evil.example/)",
  "[x](https://ret.example/login)",
  "[ref][r]\n\n[r]: javascript:alert(2)",
  "![](https://evil.example/pixel.png)",
  "![x](javascript:alert(1))",
  '<a href="javascript:alert(1)">a</a>',
  "<img src=x onerror=alert(1)>",
  "<script>alert(1)</script>",
  "<https://evil.example/autolink>",
  "[[nested](javascript:x)](https://evil.example/)",
  "\\[x](javascript:alert(1))",
  "`[y](javascript:z)`",
  "| a | b |\n|:-|-:|\n| [x](javascript:1) | 2 |",
]

test.each(HOSTILE)("model text gives no element of its own: %s", (text) => {
  const { html, hrefs } = render(`${text}\n\nSe [1]`)
  expect(hrefs).toEqual([LAW.url, LAW.url])
  expect(html).not.toMatch(/<(img|script|iframe|style)/i)
  expect(html).not.toMatch(/<[^>]*\son\w+=/i)
})

test("a marker links to its citation and is named after the act and the locator", () => {
  const { html } = render("Tre måneder [1].")
  expect(html).toContain('aria-label="Kilde 1: Funktionærloven, § 2, stk. 2"')
  expect(html).not.toContain("[1]")
})

test("markers work in lists and bold text, and stay text in code", () => {
  const { html, hrefs } = render("- a [1]\n- **b [1]**\n- `c [1]`")
  expect(hrefs).toHaveLength(3)
  expect(html).toContain("<strong")
  expect(html).toMatch(/<code[^>]*>c \[1\]<\/code>/)
})

test("a marker without a citation, or with an address off the site, stays text", () => {
  const { html, hrefs } = render("A [1] B [2] C [3] D [4]", [
    LAW,
    { ...LAW, n: 2, url: "javascript:alert(1)//https://ret.example/" },
    { ...LAW, n: 3, url: "https://evil.example/", page_title: "Falsk" },
  ])
  expect(hrefs).toEqual([LAW.url, LAW.url])
  expect(html).toContain("B [2] C [3] D [4]")
  expect(html).toContain("Falsk")
  expect(html).not.toMatch(/javascript:|evil/)
})

test("the source list keeps the citation numbers and shows act and locator as text", () => {
  const { html } = render("x", [
    { ...LAW, page_title: "<b>Lov</b> [x](javascript:1)" },
    { ...LAW, n: 3, page_title: "Lejeloven", section_title: "Lejeloven" },
  ])
  expect(html).toContain("2 kilder")
  expect(html).toContain("&lt;b&gt;Lov&lt;/b&gt; [x](javascript:1)")
  expect(html).toContain("§ 2, stk. 2")
  expect(html.match(/role="listitem"/g)).toHaveLength(2)
  expect(html.match(/Lejeloven/g)).toHaveLength(1)
})

test("a source with a status shows a warning mark with the sentence", () => {
  const status = "Teksten er som udstedt og er ændret af 2 senere ændringslove."
  const { html } = render("x [1]", [
    { ...LAW, status },
    { ...LAW, n: 2 },
  ])
  expect(html.match(/lucide-triangle-alert/g)).toHaveLength(1)
  expect(html).toContain(status)
})
