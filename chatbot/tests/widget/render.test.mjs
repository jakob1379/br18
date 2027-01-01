// Unit tests for docs-site/docs/assets/legalbot-render.mjs, the pure escape/link/SSE helpers of the
// Deep Chat glue. Run: node --test tests/widget/*.test.mjs
//
// Deep Chat 2.5.1 renders markdown with remarkable but disables its link check
// (`validateLink=()=>!0`), so every link the markdown parser sees becomes a live <a href>. These tests
// therefore check the markdown we hand over: model text must not contain ANY link/image/HTML syntax
// after escaping, and the only links are the ones renderAnswer builds from allowlisted citations.
// unescaped()/linksIn() are conservative scanners for unescaped syntax; the real renderer is
// exercised in a browser by tests/widget/smoke.mjs (hostile model output, CSP, clicks).
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import {
  citationLabel, cleanCitation, createSSEParser, escapeMd, httpError, normalizeBase, parseEventData,
  renderAnswer, safeFragment, safeHref, unescapeMd,
} from "../../docs-site/docs/assets/legalbot-render.mjs";

const DOCS = "https://docs.example/";
const OPTS = { docsBase: DOCS, siteRoot: null, sourcesLabel: "Sources" };
const MSA = { n: 1, url: "https://docs.example/contracts/msa/#s9-2", page_title: "Master Services Agreement", section_title: "§ 9.2 Cap" };

/** Characters of `md` that markdown would treat as syntax: those not preceded by an odd number of
 * backslashes. Returns the unescaped "[" "<" "!" "&" "|" positions' characters. */
function unescaped(md, chars = "[<!&|]") {
  const out = [];
  for (let i = 0; i < md.length; i++) {
    if (!chars.includes(md[i])) continue;
    let k = 0;
    for (let j = i - 1; j >= 0 && md[j] === "\\"; j--) k++;
    if (k % 2 === 0) out.push(md[i]);
  }
  return out;
}
/** Hrefs of inline links [text](href) that start at an unescaped "[". */
function linksIn(md) {
  const hrefs = [];
  const re = /\[((?:\\.|[^\]\\[])*)\]\(([^)\s]*)\)/y;
  for (let i = 0; i < md.length; i++) {
    if (md[i] !== "[") continue;
    let k = 0;
    for (let j = i - 1; j >= 0 && md[j] === "\\"; j--) k++;
    if (k % 2) continue;
    re.lastIndex = i;
    const m = re.exec(md);
    if (m) hrefs.push(m[2]);
  }
  return hrefs;
}

const NASTY = [
  "[x](javascript:alert(1))",
  "[x](JaVaScRiPt:alert(1))",
  "[x](&#106;avascript:alert(1))",
  "[x](&#x6A;avascript&#x3A;alert(1))",
  "[x](java\tscript:alert(1))",
  "[x](java\u0000script:alert(1))",
  "[x]( javascript:alert(1))",
  "[x](vbscript:msgbox(1))",
  "[x](data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==)",
  "[x](https://evil.example/)",
  "[ref][r]\n\n[r]: javascript:alert(2)",
  "[r]\n\n[r]: https://evil.example/",
  "![](https://evil.example/pixel.png)",
  "![x](javascript:alert(1))",
  '<a href="javascript:alert(1)">a</a>',
  "<img src=x onerror=alert(1)>",
  "<script>alert(1)</script>",
  "<https://evil.example/autolink>",
  "<javascript:alert(1)>",
  "[[nested](javascript:x)](https://evil.example/)",
  "\\[x](javascript:alert(1))",
  "\\\\[x](javascript:alert(1))",
  "\\\\\\[x](javascript:alert(1))",
  "`code` [x](javascript:alert(1)) `[y](javascript:z)`",
  "| a | b |\n|:-|-:|\n| [x](javascript:1) | 2 |",
  "[1](javascript:alert(1)) [1]",
];

test("escapeMd: no markdown/HTML syntax survives in model text", () => {
  for (const s of NASTY) {
    const md = escapeMd(s);
    assert.deepEqual(unescaped(md), [], `${JSON.stringify(s)} -> ${md}`);
    assert.deepEqual(linksIn(md), [], s);
  }
});

test("escapeMd / unescapeMd round-trip exactly", () => {
  for (const s of [...NASTY, "plain", "a & b | c!", "\\", "\\\\["]) assert.equal(unescapeMd(escapeMd(s)), s);
});

