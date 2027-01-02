# Build contract (internal: interfaces between PoC components)

Ground truth for WeKnora/Zensical behaviour: `RESEARCH-weknora-zensical.md` (verified against
WeKnora v0.9.1 `cf7befb` and Zensical 0.1.7 source). Read it before touching integration code.

Python ≥3.11, one package `legalbot` under `src/legalbot/`, managed with `uv` (`pyproject.toml`
in `chatbot/`). Deps: fastapi, uvicorn[standard], httpx, markdown, pymdown-extensions.
Dev deps: pytest, pytest-asyncio (asyncio_mode=auto), zensical==0.1.7.
All commands run from `chatbot/`. Tests: `uv run pytest -q`.

## Layout (owner in brackets)

```
chatbot/
  pyproject.toml, README.md                [integrator]
  docs-site/zensical.toml                  [docs]
  docs-site/docs/**.md                     [docs]   fictional legal corpus, explicit {#ids}
  docs-site/zensical.toml extra_javascript [widget] loads the chat window's loader from the BFF on every page
  ui/                                      [widget] the chat window (Vite, React, shadcn/ui), its loader and tests
  src/legalbot/chat_ui.py                  [widget] the BFF plus the built window under /chat/
  src/legalbot/anchors.py                  [anchors]
  src/legalbot/legoleze.py                 [anchors]  CLI: python -m legalbot.legoleze, the map of the law texts
  corpus/                                  [anchors]  lists of legoleze texts to ingest
  src/legalbot/resolver.py                 [bff]
  src/legalbot/sse.py                      [bff]
  src/legalbot/weknora.py                  [weknora]  async httpx client (API-key + embed modes)
  src/legalbot/ingest.py                   [weknora]  CLI: python -m legalbot.ingest
  src/legalbot/bootstrap.py                [weknora]  CLI: python -m legalbot.bootstrap
  src/legalbot/settings.py                 [bff]
  src/legalbot/bff/app.py (+ modules)      [bff]      FastAPI public gateway
  src/legalbot/mock/fake_weknora.py        [mock]     FastAPI fake of WeKnora endpoints used here
  src/legalbot/mock/fake_llm.py            [mock]     OpenAI-compatible fake LLM + embeddings
  scripts/demo_legoleze.sh                 [integrator] the whole stack over the legoleze texts (README)
  scripts/serve_static.py, csp_header.py   [integrator] the built site with the loader tag and its CSP
  eval/                                    [integrator] questions, runner (`POST /api/chat`), grader, search check
                                                      (`POST /api/v1/knowledge-search`, `retrieve` key)
  deploy/compose.yaml, deploy/Caddyfile, deploy/env.example  [integrator]
  tests/test_*.py                          [each owner tests their module]
```

## 1. Anchor map (`legalbot.anchors`)  — schema `anchor_map.json`

```json
{"version": 1, "site_url": "https://docs.example/", "built_at": "...",
 "pages": [{
   "src": "contracts/msa.md",               // relative to docs_dir, POSIX
   "page_url": "contracts/msa/",            // relative to site_url, exactly as search.json
   "title": "Master Services Agreement",
   "upload_name": "contracts/msa.md",       // WeKnora fileName (folder path preserved)
   "text": "...",                            // EXACT bytes uploaded to WeKnora (front matter stripped, UTF-8, no BOM)
   "sha256": "<hex of text utf-8>",
   "sections": [{"id": "s9-2", "level": 2, "title": "§ 9.2 Cap on Liability",
                 "start": 1234, "end": 2345}]   // [start,end) in Unicode code points (runes) of `text`
                                                  // a section spans from its heading line to the next heading of ANY level
 }]}
```

- `build_anchor_map(docs_dir, site_dir, site_url, config_path) -> dict` and CLI
  `python -m legalbot.anchors --docs docs-site/docs --site docs-site/site --config docs-site/zensical.toml --out build/anchor_map.json`.
- Heading ids: explicit `{#id}` wins; else compute with the SAME slugify + `_N` dedup as the
  Python-Markdown `toc` extension configured in zensical.toml (default `markdown.extensions.toc.slugify`).
  Prefer obtaining ids by actually running Python-Markdown with the site's extension config on the
  text and reading `md.toc_tokens`, then aligning them in order to ATX headings found by a scanner
  that skips fenced code. The H1 / first section maps to the bare page URL (no fragment): record it with `"id": ""`.
