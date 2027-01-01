/*
 * LegalBot: pure helpers shared by the chat glue (legalbot-chat.mjs) and its unit tests
 * (tests/widget/render.test.mjs). No DOM, no globals.
 *
 * SECURITY. Deep Chat renders message text with remarkable (html:false) but replaces remarkable's
 * link check with `validateLink=()=>!0`, so ANY markdown link it parses becomes a live <a href>,
 * including javascript:, data: and vbscript: URLs. Model text is therefore never handed to it as
 * markdown. renderAnswer() first escapes every character that could open a link, image, autolink,
 * reference definition, raw HTML, entity or table (escapeMd), and only then inserts links that WE
 * build from citation URLs which passed safeHref(): http(s), on the docs site's origin and under
 * its path. Everything else stays plain text. Never pass {html} to Deep Chat and never enable
 * remarkable.html - this module is the only place that may produce link syntax.
 */

export const MAX_ANSWER_CHARS = 100000;
const MAX_SSE_BUFFER = 4 * 1024 * 1024;

// Backslash, link/image/reference brackets, autolink/HTML angle brackets, image "!", entities
// ("&#106;avascript:") and table pipes. remarkable un-escapes "\" + any ASCII punctuation to the
// literal character, so escaping costs nothing visible outside code spans.
const MD_SPECIAL = /[\\[\]<>!&|]/g;
export const escapeMd = (text) => String(text).replace(MD_SPECIAL, (c) => "\\" + c);
/** Inverse of escapeMd (exact for its output): recovers what the visitor typed. */
export const unescapeMd = (text) => String(text).replace(/\\([\\[\]<>!&|])/g, "$1");

/** Normalise an http(s) base URL to end with "/" (no query/fragment); "" if invalid. */
export function normalizeBase(value) {
  try {
    const url = new URL(String(value));
    if (url.protocol !== "http:" && url.protocol !== "https:") return "";
    url.search = url.hash = "";
    if (!url.pathname.endsWith("/")) url.pathname += "/";
    return url.href;
  } catch {
    return "";
  }
}

/**
 * The href for a citation URL, or null. Only absolute http(s) URLs under `docsBase` (same origin,
 * path prefix, no credentials) pass, and only if the serialised URL is safe inside a markdown link
 * destination. With `siteRoot` (the widget runs on the docs site itself) the docs-relative part is
 * re-rooted there, so citations also work on preview hosts.
 */
