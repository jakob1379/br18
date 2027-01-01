# Legal chatbot PoC: WeKnora answers, Zensical deep links

A **public** chatbot over a (fictional) corpus of contracts and policies. Every answer cites its
sources, and **every citation opens the exact clause**: the published Zensical page, scrolled to the
cited heading (`https://docs.example/contracts/msa/#s9-2`), with the section highlighted.

- **Zensical** builds and publishes the documents (static site, stable explicit heading ids).
- **Tencent WeKnora v0.9.1** is the knowledge and reasoning engine. It runs a hardened
  smart-reasoning (ReAct) agent over one knowledge base on a private network.
- **The BFF** (backend-for-frontend, FastAPI) is the only public API. It enforces abuse limits,
  drops reasoning and tool frames, and rewrites WeKnora's inline `<kb chunk_id=…/>` citation tags
  into `[n]` markers with verified deep links.
- **The widget** is [Deep Chat](https://github.com/OvidijusParsiunas/deep-chat) 2.5.1 (MIT,
  vendored, no build step) behind a small loader and a glue module that speaks the BFF's SSE
  dialect and makes model output link-safe. It is loaded on first open and runs under a strict CSP
  on the docs site and on third-party pages (§ Chat widget).
- **One more front door** shares the same turn pipeline: an OpenAI-compatible endpoint (`/v1`,
  internal, bearer key).

Why the extra machinery: WeKnora's own widget shows citations as non-link chips. Its references
point to chunks and rune offsets, not to URLs. Turning those offsets into a correct `page#anchor`
takes build-time bookkeeping (§ Anchor pipeline). Exposing WeKnora directly to anonymous users is
also unsafe (§ Security).

## Architecture

```mermaid
flowchart LR
  subgraph build["Build / CI"]
    MD["docs-site/docs/*.md<br/>explicit heading ids"] --> ZB["zensical build --strict"]
    ZB --> SITE["site/ + search.json"]
    MD --> AM["legalbot.anchors<br/>build/anchor_map.json"]
    SITE -- "every page#id must exist" --> AM
    SITE --> CSP["scripts/csp_header.py<br/>build/caddy/csp.caddy"]
    AM --> ING["legalbot.ingest"]
    ING --> STORE["build/anchor_store.json<br/>knowledge_id to page sections"]
  end
  subgraph public["Internet"]
    U["Browser: docs site + widget"]
  end
  subgraph edge["edge network"]
    C["Caddy: static site, CSP, HSTS"]
    B["BFF: limits, SSE rewrite, citation resolver"]
  end
  subgraph backend["backend network (internal, no published ports)"]
    WK["WeKnora app v0.9.1<br/>smart-reasoning agent"]
    PG[("ParadeDB")]
    R[("Redis")]
  end
  U -- HTTPS --> C
  C -- "/api/chat, /api/config" --> B
  B -- "embed channel or scoped API key" --> WK
  WK --- PG
  WK --- R
  WK -- "llm network (egress)" --> LLM["LLM + embedding API"]
  ING -- "upload exact text" --> WK
  STORE -. "read on start" .-> B
  UI["LibreChat / other OpenAI-compatible UI<br/>(server-side)"] -- "/v1/chat/completions + bearer key (internal)" --> B
```

| Path | What |
|---|---|
| `docs-site/` | Zensical config + fictional corpus (MSA, DPA, NDA, SLA, amendment, Danish terms); `docs/assets/` holds the chat widget (loader, Deep Chat glue, vendored Deep Chat) and page-level highlight CSS, their only copy |
| `src/legalbot/anchors.py` | Heading → rune-offset → URL-fragment map, validated against `search.json` |
| `src/legalbot/weknora.py`, `ingest.py`, `bootstrap.py` | WeKnora client (API-key + embed), idempotent ingest and provisioning |
| `src/legalbot/resolver.py`, `sse.py`, `bff/` | Citation resolution/rewrite, public SSE API (`app.py`, `turn.py`), OpenAI-compatible façade (`openai_compat.py`) with its link-safe markdown rewrite (`markdown.py`) |
| `src/legalbot/mock/` | Fake WeKnora (same wire shapes) and fake OpenAI-compatible LLM, for offline runs |
| `widget/` | Third-party demo page (`demo.html`), which embeds the widget from the docs site |
| `tests/widget/` | Node unit tests of the link-safe rendering, and the Playwright smoke test with its mock stack |
| `scripts/` | Offline and live (WeKnora Lite) end-to-end demos, stream checker, golden-set runner, CSP generator, demo static server (`serve_static.py`), Deep Chat updater (`update_deepchat.sh`) |
| `deploy/` | `compose.yaml`, `Caddyfile`, `Dockerfile.bff`, `env.example` |
| `tests/fixtures/` | Real WeKnora Lite v0.9.1 captures (agent stream, chunks, persisted messages) |

## Quickstart

### Tests

```bash
uv sync
uv run pytest -q                          # Python (see § Test matrix), incl. the browser smoke test
node --test tests/widget/*.test.mjs       # widget unit tests (Node 22: pass the glob, not a directory)
uv run pytest tests/test_widget_smoke.py  # just the Playwright smoke test (skips without node/playwright/Chromium; LEGALBOT_REQUIRE_SMOKE=1 makes that a failure)
uv run ruff check src scripts tests && uv run ruff format --check src scripts tests
uv run mypy                               # --strict on src/, scripts/, tests/ (config in pyproject.toml)
```

### Offline demo (no Docker, no LLM)