- MUST validate: every `page_url#id` (or bare page_url for id "") exists in `site/search.json`
  `items[].location`. Raise `AnchorMismatch` listing all misses (CI fails).
- Helper: `section_for_span(page, start, end) -> section` (largest code-point overlap, tie → earliest)
  and `section_for_offset(page, offset)`; `find_text(page, snippet) -> offset|None` (whitespace-
  normalised search, used as a fallback when locators are missing).
- `deep_link(site_url, page_url, id) -> str`: absolute URL; fragment percent-encoded if non-ASCII.

### Legoleze law texts (`legalbot.legoleze`)

`python -m legalbot.legoleze --build <legoleze/web/build> --corpus corpus/legoleze-200.tsv --out
build/anchor_map.json [--site-url URL] [--max-failed 0.02]` writes the same schema, with these differences:

- `text` is an H1 `# <short title> (<number> af <date>)` plus the snippet `tekst/dok/<id>.md` as plain
  text. Footnote marks are left out of the sentences; each footnote is a section of its own (`fn:n1`).
- Subsections, numbers and letters (`<span id="p1-stk2">`) are sections below their paragraph, so a
  paragraph section with subsections holds only its heading line. The text before the first heading is `tekst`.
- `sections[].title` is the locator to show: `§ 1, stk. 2, nr. 1`; `Lov nr. 347 af 6. juni 1991, § 3` for
  the commencement provisions of an amending act. Two sections may share a title (`p5` and `p5-stk1` are
  both `§ 5` when the paragraph has one subsection).
- Text after a list of numbers that is not part of the list is a second section with the `id` and `title`
  of the provision that holds the list, one level below it. So `id` is not unique within a page.
- `pages[].act` is `{"short_title", "document_type", "number", "date"}`; ingest also sends it as
  model-visible `custom_metadata`. `status` is there only when the page has warning boxes above the text:
  "Teksten er som udstedt og er ændret af 2 senere ændringslove, som ikke er indarbejdet." Any other
  warning ("Ophæves 01-07-2027") is passed on in its own words. `status` is not part of `text`. Without it
  the text is not proven up to date: the site's list of later amendments is not complete.
- `failed` maps each text left out to its reasons. Ids and texts are checked against the built HTML,
  not against `search.json`.

## 2. Anchor store (`build/anchor_store.json`, written by ingest, read by BFF)

```json
{"version": 1, "site_url": "...", "kb_id": "...",
 "knowledge": {"<knowledge_id>": {"src": "contracts/msa.md", "sha256": "..."}},
 "pages": {"contracts/msa.md": <page object from anchor_map>}}
```
Old knowledge_ids are kept (marked `"retired": true`) so historical citations still resolve.

## 3. WeKnora client (`legalbot.weknora`)

`class WeKnoraClient(base_url, api_key=None, timeout=...)` async, httpx. Methods used by others:
- `create_session(title) -> session_id`
- `agent_chat(session_id, payload: dict) -> AsyncIterator[dict]` — yields parsed StreamResponse JSON objects (one per SSE `data:`), line buffer ≥ 4 MiB, ignores heartbeats.
- `get_chunk(chunk_id) -> dict|None` (`GET /api/v1/chunks/by-id/:id`)
- `load_messages(session_id, limit=5) -> list[dict]`
- ingest/admin: `list_models`, `create_model`, `update_model`, `set_model_api_key`, `create_kb`, `get_kb`, `upload_markdown(kb_id, upload_name, text, metadata: dict[str,str], process_config=None) -> knowledge`, `get_knowledge`, `delete_knowledge`, `create_agent`, `update_agent`, `create_embed_channel`, …
`class EmbedClient(base_url, channel_id, publish_token, origin)` — same chat surface over
`/api/v1/embed/:channel_id/...`: `exchange()`, `create_session() -> (id, sig)`,
`agent_chat(session_id, sig, payload, client_ip)`, `get_chunk(chunk_id, ...)`, `load_messages(...)`.
Both expose a common protocol `ChatUpstream` with: `async new_conversation() -> UpstreamConv`,
`stream(conv, query, client_ip) -> AsyncIterator[dict]`, `get_chunk(conv, chunk_id)`, `load_messages(conv)`.
`UpstreamConv` is a small dataclass `{session_id: str, sig: str|None}` (JSON-serialisable).
The BFF hard-codes `agent_id`, `knowledge_base_ids`, `web_search_enabled=false`, `agent_enabled=true`,
`channel="api"` (apikey mode); in embed mode the channel forces agent/KB. Never forward client fields.