export function safeHref(raw, docsBase, siteRoot = null) {
  if (!docsBase || typeof raw !== "string" || !/^https?:\/\//i.test(raw)) return null;
  try {
    const base = new URL(docsBase);
    const url = new URL(raw);
    if (url.origin !== base.origin || url.username || url.password) return null;
    if (!url.pathname.startsWith(base.pathname)) return null;
    let href = url.href;
    if (siteRoot) {
      // "./" keeps a rest starting with "//" from becoming a protocol-relative (other-host) URL.
      const local = new URL("./" + url.pathname.slice(base.pathname.length) + url.search + url.hash, siteRoot);
      if (local.origin !== new URL(siteRoot).origin) return null;
      href = local.href;
    }
    // Characters that could end or alter a markdown link destination are never emitted.
    return /[\s<>()"'`\\[\]\u0000-\u001f\u007f]/.test(href) ? null : href;
  } catch {
    return null;
  }
}

/** A same-page fragment link ("#s9-2"), the other kind of href the glue may emit. */
export const safeFragment = (raw) => (typeof raw === "string" && /^#[A-Za-z0-9_\-.~%]{1,200}$/.test(raw) ? raw : null);

export function citationLabel(c) {
  const page = c.page_title || "Document";
  const label = c.section_title && c.section_title !== c.page_title ? `${page} › ${c.section_title}` : page;
  return label.replace(/\s+/g, " ").trim().slice(0, 300);
}

/**
 * Markdown for one assistant answer: the escaped model text with [n] markers linked to their
 * citation, followed by a "Sources" bullet list ("- [n] label"). `citations` maps n -> {url, page_title, section_title}.
 * opts: {docsBase, siteRoot, sourcesLabel, note}. `note` (stop/error text) is escaped too.
 */
export function renderAnswer(raw, citations, opts) {
  const hrefOf = (c) => (c ? safeHref(c.url, opts.docsBase, opts.siteRoot) : null);
  let md = escapeMd(String(raw).slice(0, MAX_ANSWER_CHARS));
  // After escaping, a model-written "[3]" reads "\[3\]". Only those markers can become links,
  // and only to a vetted citation URL; the link text stays the escaped "\[3\]".
  md = md.replace(/\\\[(\d{1,3})\\\]/g, (marker, n) => {
    const href = hrefOf(citations[n]);
    return href ? `[${marker}](${href})` : marker;
  });
  const sources = Object.keys(citations)
    .map(Number)
    .sort((a, b) => a - b)
    .map((n) => [n, citations[n], hrefOf(citations[n])])
    .filter(([, c]) => c);
  if (sources.length) {
    // A bullet list (<ul>) keeps the real citation numbers, which need not be contiguous.
    const lines = sources.map(([n, c, href]) => {
      const label = escapeMd(citationLabel(c));
      return href ? `- \\[${n}\\] [${label}](${href})` : `- \\[${n}\\] ${label}`;
    });
    md += `\n\n**${escapeMd(opts.sourcesLabel || "Sources")}**\n\n${lines.join("\n")}`;
  }
  if (opts.note) md += `\n\n_${escapeMd(opts.note).replace(/_/g, "\\_")}_`;
  return md;
}

/** Validate one citation event (CONTRACT §5 `citation`); returns a clean copy or null. */
export function cleanCitation(c) {
  if (!c || typeof c !== "object" || typeof c.url !== "string") return null;
  if (!Number.isInteger(c.n) || c.n < 1 || c.n > 999) return null;
  const clip = (v, max) => (typeof v === "string" ? v.slice(0, max) : "");
  return { n: c.n, url: c.url.slice(0, 2048), page_title: clip(c.page_title, 200), section_title: clip(c.section_title, 200) };
}

/**
 * Incremental text/event-stream parser (WHATWG rules for `event`, `data` and comment lines;
 * `id`/`retry` are ignored). feed(decodedText) returns the events completed by that text.
 */
export function createSSEParser() {
  let buffer = "";
  let eventType = "";
  let data = [];
  function onLine(line, out) {
    if (line === "") {
      if (data.length) out.push({ event: eventType || "message", data: data.join("\n") });
      eventType = "";
      data = [];
    } else if (line[0] !== ":") {
      const colon = line.indexOf(":");
      const field = colon < 0 ? line : line.slice(0, colon);
      const value = colon < 0 ? "" : line.slice(colon + 1).replace(/^ /, "");
      if (field === "event") eventType = value;
      else if (field === "data") data.push(value);
    }
  }
  return {
    feed(text) {
      const out = [];
      const eol = /\r\n|\r|\n/g;
      let start = 0;
      let m;
      buffer += text;
      while ((m = eol.exec(buffer))) {
        if (m[0] === "\r" && m.index === buffer.length - 1) break; // may be half of a split CRLF
        onLine(buffer.slice(start, m.index), out);
        start = eol.lastIndex;
      }
      buffer = buffer.slice(start);
      if (buffer.length > MAX_SSE_BUFFER) throw new Error("SSE line exceeds buffer limit");
      return out;
    },
  };
}

export function parseEventData(raw) {
  try {
    const value = JSON.parse(raw);
    return value && typeof value === "object" ? value : null;
  } catch {
    return null;
  }
}

/**
 * {message, retryAfter} for a refused request (non-SSE response). The BFF answers JSON
 * {message, retry_after} (CONTRACT §5); anything else falls back to a status-specific text.
 */
export function httpError(status, body, retryHeader, texts) {
  const b = body && typeof body === "object" ? body : {};
  const message = [b.message, b.detail].find((v) => typeof v === "string" && v.trim());
  const header = parseInt(retryHeader || "", 10);
  const retry = Number.isInteger(b.retry_after) ? b.retry_after : Number.isFinite(header) ? header : null;
  return {
    message: (message || texts.http[status] || (status >= 500 ? texts.unavailable : texts.generic)).slice(0, 300),
    retryAfter: retry && retry > 0 ? Math.min(retry, 86400) : null,
  };
}