test("renderAnswer: hostile model text yields only allowlisted citation links", () => {
  for (const s of NASTY) {
    const md = renderAnswer(`${s} see [1]`, { 1: MSA }, OPTS);
    const links = linksIn(md);
    assert.ok(links.length >= 2, md); // marker + sources entry
    assert.ok(links.every((h) => h === MSA.url), `${s}: ${links}`);
    // Outside the links we inserted, nothing is unescaped.
    const stripped = md.replace(/\[\\\[1\\\]\]\(https:\/\/docs\.example\/contracts\/msa\/#s9-2\)/g, "")
      .replace(/\[[^\]]*\]\(https:\/\/docs\.example\/contracts\/msa\/#s9-2\)/g, "");
    assert.deepEqual(unescaped(stripped), [], md);
  }
});

test("renderAnswer: markers link to their citation; unknown or unsafe ones stay text", () => {
  const cites = {
    1: MSA,
    2: { n: 2, url: "javascript:alert(1)//https://docs.example/", page_title: "x" },
    3: { n: 3, url: "https://evil.example/contracts/msa/", page_title: "evil" },
    4: { n: 4, url: "data:text/html,<script>alert(1)</script>", page_title: "d" },
  };
  const md = renderAnswer("A [1] B [2] C [3] D [4] E [5]", cites, OPTS);
  assert.ok(md.startsWith("A [\\[1\\]](https://docs.example/contracts/msa/#s9-2) B \\[2\\] C \\[3\\] D \\[4\\] E \\[5\\]"), md);
  assert.deepEqual(linksIn(md), [MSA.url, MSA.url]);
  assert.match(md, /\*\*Sources\*\*/);
  assert.match(md, /\\\[3\\\] evil$/m, "unsafe source listed as plain text");
});

test("renderAnswer: labels and notes are escaped; sources sorted", () => {
  const evil = { n: 2, url: "https://docs.example/a/", page_title: "[x](javascript:1) <img onerror=1>", section_title: "" };
  const md = renderAnswer("t", { 2: evil, 1: MSA }, { ...OPTS, note: "Stopped [x](javascript:1)_" });
  assert.deepEqual(linksIn(md), [MSA.url, "https://docs.example/a/"]);
  assert.ok(md.indexOf("\\[1\\]") < md.indexOf("\\[2\\]"));
  assert.ok(md.endsWith("_Stopped \\[x\\](javascript:1)\\__"), md);
});

test("renderAnswer: Sources is a bullet list keeping the real citation numbers", () => {
  const sla = { n: 3, url: "https://docs.example/policies/sla/", page_title: "SLA", section_title: "" };
  const md = renderAnswer("x [1] y [3]", { 3: sla, 1: MSA }, OPTS);
  const tail = md.slice(md.indexOf("**Sources**"));
  assert.equal(tail, "**Sources**\n\n- \\[1\\] [Master Services Agreement › § 9.2 Cap](https://docs.example/contracts/msa/#s9-2)\n"
    + "- \\[3\\] [SLA](https://docs.example/policies/sla/)");
});

test("renderAnswer: same-site mode re-roots citation URLs on the current site", () => {
  const md = renderAnswer("[1]", { 1: MSA }, { ...OPTS, siteRoot: "http://localhost:8000/" });
  assert.deepEqual(linksIn(md), ["http://localhost:8000/contracts/msa/#s9-2", "http://localhost:8000/contracts/msa/#s9-2"]);
});

test("renderAnswer: without a docs base nothing is linked", () => {
  const md = renderAnswer("[1]", { 1: MSA }, { ...OPTS, docsBase: "" });
  assert.deepEqual(linksIn(md), []);
});

test("safeHref: allowlist of http(s) URLs under the docs base", () => {
  const ok = ["https://docs.example/", "https://docs.example/contracts/msa/#s9-2", "https://docs.example/da/s%C3%A6rlige/#x"];
  for (const u of ok) assert.equal(safeHref(u, DOCS), new URL(u).href, u);
  const bad = [
    "javascript:alert(1)", "JAVASCRIPT:alert(1)", " javascript:alert(1)", "java\tscript:alert(1)", "vbscript:x",
    "data:text/html,x", "&#106;avascript:alert(1)", "//evil.example/", "/contracts/msa/", "contracts/msa/",
    "https://evil.example/", "https://docs.example.evil.example/", "https://docs.example@evil.example/",
    "https://user:pw@docs.example/", "http://docs.example/", "https://docs.example:444/", "ftp://docs.example/",
    "https://docs.example/a(b)", "https://docs.example/a'b", null, 42, "",
  ];
  for (const u of bad) assert.equal(safeHref(u, DOCS), null, String(u));
  assert.equal(safeHref("https://docs.example/other/", "https://docs.example/legal/"), null, "path prefix");
  assert.equal(safeHref("https://docs.example/a\\b", DOCS), "https://docs.example/a/b", "WHATWG URL normalises the backslash");
  assert.equal(safeHref(MSA.url, ""), null);
});

test("safeHref: re-rooting cannot escape the site root", () => {
  assert.equal(safeHref("https://docs.example//evil.example/x", DOCS, "http://localhost:8000/"), "http://localhost:8000//evil.example/x");
  assert.equal(safeHref("https://docs.example/a/", DOCS, "http://localhost:8000/sub/"), "http://localhost:8000/sub/a/");
});

test("safeFragment: only plain same-page fragments", () => {
  assert.equal(safeFragment("#s9-2"), "#s9-2");
  for (const f of ["#", "s9-2", "#a b", "#a)", "javascript:#x", "#<x>", null]) assert.equal(safeFragment(f), null, String(f));
});

test("normalizeBase", () => {
  assert.equal(normalizeBase("https://docs.example"), DOCS);
  assert.equal(normalizeBase("https://docs.example/legal?x#y"), "https://docs.example/legal/");
  assert.equal(normalizeBase("javascript:alert(1)"), "");
  assert.equal(normalizeBase("not a url"), "");
});

test("citationLabel and cleanCitation", () => {
  assert.equal(citationLabel(MSA), "Master Services Agreement › § 9.2 Cap");
  assert.equal(citationLabel({ page_title: "P", section_title: "P" }), "P");
  assert.equal(citationLabel({ page_title: "a\n\nb" }), "a b");
  assert.deepEqual(cleanCitation({ ...MSA, quote: "q", extra: 1 }), { n: 1, url: MSA.url, page_title: MSA.page_title, section_title: MSA.section_title });
  for (const c of [null, {}, { n: 0, url: "x" }, { n: 1000, url: "x" }, { n: 1.5, url: "x" }, { n: 1, url: 5 }]) assert.equal(cleanCitation(c), null);
});

test("SSE: events across chunk boundaries, CRLF, comments, multi-line data", () => {
  const p = createSSEParser();
  const events = [
    ...p.feed('event: meta\r\ndata: {"conversation":"t1"}\r'),
    ...p.feed('\n\r\n: keepalive\n\nevent: delta\ndata: {"text":'),
    ...p.feed('"Hi"}\n\ndata: a\ndata: b\n\n'),
  ];
  assert.deepEqual(events, [
    { event: "meta", data: '{"conversation":"t1"}' },
    { event: "delta", data: '{"text":"Hi"}' },
    { event: "message", data: "a\nb" },
  ]);
  assert.deepEqual(parseEventData(events[1].data), { text: "Hi" });
  assert.equal(parseEventData("not json"), null);
  assert.equal(parseEventData("42"), null);
});

test("SSE: an endless line is refused", () => {
  const p = createSSEParser();
  assert.throws(() => p.feed("data: " + "x".repeat(4 * 1024 * 1024 + 10)));
});

test("httpError: BFF JSON, Retry-After header, status fallbacks", () => {
  const T = { http: { 403: "forbidden", 429: "slow down" }, generic: "generic", unavailable: "unavailable" };
  assert.deepEqual(httpError(429, { message: "Too many", retry_after: 30 }, null, T), { message: "Too many", retryAfter: 30 });
  assert.deepEqual(httpError(429, null, "12", T), { message: "slow down", retryAfter: 12 });
  assert.deepEqual(httpError(403, { message: "Please complete the verification challenge.", retry_after: null }, null, T),
    { message: "Please complete the verification challenge.", retryAfter: null });
  assert.deepEqual(httpError(502, "<html>", null, T), { message: "unavailable", retryAfter: null });
  assert.deepEqual(httpError(400, {}, null, T), { message: "generic", retryAfter: null });
  assert.equal(httpError(429, { retry_after: 10 ** 9 }, null, T).retryAfter, 86400);
  assert.equal(httpError(429, { retry_after: -1 }, null, T).retryAfter, null);
});

// ------------------------------------------------------------------- static guards on the glue

const asset = (name) => readFileSync(new URL(`../../docs-site/docs/assets/${name}`, import.meta.url), "utf8");

test("glue: never hands HTML to Deep Chat, never enables remarkable html, always sets fontFamily", () => {
  const glue = asset("legalbot-chat.mjs");
  assert.doesNotMatch(glue, /\bhtml\s*:/, "no {html: ...} message or remarkable html option");
  assert.doesNotMatch(glue, /innerHTML|insertAdjacentHTML|outerHTML/);
  assert.match(glue, /fontFamily: "inherit"/);
  assert.match(glue, /typographer: false/);
  assert.match(glue, /browserStorage: false/);
  assert.doesNotMatch(glue, /\bauxiliaryStyle\b/, "would inject a <style> element (CSP)");
});

test("loader: classic script, lazy import only, static shell", () => {
  const loader = asset("legalbot-widget.js");
  assert.doesNotMatch(loader, /^\s*(import|export)\s/m, "must stay a classic script");
  assert.match(loader, /import\(new URL\("legalbot-chat\.mjs"/);
  assert.doesNotMatch(loader, /deepChat\.bundle/, "the bundle is loaded by the glue, on first open");
  assert.equal((loader.match(/innerHTML/g) || []).length, 1, "only the static SHELL");
});

test("single source: the widget lives only under docs-site/docs/assets", () => {
  for (const old of ["../../widget/legalbot-widget.js", "../../widget/legalbot.css"]) {
    assert.throws(() => readFileSync(new URL(old, import.meta.url)), /ENOENT/);
  }
});