## 4. Resolver (`legalbot.resolver`)

```python
class CitationResolver:
    def __init__(self, store: AnchorStore, site_url: str): ...
    def add_refs(self, refs: list[dict]) -> None          # SearchResult dicts or tool_result rows
    async def resolve(self, chunk_id, kb_doc_title, fetch_chunk, claim="") -> Citation | None
@dataclass Citation: n:int, url:str, page_title:str, section_title:str, section_id:str, quote:str, status:str, knowledge_id:str, chunk_id:str
class CitationRewriter:  # streaming: feed answer deltas, get safe text out
    def feed(self, delta:str) -> list[Event]   # holds back partial "<kb" / "<web" tags across deltas
    def flush(self) -> list[Event]
```
Rewrites `<kb doc=".." chunk_id=".." kb_id=".." />` → `[n]` (same chunk/section → same n) and
emits a `citation` event the first time n is used. `<web .../>` tags are dropped (web search is off).
Resolution order: refs[].id → refs[].sub_chunk_id[] → fetch_chunk. Span choice
(`record_spans`): `start_at`/`end_at` when that slice equals the content (exact) → text
`source_locators` (type=="text") intersected with the content occurrence they overlap most →
`start_at`/`end_at` unverified (no content) → first `find_text(content)` hit; then
`section_for_spans` (drop <20 % edge tails, lowest common ancestor). Without a page:
`metadata.page_url` → page URL without fragment. Only emit URLs that start with `site_url`.
Offsets are trusted only when the knowledge entry's `sha256` equals the page's; otherwise
(retired or stale knowledge) the chunk is located by its content alone. The provision the claim (the
sentence before the tag) names wins when the page has it and the span touches it; of several names, the
smallest provision that holds them all (a closing "(§ 21, stk. 2)" is the source and wins over other names).
Then the section of the span that matches the claim distinctively; otherwise the geometric rule above
applies. A claim that only repeats an act's `status` (§ 1) gets no marker, and the same `[n]` is not
printed twice in a row. A shared `n` keeps the first citation announced, so
`done.citations` equals the streamed `citation` events. `quote` is plain text (markdown stripped),
cut at word boundaries with `…`, centred on the claim. A tag that cannot be resolved is not
announced live and becomes `[kilde ikke tilgængelig]` in `done.answer`.

## 5. BFF public API (`legalbot.bff.app:app`)

- `POST /api/chat` body `{"message": str (1..2000 chars), "conversation": str|null}` →
  `text/event-stream`, each frame `event: <type>\ndata: <json>\n\n`:
  - `meta` `{"conversation": "<opaque signed token>", "disclaimer": "..."}`
  - `status` `{"stage": "searching"|"reading"|"reasoning"|"writing"}` (no tool args, no thinking text)
  - `delta` `{"text": "..."}` (markdown with `[n]` markers; no `<kb>` tags ever)
  - `citation` `{"n":1,"url":"https://docs.example/contracts/msa/#s9-2","page_title":"...","section_title":"...","quote":"...","status":""}`;
    `status` is the act's warning (§ 1) or `""`
  - `done` `{"answer": "<full markdown>", "citations": [...]}`
  - `error` `{"message": "...", "retry_after": int|null}`
- `POST /v1/chat/completions` (OpenAI-compatible, stream and non-stream; requires `Authorization: Bearer <BFF_SERVER_KEYS>`;
  for server-side chat UIs such as LibreChat). Uses last user message only
  + conversation mapping from `user` field or `X-Conversation` header. Citations appended as a
  "Kilder" list of markdown links, each followed by its `status`.