```bash
scripts/demo_offline.sh                       # build, ingest, serve, ask, assert, clean up
DEMO_KEEP_RUNNING=1 scripts/demo_offline.sh   # ...then keep it up: http://localhost:8000/ (docs + widget)
                                              #                     http://localhost:8081/demo.html (3rd-party page)
```

The script:

1. Builds the site with `site_url=http://localhost:8000/`, using a per-run generated
   `docs-site/zensical.demo.<pid>.toml`. Ports (`DOCS_PORT`, `WEKNORA_PORT`, `WIDGET_PORT`,
   `BFF_PORT`), `BUILD` and `SITE_DIR` can be overridden to run next to other instances.
2. Builds and validates `build/anchor_map.json`.
3. Starts the fake WeKnora (:8080) with a random API key.
4. Ingests through the real `legalbot.ingest` into `build/anchor_store.json`.
5. Starts the BFF in `apikey` mode (:8787) and the static servers (`scripts/serve_static.py`, which
   serves the widget's `.mjs` modules as JavaScript with CORS; the script checks both).
6. Runs security smoke checks: CORS allowlist, foreign `Origin` → 403, `/v1` without a key → 401.
7. Asks two chained questions and one `/v1/chat/completions` question.

`scripts/check_stream.py` checks every answer:

- the stream has `meta`, `delta`, `citation` and `done` events and no `error`;
- no `<kb`/`<web` markup leaks, whether raw, HTML-escaped or JSON-escaped;
- numbering is consistent;
- every citation URL starts with `DOCS_SITE_URL`, and its fragment exists as an `id=` in that page's built HTML.

Background processes are stopped on any exit, including Ctrl-C.

These checks cover structure, not substance. `tests/golden.json` lists questions that exercise
the corpus traps (the amendment and its transitional rule, the public-sector override, exceptions
to exceptions), each with the sections a correct answer must cite. Run them against a BFF backed
by a real model (the fakes do not reason):

```bash
python3 scripts/eval_golden.py --bff-url http://127.0.0.1:8787 --origin http://localhost:8000 \
  --site-url http://localhost:8000/ --site-dir docs-site/site
```

### Live demo (real WeKnora Lite v0.9.1, no Docker)

```bash
scripts/demo_live_lite.sh                                  # first run builds Lite (cached)
WEKNORA_LITE_BIN=~/src/WeKnora/WeKnora-lite scripts/demo_live_lite.sh   # reuse a built binary
DOCS_PORT=18000 WEKNORA_PORT=18080 LLM_PORT=18090 BFF_PORT=18787 EMBED_BFF_PORT=18788 \
  scripts/demo_live_lite.sh                                # next to another running instance
```

It runs the real WeKnora engine (Lite edition: one Go binary, SQLite, in-memory stream manager)
with `legalbot.mock.fake_llm` standing in for the chat, embedding and rerank models:

1. Builds Lite from `WEKNORA_REF` (default `cf7befb`, the VERSION 0.9.1 tree this PoC was verified
   against; the `v0.9.1` tag is `71c32af` and untested) into `$LEGALBOT_CACHE` (default
   `~/.cache/legalbot`) with `SKIP_FRONTEND=1 make build-lite`. That needs git, make, Go and a C
   compiler. `WEKNORA_LITE_BIN` skips the build; the binary must sit in a WeKnora checkout or Lite
   package, because it reads `config/` and `migrations/sqlite/` from its working directory.
2. Starts the fake LLM and Lite with freshly generated `JWT_SECRET`, `SYSTEM_AES_KEY` and
   `SYSTEM_SIGNING_KEY`, and `SSRF_WHITELIST=127.0.0.1,localhost` (model URLs are local).
3. Registers an admin with a random password, logs in, and creates a full-access bootstrap key.
4. Runs `legalbot.bootstrap` twice; the second run must report `created: nothing`.
5. Creates KB-scoped keys: `ingest`+`retrieve` for ingest, `chat`+`retrieve` (1-day expiry) for the BFF.
6. Builds the site into `docs-site/site-live/` and the anchor map; ingests (real parsing, chunking
   and embedding) into `build/live-demo/anchor_store.json`.
7. Starts the BFF in `apikey` mode and in `embed` mode, asks two chained questions in each and one
   `/v1/chat/completions` question, and checks every stream with `scripts/check_stream.py`.

All secrets live in a private temp directory and are never printed; it is deleted on exit, along
with every background process. WeKnora data stays in `build/live-demo/lite-data/` for inspection.

### Real WeKnora (production-like, `deploy/`)

Prerequisites: Docker with Compose ≥ 2.20, a DNS name for the site, and an OpenAI-compatible LLM and
embedding API.

```bash
# 0. configuration (§ Configuration reference)
cp deploy/env.example deploy/.env && chmod 600 deploy/.env   # then fill in every CHANGE-ME
# 1. publish the docs: set site_url in docs-site/zensical.toml = DOCS_SITE_URL, then
(cd docs-site && uv run zensical build --clean --strict)
uv run python -m legalbot.anchors --docs docs-site/docs --site docs-site/site \
  --config docs-site/zensical.toml --out build/anchor_map.json
uv run python scripts/csp_header.py --site docs-site/site --out build/caddy/csp.caddy
sudo chown -R 10001:10001 build          # the ops containers run as uid 10001

# 2. WeKnora only. First boot with registration open, so the admin can sign up. The app has no
#    published ports, so only someone with shell access to the host can register.
DISABLE_REGISTRATION=false docker compose -f deploy/compose.yaml up -d app
docker compose -f deploy/compose.yaml exec app curl -sf -X POST http://localhost:8080/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","email":"<WEKNORA_BOOTSTRAP_SYSTEM_ADMIN_EMAIL>","password":"<strong password>"}'
docker compose -f deploy/compose.yaml up -d app   # recreate: registration closed (invite-only) from now on
#    Then log in (POST /api/v1/auth/login) and create scoped keys in that account's tenant
#    (POST /api/v1/tenants/:id/api-keys): an admin key for bootstrap and an ingest key
#    (plus a chat+retrieve key for apikey mode). The usable key is the response's data.token
#    (sk-…), shown once. data.api_key is the stored, encrypted form ("enc:…") and gets a 401.

# 3. provision models, KB, hardened agent, embed channel (idempotent; prints the publish token once)
docker compose -f deploy/compose.yaml --profile ops run --rm bootstrap
#    copy ids from build/weknora.env + the token into deploy/.env; create an ingest key
docker compose -f deploy/compose.yaml --profile ops run --rm ingest

# 4. everything
docker compose -f deploy/compose.yaml up -d --build
```

After each docs change, repeat step 1 and the ingest step, then `docker compose restart bff caddy`.
The BFF reads the anchor store at start-up, and Caddy reads the CSP snippet at start-up. Re-running
ingest is incremental: unchanged pages are reused, changed pages are re-uploaded (a new
`knowledge_id`), and deleted pages are retired but kept, so old conversations still resolve.

## Anchor pipeline: from chunk to `page#anchor`

Each step exists because a simpler approach was verified to fail in the WeKnora/Zensical source:

| Step | What | Why |
|---|---|---|
| 1. Explicit ids | Every clause heading carries `{#s9-2}` (attr_list). `markdown_extensions` lists `attr_list` and `toc` explicitly. | Default `toc.slugify` is lossy: `§ 3.2` and `3.2` both become `32-…` (then `_1`), `særlige` becomes `srlige`, and editing a heading's wording silently changes its URL. A custom extension list *replaces* Zensical's defaults. |
| 2. Build, then validate | `zensical build --strict`. `legalbot.anchors` runs Python-Markdown with the site's own extension config to get the ids (`md.toc_tokens`). A fence-aware scanner supplies offsets. Every `page_url#id` must exist in `site/search.json` `items[].location`, otherwise `AnchorMismatch` fails CI. | The build output is the ground truth for which URLs exist. Ids are obtained the same way Zensical renders them, never re-implemented. Unsupported layouts (headings inside admonitions, tabs or raw HTML) fail loudly instead of mis-linking. |
| 3. Upload exact text | Front matter is stripped. Section offsets are recorded as `[start,end)` in **runes** over exactly the uploaded bytes (`sha256` stored). Pages go up as `.md` file uploads, not URL import and not "manual" knowledge. | WeKnora indexes front matter as text, and its offsets count it. The simple `.md` reader passes bytes through and attaches rune-based text `source_locators`. HTML/URL import has no locators. Manual knowledge copies the whole document into every reference's `metadata`. |
| 4. Key by knowledge id | `anchor_store.json` maps `knowledge_id → page`. Retired ids are kept. Upload `metadata` carries `page_url`, `src` and `sha256` as a fallback. | `knowledge_filename` is only the base name (every `index.md` collides). A re-upload creates a new id while old sessions still cite the old one. |
| 5. Chunk → span → section | Locate the chunk's text in the page (the precision rule below), then map the span to one heading section (`section_for_spans`). | Locators are *whole paragraph* spans (not clipped to the chunk), and with `chunk_overlap` a chunk starts inside the previous section. "Section containing `min(start)`" therefore cites the wrong clause. |
| 6. Sub-chunks | Resolve `<kb chunk_id>` via `refs[].id` → `refs[].sub_chunk_id[]` → `GET chunks/by-id` (or the embed equivalent), capped at 24 fetches per turn. | With parent/child chunking the model cites a child chunk that is in no reference list. The child's own locators are the most precise. |
| 7. Deep link | `site_url + page_url + "#" + id` (bare page URL for the H1, fragment percent-encoded if non-ASCII). Only URLs under `DOCS_SITE_URL` are emitted. The widget re-checks. | Citation spoofing is impossible by construction: the model never supplies a URL (§ Security). |

**Precision rule** (`resolver.record_spans`, `anchors.section_for_spans`; CONTRACT §4):

1. Offsets count code points of the uploaded text and are used only when the knowledge entry's
   `sha256` equals the page's. Otherwise (retired or stale knowledge) the chunk is located by its
   content alone, and only if that content occurs exactly once.
2. `start_at`/`end_at` win when that slice of the page *is* the chunk's content (exact). On real
   WeKnora chunks this holds for 28/28 MSA chunks (`tests/test_precision_real.py`).
3. Otherwise the paragraph-wide text locators are intersected with the content's occurrence that
   they overlap most. A unique content occurrence beats locators that miss it.
4. Span → section: a partially covered first or last section holding < 20 % of the span is a
   `chunk_overlap` tail and is dropped. One section left: that one. Several: their lowest common
   ancestor (a chunk with § 3 and § 3.1–3.2 links to § 3), never the page root unless its own text
   dominates.
5. Within the located span, the section holding the *claim* (the sentence before the tag) wins when
   it matches distinctively (IDF-weighted word overlap with a margin); otherwise rule 4 applies.
6. A tag that resolves nowhere gets no link and becomes `[kilde ikke tilgængelig]` in `done.answer`.

The docs site's `assets/legalbot.css` highlights the `:target` heading and its content up to the next
heading. The widget loader (on load, on `hashchange` and on citation click) extends the highlight to the next
heading of the same or a higher level, so a cited clause shows with its subsections (the span
`anchors.section_extent` computes from the anchor map).

## Security model

Assumptions: visitors are anonymous and possibly hostile. The documents are public and authored by
trusted staff. WeKnora and its databases are never reachable from the internet. The LLM's output is
untrusted text.

Layers:

1. **Caddy**: TLS, HSTS, a hash-based CSP, 16 KB bodies, and only `/api/chat` and `/api/config` routed.
2. **BFF**: Origin and CORS checks, limits, and turn rewriting. It never forwards client fields upstream.
3. **WeKnora**: a dedicated tenant, an embed channel or scoped API key, and a read-only agent bound to one KB.
4. **Widget**: escapes all model text before Deep Chat's markdown renderer sees it, and creates links only
   from citation URLs under the docs URL (§ Chat widget).

| Threat | Mitigations | Residual risk |
|---|---|---|
| **Prompt injection** (in the question, or planted in a document) | The BFF hard-codes the chat body: agent, KB, `web_search_enabled:false`, no `reasoning_effort`. The embed channel forces agent and KB. Agent (bootstrap): `access_level:read_only`, allowed tools `thinking, todo_write, search_knowledge, read_document, list_documents` (no `ask_user`, MCP, skills, web or memory), positive `max_iterations` and `max_completion_tokens`. Injected text can only change *answer wording*. It cannot reach tools, other KBs, links (step 7) or markup (XSS row). | The model can still be talked into a misleading answer. Hence the disclaimer, and every claim links to the source text. |
| **Cost / DoS** | Per-IP token buckets (`RATE_PER_MIN`, `RATE_PER_DAY`), at most `MAX_STREAMS_PER_IP` concurrent streams, one turn at a time per conversation, at most `MAX_CONCURRENT_TURNS` turns in flight (kept below the upstream connection pool), a global `GLOBAL_DAILY_TURNS` budget (charged only once a turn holds all its slots, so refused requests cost nothing), a 2000-char message cap, 16 KB bodies (Caddy + BFF), `TURN_TIMEOUT_S`, plus WeKnora's own channel limits in embed mode. IPv6 clients are limited per /64, and their /56 and /48 share 4x and 16x those limits, so one delegated prefix cannot multiply its quota. Optional Turnstile: a solve covers `TURNSTILE_TURNS_PER_SOLVE` turns of one conversation; a conversation the BFF no longer holds (evicted, expired, restarted) needs a new solve, and conversations end `CONVERSATION_TTL_S` after they start. `/v1` keys have their own per-key rate and stream limits. Client IPs come only from the proxy chain (Caddy → BFF → WeKnora each trusts exactly one address). Spoofed `X-Forwarded-For` was verified not to bypass the limit. | Limits count turns, not tokens (WeKnora has no token quota). State is in-process (single worker). Set provider-side spend caps. |
| **Data exfiltration across KBs/tenants** | Dedicated tenant. Agent `kb_selection_mode:selected` closes WeKnora's tenant-wide embed chunk read (`chunkAllowedForEmbed`). The API-key mode key has `chat`+`retrieve` only, scoped to the KB, with an expiry. WeKnora has no published ports; `backend` is an internal network. Registration and self-service tenants are disabled. | An admin key exists during bootstrap: revoke it afterwards. |
| **Citation spoofing / open redirect** | Citation URLs are built only from the anchor store: `site_url + page_url + #id`. The model never supplies one. Forged `<kb>` tags are stripped by WeKnora, and unresolvable ids get no link. `page_url` fallbacks reject schemes, a leading `/` and `..`. URLs outside `DOCS_SITE_URL` are dropped. The widget renders links (citations *and* markdown links in answers) only under the docs base (no userinfo, no `//host` tricks). No redirect endpoint exists. | None known. |
| **XSS via the widget** | Deep Chat renders markdown and accepts *every* link URL (it overrides remarkable's check with `validateLink=()=>!0`), so the glue never passes it model text as markdown: `escapeMd` backslash-escapes `\ [ ] < > ! & \|` (no link, image, autolink, reference definition, raw HTML, entity or table can form), then `renderAnswer` inserts the only links, built from citation URLs that pass `safeHref` (http(s), docs origin and path, no credentials). The visitor's own message is escaped the same way: the glue takes over Deep Chat's submit gestures and hands the text over through `submitUserMessage()`, never rewriting the input box. Never `{html}`, never `remarkable.html`; `tests/test_vendor.py` and `render.test.mjs` guard both. Docs site CSP as a second layer: `default-src 'none'`, scripts by hash only (`scripts/csp_header.py`, which fails closed on inline handlers or unhashable injected styles), `connect-src 'self'`, `frame-ancestors 'none'`; Deep Chat styles itself through CSSOM, so no CSP change was needed. The Playwright smoke test injects `javascript:`/`data:`/off-site links, `<img onerror>`, `<script>` and reference definitions into a live stream and asserts nothing executes or links, with zero CSP violations. BFF responses carry `default-src 'none'` and `nosniff`. SSE payloads are JSON with escaped newlines, so no frame injection. | Safety rests on the glue (Deep Chat is XSS-unsafe by default); an upgrade must keep the tests green. Third-party embedders must allow the BFF origin in their own `connect-src`. |
| **Leaking internal metadata** | `thinking`, `reflection`, `tool_call` and `tool_result` frames are dropped; only coarse `status` stages go out. Public citation events carry only `n, url, page_title, section_title, quote`, and the quote is the published page's own text. Upstream errors become generic messages. Upload `metadata` holds only public values (WeKnora passes it to anonymous embed clients). Logs carry HMAC-hashed client IPs and no message content by default (`LOG_MESSAGE_CONTENT=false`). `Server` headers are removed. | Caddy's own access log contains client IPs: set retention accordingly. |
| **Conversation hijack** | The conversation token is an HMAC-signed opaque id that maps server-side to the WeKnora session and signature. Its expiry is fixed when the conversation starts (re-issued tokens keep it). `/v1` conversation scopes are bound to the calling server key. | Tokens are bearer tokens until that expiry (`CONVERSATION_TTL_S` after the first turn), and are not bound to the client address, so mobile clients can roam. |

## Chat widget (Deep Chat)

The widget's files under `docs-site/docs/assets/` (their only copy, published with the site) and
the vendored bundle; no build step, no npm at runtime:

| File | Role |
|---|---|
| `legalbot-widget.js` | Classic-script loader, the one `<script>` to embed. Reads the config (`window.LegalBotConfig`, then `data-*` attributes), draws the launcher and panel in a Shadow DOM (constructable stylesheet; English or Danish strings; a dark fallback palette for pages without Material colour variables), holds focus on the panel while the chat loads, tints cited sections on the docs site (`:target` + subclauses, flash on same-page clicks), and imports `legalbot-chat.mjs` on first open, so page views without a chat never load the 387 KB (107 KB gzip) bundle. |
| `legalbot-chat.mjs` | Glue: creates `<deep-chat>` with `connect.handler`, posts `{message, conversation}` to `/api/chat` with `X-Turnstile-Token` (from `getTurnstileToken`, every turn), reads the SSE stream, and renders each update with `renderAnswer`. Also: `retry_after` cooldown that disables sending, HTTP-status messages, stop, new chat, same-page citation scroll, the visitor's own message sent escaped through `submitUserMessage()` (Deep Chat renders it as markdown too), and accessibility patches on Deep Chat's shadow DOM: names for the send/stop control and for `[n]` citation markers ("Source 2: Master Services Agreement › § 9.2 …"), the transcript as a `role="log"` region (`aria-busy` while streaming), a visible focus ring on the question box, `rel="noopener noreferrer"` on new-tab links, plus a polite status region ("Answering…", stages, "Answer ready with 3 sources.", errors). |
| `legalbot-render.mjs` | Pure helpers shared with the unit tests: `escapeMd`, `renderAnswer`, `safeHref`, the SSE parser, HTTP error mapping. |
| `legalbot-config.js` | Docs-site config (BFF endpoint, `sameSite`). |
| `legalbot.css` | The page-level section highlight (`:target` tint, flash). |
| `vendor/deep-chat/` | `deepChat.bundle.mjs` (npm `deep-chat@2.5.1` `dist/deepChat.bundle.js`, byte-identical), `LICENSE` (third-party notices: deep-chat, and the inlined remarkable, @microsoft/fetch-event-source and speech-to-element, all MIT; the a11y-dark highlight.js theme CSS), `VERSION.json` (registry sha512 integrity, file sha256, dates, upstream). |

Behaviour kept from the previous hand-written widget: same request body and headers, the
conversation token in `sessionStorage`, `/api/config` (disclaimer, `site_url`, length cap), the
disclaimer (also taken from each stream's `meta` event and kept for the tab, so it shows when
`/api/config` fails), new-conversation button (also mid-answer: the old answer is dropped),
citations as deep links (same page: scroll + flash; other page: navigate, and the chat reopens
there from `sessionStorage`; third-party pages: new tab, `rel="noopener noreferrer"`), the progress
stage shown in the answer bubble until the first words arrive, Sources as a list, Escape closes
and returns focus to the launcher. Instead of the old per-answer Retry button, a failed question
(403, 429, 5xx, network, interrupted stream) is put back into the empty input box: Enter re-sends
it (after the cooldown, for 429). Messages are kept only in this tab's
`sessionStorage` (raw text, re-escaped on restore); Deep Chat's `localStorage` history is off.
`chatStyle.fontFamily` is always set, otherwise the bundle fetches Inter from Google Fonts.
Deep Chat 2.5.1 leaves its loading dots up when `{error}` arrives before the first token, so every
failure (403 Turnstile, 429 with cooldown, 5xx, network, mid-stream `error`, cut stream) is an
ordinary text bubble followed by `onClose()`.

**Updating Deep Chat**: `scripts/update_deepchat.sh [VERSION]` runs `npm pack` (no install, no
lifecycle scripts) in a temp directory, checks the tarball against the registry's `dist.integrity`,
copies the bundle and prints its sha256. Then update `VERSION.json`, `LICENSE` (if the inlined
dependencies changed) and the pin in `tests/test_vendor.py`, and run the unit and smoke tests. The
vendor test also asserts that `validateLink=()=>!0` is still in the bundle: if upstream fixes its
link check, the test fails so the glue can be re-evaluated.

## Plugging in other frontends

- **The widget on any page** (unchanged one-line embed):

  ```html
  <script src="https://docs.example/assets/legalbot-widget.js"
          data-endpoint="https://docs.example" data-docs-url="https://docs.example/"></script>
  ```

  Add the page's origin to `ALLOWED_ORIGINS`, `https://docs.example/assets/` to the page's CSP
  `script-src` (the loader imports the chat modules from there on first open) and the BFF origin to
  its `connect-src`. The modules are fetched in CORS mode, so the docs site sends
  `Access-Control-Allow-Origin: *` for `/assets/*.mjs` and `/assets/vendor/*` (`deploy/Caddyfile`).
  See `widget/demo.html` (strict CSP, links open in a new tab).
- **Custom UIs**: `POST /api/chat` with `{"message": str, "conversation": token|null}`. The response is
  SSE with `meta`, `status`, `delta`, `citation`, `done` and `error` events. Swap in `done.answer` at
  the end; it is authoritative. Refusals before streaming are JSON `{message, retry_after}` with
  status 400, 403, 413 or 429.
- **OpenAI-compatible UIs** (LibreChat custom endpoints, and any UI that accepts an OpenAI base
  URL):
  `POST /v1/chat/completions` (stream or not) and `GET /v1/models` (model `legalbot`), with
  `Authorization: Bearer <one of BFF_SERVER_KEYS>`. The endpoint uses only the last user message;
  WeKnora keeps the history. Continuity comes from an `X-Conversation` header, or else the `user`
  field (printable ASCII, at most 256 characters). Without either, each request is a fresh session.
  Citations arrive as a markdown **Kilder** list of deep links. Answer text is filtered for markdown
  renderers: links survive only under `DOCS_SITE_URL`, never as images, and `<` is escaped, so
  injected text cannot plant autolinks, raw HTML or zero-click image beacons. Each key is limited as
  a whole (`SERVER_KEY_RATE_PER_MIN`, `SERVER_KEY_RATE_PER_DAY`, `SERVER_KEY_MAX_STREAMS`), and each
  of its scopes like one public client, so new scopes do not mint new budgets. Call it server-side over the internal network (`http://bff:8787/v1`); Caddy
  does not expose `/v1`. A LibreChat `librechat.yaml` custom endpoint (not integration-tested):

  ```yaml
  endpoints:
    custom:
      - name: "Legal library"
        apiKey: "${LEGALBOT_BFF_KEY}"
        baseURL: "http://bff:8787/v1"
        models: { default: ["legalbot"], fetch: false }
        titleConvo: false
  ```

- *Removed 2026-12-19:* the LibreBot hosted-widget adapter (`/librebot/api/*`); only a chat
  component was needed, and the widget (Deep Chat + glue) is one.

## Configuration reference

All deployment variables, with defaults and notes, are in [`deploy/env.example`](deploy/env.example);
copy it to `deploy/.env`, which compose reads (`.env*` is git-ignored). Compose only *interpolates*
these values, and each container receives just its own variables; for example, WeKnora secrets never
reach the BFF. Variables marked `:?` in `compose.yaml` are required, and compose refuses to start
without them. `tests/test_deploy.py` keeps the three in step: every variable compose interpolates is
listed in `env.example` and vice versa, every variable `legalbot.settings` reads reaches the `bff`
container, and `env.example` holds no secrets.

Points that are easy to get wrong:

- `WEKNORA_LANGUAGE=en-US`: unset, WeKnora's default prompts make the model answer in Chinese.
- `RERANK_BASE_URL`/`RERANK_MODEL` are required (§ Live run findings).
- API keys: use the create response's `data.token`; `data.api_key` (`enc:…`) gets a 401.
- `DISCLAIMER` blank means the built-in "not legal advice" text, never an empty disclaimer.

## Live run findings (WeKnora Lite v0.9.1, `cf7befb`)

`scripts/demo_live_lite.sh` and the captures in `tests/fixtures/weknora_v091_*` (replayed by
`tests/test_live_fixtures.py`) established:

- **A rerank model is mandatory.** A custom agent that can run `search_knowledge` (KB scope not
  `none`, the tool allowed: `agentRequiresRerankModel`, service/agent_share.go:47-60) fails every
  turn without `rerank_model_id`, with the terminal error "rerank model is not configured"
  (service/session_agent_qa.go:172-203, stage `agent_execution`), after about 110 s of heartbeats
  in the live run (trimmed capture: `tests/fixtures/weknora_v091_agent_chat_rerank_error.sse`). Bootstrap therefore requires `RERANK_*` and converges an
  existing agent to the rerank model. The `generic` provider speaks the Cohere/Jina wire,
  `POST {base_url}/rerank` (models/api/cohererank/client.go); the fake LLM serves it.
- **An early error leaves the stream open.** WeKnora closes an agent stream only after `complete`
  (or a `message_persistence` error, handler/session/stream.go:455-531). After an `error` frame
  with `done: true` it keeps sending heartbeats indefinitely. The client stops reading at that
  frame and closes the connection (`iter_stream_responses`; tested on the real capture).
- **Where refs come from in agent mode.** There is no `references` event. The only refs are the
  `tool_result` frame's `data.results` rows (`display_type: "search_results"`). They carry the cited
  child `chunk_id`, `knowledge_id`, `knowledge_title` and text `source_locators`, but no
  `start_at`/`end_at` and no `parent_chunk_id`; `knowledge_metadata` is `""`. The persisted message
  (`messages/load`) has `knowledge_references: []`; the same rows survive only in
  `agent_steps[].tool_calls[].result.data.results`, which the BFF's post-turn fallback reads.
  `chunks/by-id` and `chunks/:knowledge_id` return `start_at`/`end_at` and the parent id. The
  offsets are exact code points into the uploaded text: `text[start_at:end_at]` equals the content
  for all 28 MSA chunks (all children, `chunk_type: "text"`). Locators are paragraph-wide: they can
  start before the chunk and end well past it (the MSA's chunk at 852-1044 has the locator
  471-1575), and the `start` key is omitted when it is 0. Hence the precision rule (§ Anchor
  pipeline): verified offsets first, locators only as a window.
- **Citation syntax.** The model writes `<ref id="chunk://N"/>`; WeKnora streams it to clients as
  `<kb doc="…" chunk_id="…" kb_id="…" />` inside `answer` frames, also in `complete.final_content`.
- **Lite has no Redis, so no embed session tokens.** `/exchange` answers 503 "session tokens
  unavailable" (service/embed_session.go:46-47). Every embed route also accepts the publish token
  itself (middleware/embed_auth.go:99-110), so `EmbedClient` falls back to it and retries
  `/exchange` every 5 minutes. Production (Redis) keeps short-lived session tokens.
- **Scoped keys are enough.** A KB-scoped `chat`+`retrieve` key runs sessions, agent chat,
  `chunks/by-id` and `messages/load` for its own sessions (another principal's session is a 404).
- **API keys:** the create response's `data.token` is the key; `data.api_key` (`enc:…`) is not.

## Test matrix

Counts as of the last full run: `uv run pytest -q` → **978 passed** (including the browser smoke
test); `node --test tests/widget/*.test.mjs` → **19 passed**. `ruff check`, `ruff format --check` and `mypy --strict` are clean
on src, scripts and tests.

| Suite | Tests | Against |
|---|---:|---|
| `test_precision_real.py` | 472 | Real WeKnora v0.9.1 MSA chunks (expected anchors by hand) + property tests on random pages |
| `test_bff.py` | 161 | BFF in-process: event translation, citations, abuse limits, tokens, headers, `/v1` |
| `test_resolver.py` | 75 | Tag scanning, resolution order, streaming rewrite |
| `test_markdown.py` | 62 | Link-safe streaming markdown rewrite: only docs links survive, none split across frames |
| `test_anchors.py` | 52 | Real Zensical build of the corpus, heading scanner |
| `test_weknora.py` | 36 | SSE parsing, envelopes, API-key and embed clients (`httpx.MockTransport`) |
| `test_mock.py` | 28 | Fake WeKnora and fake LLM through the real clients |
| `test_ingest.py` | 26 | Incremental ingest: reuse, rename, swap, retire, failed parse |
| `test_bootstrap.py` | 14 | Provisioning, idempotence, hardened agent, prompt rules |
| `test_check_stream.py` | 14 | The demos' stream checker |
| `test_csp_header.py` | 9 | CSP hash generation |
| `test_live_fixtures.py` | 8 | Byte-for-byte WeKnora Lite captures replayed through the BFF (incl. the rerank error) |
| `test_deploy.py` | 4 | `env.example` ↔ `compose.yaml` ↔ `legalbot.settings` |
| `test_vendor.py` | 7 | Deep Chat bundle sha256 pin, VERSION.json/LICENSE (incl. the full highlight.js BSD-3 text), `validateLink=()=>!0` still present, dynamic-code sinks pinned (no `eval`, exactly one `new Function`, the attribute parser's) and the glue sets no attributes on `<deep-chat>` but `aria-label`, glue sets `fontFamily`, files not git-ignored |
| `test_serve_static.py` | 6 | The demo file server's CORS paths match Caddy's `@modules` matcher |
| `test_widget_smoke.py` | 1 | Runs `tests/widget/smoke.mjs` (31 checks) in Chromium against the strict build + production CSP + BFF (`UPSTREAM_MODE=mock`): lazy load, progressive streaming, allowlisted clickable citations (same page: scroll + flash; cross page: navigation with chat restored), conversation + Turnstile token per turn, stop, new chat, 403/429 cooldown/5xx/network/mid-stream/cut errors with no stuck loader, injected XSS inert (model text, citation URLs, visitor input), zero CSP violations, zero non-local requests, named launcher/submit, transcript log + `aria-busy`, named `[n]` markers, Sources list, visible stage, input focus ring, focus held during a slow load, new chat mid-answer, Ctrl+Enter / send button / Android-UA input sent verbatim, failed question restored, disclaimer from `meta` when `/api/config` fails, third-party page (dark theme, `rel=noopener noreferrer`), narrow screen, Danish shell. Skips without node/playwright/Chromium unless `LEGALBOT_REQUIRE_SMOKE=1` |
| `test_golden.py` | 3 | Golden-set anchors exist; runner |
| `tests/widget/render.test.mjs` | 19 | `escapeMd`/`renderAnswer`/`safeHref` against hostile markdown (javascript:/vbscript:/data:, mixed case, entities, control characters, reference definitions, images, raw HTML, autolinks, nested brackets, backslash tricks, tables), SSE parser, HTTP errors, static guards on the glue and loader (Node, no browser) |

End to end (both pass):

- `scripts/demo_offline.sh`: fake WeKnora, 7 pages / 88 sections ingested; two chained SSE answers
  and one `/v1` answer pass `check_stream.py` (`OK (sse): citation=3 …`, `OK (openai): links=2`).
- `scripts/demo_live_lite.sh` (WeKnora Lite `cf7befb` + fake LLM): bootstrap twice (second creates
  nothing), real ingest (`uploaded=7 … failed=0`), two chained questions in `apikey` and in `embed`
  mode and one `/v1` question pass `check_stream.py`; citations link `#s9-2` and `#s9-4`.

## Limitations

- **Live coverage is WeKnora Lite with a fake model.** The engine, ingest, agent loop, streams,
  embed channel and scoped keys ran for real (§ Live run findings). The full edition
  (`deploy/compose.yaml`: ParadeDB, Redis, docreader) was validated with `docker compose config`,
  not started, and no real LLM was used. The Caddyfile was validated with `caddy validate` and run
  against a local BFF. The BFF image build was emulated with the same `uv sync` steps. No Docker
  daemon was available.
- **The fake is not WeKnora**: keyword retrieval instead of hybrid search, synchronous parsing, and a
  canned answer generator. It is stricter than the real server in one respect: it splits `<kb>` tags
  across frames.
- **Single BFF worker**: rate limits, budgets and the conversation map are in memory. Restarts forget
  conversations, and horizontal scaling needs a shared store (the `ConversationStore` interface is
  pluggable) and shared limiters.
- **Restarts after re-ingest**: the BFF loads `anchor_store.json` at start-up, so it must be restarted
  after ingest.
- **Turn-based quotas only**: there is no token or cost metering.
- **Coarse `/v1` conversation mapping**: when an OpenAI-compatible UI sends only `user` (one value per
  end user), all of that user's chats share one WeKnora session.
- **Heading layout**: headings inside admonitions, tabs, lists or raw HTML are unsupported (the build
  fails). Setext headings are covered by scanner unit tests only; the corpus uses ATX headings.
- **No keepalives**: the BFF sends no SSE keepalive comments during long silent reasoning; `status`
  events cover tool calls.
- **Theme pinned**: the CSP hash generator reads the Zensical 0.1.7 theme bundle. A theme upgrade that
  injects styles differently makes it fail (closed), not pass silently.
- **Deep Chat is a dependency with known sharp edges** (decision record: the 2026-12-19 spike).
  It has a single maintainer and an uneven release cadence (no release 2026-01-31 to 2026-07-19;
  2.5.1 on 2026-08-27); we vendor and pin it, so fixes are ours to pull. It is XSS-unsafe by
  default (all link URLs accepted), which the glue's escape-then-relink step and the CSP mitigate;
  `tests/widget/render.test.mjs`, the smoke test and `tests/test_vendor.py` must be run before
  merging - no CI job runs this PoC yet. Run the smoke test with `LEGALBOT_REQUIRE_SMOKE=1`, which
  turns its skips (no zensical, Node, Playwright or Chromium) into failures. Its accessibility
  fixes and the submit takeover reach into internal shadow-DOM selectors and classes
  (`.input-button`, `.submit-button`, `#text-input`, `#messages`, `#stop-icon`,
  `.ai-message-text`) and mirror Deep Chat's Enter rule (no send on Shift/Ctrl+Enter, during IME
  composition or on mobile user agents); all of this can change between versions. The bundle is
  387 KB (107 KB gzip, 8x the old widget) with unused features (speech, file upload, provider
  clients) that cannot be tree-shaken; it is loaded only on first open. Third-party embedding needs
  CORS on the docs site's modules. Zensical's `navigation.instant` is not enabled and was not tested
  with the widget.
- **Answer quality is unmeasured.** The demos check structure (events, links, anchors), not legal
  correctness. `scripts/eval_golden.py` has not been run against a real model.
- **Citation presentation gaps**: no document date or version on citations (the front matter now
  carries them), no range label for clause-level links (e.g. "§§ 3–7"), no `lang="da"` on Danish
  content, no table rendering in the widget (the prompt forbids tables; `|` is escaped), no quote
  preview on citations (the old widget showed one as a tooltip; Deep Chat only gets markdown), and
  the disclaimer is not collapsible. Escaping also turns links, images and blockquotes the model writes itself into
  plain text, and shows backslashes inside code spans (`\[`). `docs-site/docs/assets/legalbot-config.js` assumes the BFF on `:8787` for
  `localhost`; the demos patch the built copy.

## Remaining unknowns (from RESEARCH §6)

| # | Unknown | Status |
|---|---|---|
| 1 | Chat UI in front of the BFF, and the façade format it needs | **Resolved**: Deep Chat, through a glue module, speaks the native SSE API (`/api/chat`); server-side UIs use the OpenAI-compatible `/v1`. |
| 2 | Live check: agent-mode frame sequence, `<kb chunk_id>` via `sub_chunk_id`/chunk fetch, text locators on parent-child chunks, 409 `duplicate_file` body | **Resolved on WeKnora Lite** (§ Live run findings): refs come only from `tool_result` rows, which cite child chunks directly; chunk fetch gives exact offsets; locators are paragraph-wide. The 409 body was not exercised. |
| 3 | Setext headings / leftover `---` fences in the heading splitter | **Mitigated**: front matter is stripped before upload, the scanner reads setext headings (unit-tested), and the corpus uses ATX headings only. |
| 4 | Headings in admonitions, tabs (`combine_header_slug`), snippets | **Mitigated**: unsupported, and detected at build time (`AnchorMismatch`), never mis-linked. |
| 5 | Per-visitor identity on embed routes (`X-Forwarded-For` from the BFF, visitor-bound `exchange`) | **Partly resolved**: `WEKNORA_TRUSTED_PROXIES` is pinned to the BFF address, and the BFF forwards the client IP. Visitor-bound exchange is not used. Its effect on WeKnora's per-IP buckets is unverified live. |
| 6 | Token or cost quota in WeKnora | **Open**: none found. The BFF limits turns, and the agent caps iterations and completion tokens. |
| 7 | `EnsureCreationDefaults` vs `ValidateConfig` order for `max_iterations` | **Moot**: bootstrap always sends a positive value (default 20). |
| 8 | Re-sync changes `knowledge_id` | **Resolved**: the anchor store keeps retired ids, and refs carry `page_url` and `sha256` as a fallback. |
| 9 | Embed HMAC keyed by `SYSTEM_SIGNING_KEY` (docs say the publish token); `reasoning_effort` uncapped on embed | **Worked around**: the signing key is required in compose, and the BFF never sends `reasoning_effort`. Both remain candidate upstream issues. |