- `GET /healthz`, `GET /api/config` (public: disclaimer, docs site_url, max message length).
- **Client (the chat window, `ui/`).** `legalbot.chat_ui:app` is this BFF plus `ui/dist` under
  `/chat/`. A site loads the classic script `/chat/legalbot.js`; it draws the launcher, opens
  `/chat/` in an iframe on first open, and takes the BFF address from its own `src`. The window
  calls `/api/*` on its own origin, so `ALLOWED_ORIGINS` must contain **the BFF's public origin**;
  only the origin of `DOCS_SITE_URL` may frame the window or exchange messages with it.
  - Requests: `{message, conversation}`, `credentials: "omit"`, no `X-Turnstile-Token` (Turnstile is
    not supported). `meta.conversation` and the turns live in the tab's `sessionStorage`.
    `done.answer` + `done.citations` replace what was streamed. Refusals (`{message, retry_after}`,
    `Retry-After`) show as a note; sending is blocked until `retry_after` has passed.
  - Messages: window to site `ready`, `close`, `navigate {url}`; site to window `theme {dark}`,
    `focus`. Both sides check origin and source; the site follows only URLs on its own origin.
  - Rendering: React elements from a markdown subset (paragraphs, lists, bold, inline code;
    headings as bold-weight paragraphs), never HTML. A link exists only for a `[n]` with a
    `citation` whose URL is under `site_url`; links, images, tables and HTML from the model show as
    plain text. `quote` shows when a citation is hovered or focused;
    `status` shows there and in the source list, with a warning mark.
- Conversation token: HMAC-SHA256 signed (BFF_SECRET) id; server-side map id → UpstreamConv (in-memory LRU with TTL; pluggable).
- Abuse controls: CORS exact allowlist, Origin check on /api/*, per-client-IP token bucket
  (`RATE_PER_MIN`, `RATE_PER_DAY`; IPv6 per /64, with shared caps per /56 and /48), global daily
  turn budget (charged last), concurrent-stream cap per IP, global concurrent-turn cap, per-key
  limits on /v1, message length cap, optional Cloudflare Turnstile (`TURNSTILE_SECRET` +
  `TURNSTILE_SITE_KEY`; header `X-Turnstile-Token`; due again every `TURNSTILE_TURNS_PER_SOLVE`
  turns and whenever the server no longer holds the conversation),
  trusted proxy list for X-Forwarded-For, upstream timeout, never echo upstream errors verbatim.
- Settings via env (`legalbot.settings`): `UPSTREAM_MODE=embed|apikey|mock`, `WEKNORA_BASE_URL`,
  `WEKNORA_API_KEY`, `WEKNORA_AGENT_ID`, `WEKNORA_KB_ID`, `WEKNORA_EMBED_CHANNEL_ID`,
  `WEKNORA_EMBED_TOKEN`, `WEKNORA_EMBED_ORIGIN`, `ANCHOR_STORE`, `DOCS_SITE_URL`, `BFF_SECRET`,
  `BFF_SERVER_KEYS`, `ALLOWED_ORIGINS`, `TRUSTED_PROXIES`, `RATE_PER_MIN`, `RATE_PER_DAY`,
  `GLOBAL_DAILY_TURNS`, `MAX_MESSAGE_CHARS`, `TURNSTILE_SECRET`, `DISCLAIMER`.

## 6. Fake WeKnora (`legalbot.mock.fake_weknora:create_app(anchor_store_path)`)

Implements, with the exact wire shapes from RESEARCH §1–3: `/health`, `POST /api/v1/sessions`,
`POST /api/v1/agent-chat/:sid` (SSE: agent_query → tool_call → tool_result(search_results rows
incl. knowledge_id, chunk_id, source_locators) → answer deltas containing `<kb .../>` tags,
split mid-tag across frames on purpose → complete), `GET /api/v1/chunks/by-id/:id`,
`GET /api/v1/messages/:sid/load`, embed routes (`/api/v1/embed/:ch/exchange|sessions|agent-chat/:sid|chunks/:id|messages/:sid/load`),
and the ingest endpoints the ingest CLI uses. Chunks are produced from page `text` by paragraph
with real rune `source_locators`, so the resolver path is exercised end-to-end. Retrieval: simple
keyword overlap. Deterministic.

## 7. Fake LLM (`legalbot.mock.fake_llm:app`) — OpenAI-compatible
`POST /v1/chat/completions` (stream + non-stream), `POST /v1/embeddings` (deterministic hashed
vectors, configurable dim, default 256), `GET /v1/models`. Used to run a real WeKnora Lite binary
offline for the live E2E test. For chat it should, when the prompt contains WeKnora source blocks
with chunk ids, answer citing them in the citation syntax WeKnora instructs the model to use
(read `internal/modelcontext/citations.go` to find it).

## Ownership rules
Only edit files you own. If you need something from another module, code against this contract.
Do not modify anything outside `chatbot/`. Do not commit; the integrator commits.
