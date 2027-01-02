# Consolidated integration spec: WeKnora v0.9.1 + Zensical 0.1.7 public legal chatbot (critic-verified)

Sources were read only and nothing was changed: WeKnora `cf7befb` (`VERSION` 0.9.1) and Zensical `9d56baa` (`crates/zensical/Cargo.toml:26` 0.1.7). Paths are relative to each tree.
- **VERIFIED** means I re-read the code myself in this pass.
- **CONFIRMED-BY-READER** means a reader reported it, I did not re-check it, and it is consistent with what I did see.
- **INFERRED** means it is design or reasoning.

---

## 0. Corrections to the reader findings (most important first)

1. **The public embed channel does not strip citation fields. VERIFIED.**
   - `delegateEmbedChat` (`internal/handler/embed_channel.go:801-817`) hands the request to the same `sessionHandler.KnowledgeQA` / `AgentQA`.
   - The only change made to the SSE output is `storageurl.Rewriter.CopyReferences` (`internal/storageurl/request.go:93-113`). It rewrites only `content`, `matched_content`, `image_info` and `matched_images[].url` into storage handles.
   - So `metadata`, `knowledge_source`, `source_locators`, `knowledge_id` and `knowledge_custom_metadata` all reach anonymous visitors.
   - Consequence: **never put anything secret in upload `metadata` or `custom_metadata`.**
2. **Front matter does not break the text locators. This corrects the chat reader's INFERRED claim.**
   - `SimpleFormatReader` returns `.md` bytes after UTF-8 decoding only (`internal/infrastructure/docparser/builtin_converter.go:57-59`).
   - With no parser rule, `.md` goes to the simple engine (`engine_registry.go:75`: `engine=="" && !isURL && IsSimpleFormat`).
   - `attachStructureBlocks` builds locators when `MarkdownContent == string(data)` (`internal/application/service/knowledge_source_locators.go:35-38`). Front matter is kept, so that condition still holds.
   - There is no front-matter handling anywhere in ingestion (grep: only `internal/agent/skills`).
   - Front matter is still indexed as text, and the offsets count it. **Recommendation: strip it before upload and build the heading table from the exact uploaded bytes.**
3. **Agent (smart-reasoning) mode has no live `references` SSE event. VERIFIED.**
   - `EventAgentReferences` is published only at `session_knowledge_qa.go:1376`, which is the quick-answer path.
   - The `complete` event's `data` holds only `total_steps`, `total_duration_ms`, `final_content`, `artifacts?`, `usage?`, `model_id?` and `suspended?` (`agent_stream_handler.go:1069-1095`). There are **no refs in it**.
   - In agent mode the refs reach you in two ways:
     - (a) `tool_result` frames with `data.display_type=="search_results"`. The `data.results[]` rows are built at `internal/agent/tools/search_knowledge.go:1121-1156`:
       - Fields: `result_index, content, chunk_type, knowledge_id, knowledge_base_id, knowledge_title, knowledge_metadata` (the custom-metadata **text**), `match_type, match_snippet, score, source_query, query_type, knowledge_base_type`, plus `chunk_id, chunk_index, knowledge_filename?, source_locators?`.
       - These rows have **no `metadata` map and no `knowledge_source`.**
       - They are not stripped for clients: `persistStripFields` only touches `knowledge_chunks_list` and `grep_results` (`internal/agent/tools/persist.go:12-15`).
     - (b) The persisted message from `GET /messages/:sid/load` → `knowledge_references` (full `SearchResult`, `agent_stream_handler.go:894-902`).
4. **The inline `<kb chunk_id>` can be a sub-chunk id that is not any `references[].id`. VERIFIED.**
   - `attachCitationSources` (`chat_pipeline/citation_sources.go:15-60`) shows the model each source body under its own chunk ID after parent or neighbour expansion.
   - Resolve in this order: `references[].id` → `references[].sub_chunk_id[]` → fetch the chunk.
5. **What text `source_locators` actually contain. VERIFIED** (`internal/sourceloc/text.go`, `internal/sourceloc/assign.go:42-145`).
   - Blocks are whole **paragraphs**, split on blank lines.
   - A chunk gets the locators of every paragraph it overlaps. Each locator's `start`/`end` is the **full paragraph span, not clipped to the chunk**. Only `quote` is clipped.
   - Text locators whose gap is 2 runes or less are folded into one, so consecutive paragraphs become one span.
   - Offsets are runes into the uploaded file, counted after the BOM.
   - Child and parent chunks each get their own locators (`knowledge_process.go:2044-2080`).
   - Consequence: `min(start)` is at or before the chunk start. With `chunk_overlap` it can fall in the **previous** section. Mitigation is in §4.
6. **`knowledge_filename` is only the base name. VERIFIED** (`types/knowledge_folder.go:83-92`; `knowledge_create.go:181-190`).
   - Every Zensical `index.md` page has `knowledge_filename:"index.md"`, so the filename cannot identify a page. **Key the mapping by `knowledge_id`.**
7. **Manual knowledge leaks the full text. VERIFIED.**
   - `SetManualMetadata` stores `{content, format, status, version, updated_at}` in `Knowledge.Metadata` (`types/knowledge.go:322-329, 415+`).
   - `GetMetadata()` copies every key (`:292-312`), so every reference carries `metadata.content`, the whole document.
   - Do not use `/knowledge/manual` for the public bot.
8. **`max_iterations`. VERIFIED.**
   - When `agent_mode` is smart-reasoning and `max_iterations` is 0, `EnsureCreationDefaults` sets it to **-1, i.e. unlimited** (`types/custom_agent.go:566-575`).
   - `ValidateConfig` rejects values above 100 (`agent_service.go:37, 1671-1677`). The docs' "1-20 / 2102" is stale.
   - **Always set a positive value.**
9. **Other reader claims I re-confirmed (VERIFIED):**
   - Embed chunk scope gap: `chunkAllowedForEmbed`, `service/embed_channel.go:350-380`. If `kb_selection_mode` is not `selected`, it returns true for **any chunk in the tenant**.
   - `patchEmbedChatPayload` (`handler/embed_channel.go:944-1004`) does **not** strip `reasoning_effort`, `local_browser_enabled`, `assistant_access`, `channel` or `disable_title`.
   - The embed rate-limit order is per-IP per minute, then per channel per minute, then per channel per day (`middleware/embed_auth.go:130-149`).
   - `ContextHeader` is `json:"-"` on both `Chunk` (`types/chunk.go:196`) and `SearchResult` (`types/search.go:226`).

---

## 1. Ingest (sync job, private network, API key with `ingest` + `manage_kbs`)

Base: `https://weknora.internal:8080/api/v1`. Header `X-API-Key: <key>`. The response envelope is `{"success":bool,"data":...}`.

**Create the KB:** `POST /knowledge-bases` (CONFIRMED-BY-READER; body is `types.KnowledgeBase`).

```json
{"name":"legal-docs","type":"document","embedding_model_id":"<Embedding id>","summary_model_id":"<KnowledgeQA id>",
 "chunking_config":{"strategy":"heading","chunk_size":1024,"chunk_overlap":150,
   "enable_parent_child":true,"parent_chunk_size":4096,"child_chunk_size":512,"languages":["en"]},
 "indexing_strategy":{"vector_enabled":true,"keyword_enabled":true}}
```

- The default `strategy:""` means legacy splitting, which is not heading-aware.
- The embedding model cannot be changed once the KB has documents.
- Dry-run your settings with `POST /chunker/preview` and `{"text","chunking_config"}`. The route is `routes_knowledge.go:19` (VERIFIED). It returns `chunks[].start/end/context_header`.

**Upload each page:** `POST /knowledge-bases/:id/knowledge/file`, multipart. Route VERIFIED at `routes_knowledge.go:73`, handler at `knowledge.go:358-470`.

| Form field | Value |
|---|---|
| `file` | the stripped `.md` bytes |
| `fileName` | e.g. `contracts/nda/index.md`; this becomes `folder_path` + `file_name` |
| `metadata` | JSON **string→string** map, e.g. `{"page_url":"https://docs.example/contracts/nda/","src":"contracts/nda/index.md","sha256":"<hex>","map_ver":"<build id>"}` |
| `channel` | `api` |
| `tag_ids` | comma-separated |
| `process_config` | optional |

- Use `curl --form-string` for the text fields.
- Response: 200 with `data` = Knowledge. **Persist `data.id` together with the page's heading table** (§4).
- **Duplicate:** you get 409 `code:"duplicate_file"` with the existing Knowledge in `data`. The match is MD5 of the bytes + `file_type`, scoped to tenant + KB (`knowledge_create.go:122-134`, VERIFIED). Two pages with identical bytes collide.
- **Model-visible fields** (optional): `PUT /knowledge/:id` with `{"title","description","custom_metadata":{...}}`. Limit 20 keys. These appear as `knowledge_custom_metadata` text and are shown to the model, so jurisdiction, effective date and version are good uses.
- **Change sync:** there is no REST replace endpoint. A changed MD5 means `DELETE /knowledge/:id`, then re-upload. That produces a **new `knowledge_id`**, so update the BFF map atomically. Remove pages with `POST /knowledge/batch-delete {"kb_id","ids":[...≤200]}`.
- **Status:** poll `GET /knowledge/:id` or `GET /knowledge/batch?ids=..` until `parse_status` is `completed` (`finalizing` is already searchable), or `failed`/`cancelled`.
- **Verify locators exist:** `GET /chunks/:knowledge_id?page=1&page_size=100`, or `GET /chunks/by-id/:id` (route VERIFIED at `routes_knowledge.go:37`). Chunks carry `start_at`, `end_at`, `source_locators` and `parent_chunk_id`.
- **URL import** (`POST .../knowledge/url`) is **not recommended**. HTML does not go through the text pass-through path, so there are no rune locators. INFERRED, consistent with `attachStructureBlocks` only handling md/txt/office.

## 2. Chat endpoints

All of these are registered in `routes_chat.go:150-168` (VERIFIED). The capability is `chat`; `knowledge-search` needs `retrieve`.

- `POST /sessions` with `{"title":"..."}` → 201 `data.id`.
- `POST /agent-chat/:session_id` runs ReAct when the resolved agent is `smart-reasoning`, otherwise quick-answer.
- `POST /knowledge-chat/:session_id` always runs quick-answer.
- `POST /knowledge-search` is retrieval only and returns JSON, not a stream.
- Reconnect: `GET /sessions/continue-stream/:sid?message_id=`. Stop: `POST /sessions/:sid/stop {"message_id"}`. History: `GET /messages/:sid/load?limit=&before_time=`.
- Request body (`handler/session/types.go:49-101`, CONFIRMED-BY-READER):

```json
{"query":"...","agent_id":"<legal-agent>","agent_enabled":true,"knowledge_base_ids":["<kb>"],"web_search_enabled":false,"reasoning_effort":"high","channel":"api"}
```

- **Embed equivalents** (`routes_agent.go:250-277`, VERIFIED), with headers `Authorization: Embed <em_|ems_ token>` and `X-Embed-Session: <sig>`:
  - `POST /embed/:channel_id/exchange` → `{session_token:"ems_..", expires_in:1800}`
  - `POST /embed/:channel_id/sessions` → 201 `{id, sig}` (`embed_channel.go:570, 582`)
  - `POST /embed/:channel_id/agent-chat/:sid` and `/knowledge-chat/:sid`
  - `GET /embed/:channel_id/messages/:sid/load`
  - `GET /embed/:channel_id/chunks/:chunk_id`

## 3. SSE wire format (VERIFIED: `helpers.go:182-232`, `resource_urls.go:139-151`, `types/chat.go:343-357`)

- **Headers:** `Content-Type: text/event-stream`, `Cache-Control: no-cache`, `Connection: keep-alive`, `X-Accel-Buffering: no`.
- **Frames:** each frame is `event: message` then `data: <StreamResponse JSON>` then a blank line. A heartbeat `{"response_type":"heartbeat"}` arrives about every 10 s (CONFIRMED-BY-READER).
- **`StreamResponse` fields:** `id` (request id), `response_type`, `content`, `done`, `knowledge_references?`, `session_id?`, `assistant_message_id?`, `tool_calls?`, `data?`, `usage?`, `finish_reason?`.
- **Event types:**

| `response_type` | Use |
|---|---|
| `agent_query` | Sent first. Save `assistant_message_id` and `session_id`. |
| `references` (quick-answer only) | One event before the answer. `knowledge_references[]` holds full `SearchResult`s; a copy is also in `data.references`. Agent mode would re-emit the whole accumulated list, so **replace, don't append**. |
| `thinking`, `reflection` | Deltas. Drop them in the BFF for public users. |
| `tool_call` | `data{tool_name, arguments, tool_call_id}` |
| `tool_result` | `data{tool_name, success, error, duration_ms, tool_call_id, ...}`. For search: `display_type:"search_results"` and `results[]` as in §0.3. |
| `answer` | **Delta** text. Accumulate per `data.event_id`. The last frame has `done:true`. |
| `complete` | `done:true`, terminal. `data.final_content` is the full persisted answer with the expanded citation tags. |
| `error` + `done:true` | The turn failed. |

- References frames can be hundreds of KiB, so raise your line buffer to about 4 MiB.
- When events are replayed via Redis they are rebuilt with `searchResultFromMap` (`helpers.go:469-505`). That keeps `metadata` and `source_locators` (VERIFIED).

**Inline citations** (`internal/modelcontext/citations.go:219-238`, VERIFIED):
- The tags are `<kb doc="<title>" chunk_id="<id>" kb_id="<kb>" />` (`kb_id` is omitted when empty) and `<web url=".." title=".." />`. Attribute values are HTML-escaped.
- Model-forged `<kb>` tags are stripped, and unbacked handles are dropped.
- They are present while streaming, in `complete.data.final_content`, and in `Message.content`.
- `citation_enabled:false` on the agent removes them.

## 4. Reference → Zensical `URL#anchor` mapping (recommended strategy; INFERRED design on VERIFIED primitives)

**Build time (CI):**
1. **Every clause heading gets an explicit id** via attr_list, e.g. `## § 3.2 Confidentiality Term {#s3-2}`.
   - Default ids come from `markdown.extensions.toc.slugify`. Defaults are `DEFAULT_MARKDOWN_EXTENSIONS`, `python/zensical/config.py:94-127` (VERIFIED). That slug is lossy: `§ 3.2` and `3.2` collide as `32-confidentiality-term` / `_1`, and `Æøå særlige vilkår` becomes `a-srlige-vilkar` (reader build, re-checked in `ztest/default/site/search.json`).
   - **If you set any `markdown_extensions`, list `attr_list` and `toc` explicitly.** A custom list replaces the defaults (`config.py:986-989`, VERIFIED).
   - The default `pymdownx.tabbed` uses `combine_header_slug: true`, so headings inside tabs get prefixed ids.
2. Run `zensical build --strict`, then read `site/search.json`:
   - Format: `{config:{lang,separator}, items:[{location,level,title,text,path,tags}]}`.
   - `location` is `"{page.url}#{id}"`, or the bare page URL for the first section (`plugin/search.rs:271-274`, VERIFIED).
   - It is relative to `site_url`. `title` has the `{#id}` removed and is HTML-escaped.
   - Search sections are only created for headings that have an `id` (`search/parser.rs:267-291`).
3. For each source `.md`:
   - (a) Strip the front matter.
   - (b) Scan ATX headings outside fenced code and record `(rune_offset, level, id)`. Read the id from `{#...}`; otherwise compute the slug with the same slugify and the `_N` dedup rule. Offsets are in runes, after the BOM, over the **uploaded bytes**.
   - (c) Assert that every id exists as `page_url#id` in `search.json`. Fail CI if one is missing.
   - (d) The page URL is the `search.json` location without its fragment. With `use_directory_urls`, `contracts/nda/index.md` → `contracts/nda/` and `contracts/dpa.md` → `contracts/dpa/`.
4. Upload (§1) and store `knowledge_id → {page_url, headings[], sha256}` in the BFF store. Also put `page_url` in `metadata`, as a fallback for quick-answer refs.

**Runtime (BFF):**
1. Collect candidate refs:
   - Quick-answer: the `references` event.
   - Agent mode: `tool_result.data.results[]`, then `messages/load` after `complete`.
2. For each `<kb chunk_id=X>` in the answer, find X:
   - first in `refs[].id`, then in `refs[].sub_chunk_id[]`;
   - otherwise call `GET /chunks/by-id/X` (API-key path, `retrieve`) or `GET /embed/:ch/chunks/X`.
   - This gives `knowledge_id` and `source_locators`. A child chunk's own locators are the most precise.
3. Take the `type=="text"` locators.
   - For each `[start,end)`, compute the overlap with each heading section of that `knowledge_id`. Choose the section with the **largest rune overlap**; on a tie, the earliest. This avoids landing in the previous section through `chunk_overlap`.
   - If there are no text locators, fall back to the `quote` text, or to `start_at` when `ContentRewritten` did not apply. The last resort is the page URL with no fragment.
4. Emit `site_url + page_url + "#" + id`.
   - Percent-encode non-ASCII fragments. Explicit ASCII ids avoid this.
   - Rewrite the `<kb .../>` into `[n](url)` before forwarding it to the client.
5. Optional stable links: the Zensical redirects plugin. A whole-page source → `page#anchor` produces an HTML meta-refresh stub. A fragment-keyed source only goes into `site/redirect.json` (VERIFIED from the `ztest/redir` build output). This lets old citations survive anchor renames.

## 5. Public deployment security architecture

**Topology (INFERRED, recommended):**

```
Chat widget → our BFF (public; CAPTCHA, quotas, SSE rewrite) → WeKnora app :8080 (private network only)
```

WeKnora's own frontend (:80) should be admin-only, on the VPN.

**Option B: the BFF calls the embed API (preferred).**
- The BFF keeps the `em_` publish token server-side and exchanges it for `ems_`.
- It stores `{session id, sig}` per user cookie.
- It sends `Origin: <allowlisted origin>` and `X-Forwarded-For: <client ip>`.
- Set `WEKNORA_TRUSTED_PROXIES` to **the BFF IP only**. The default trusts all RFC1918 ranges (`router.go:360-370`, VERIFIED). Otherwise either every user lands in one rate-limit bucket, or the header is spoofable.
- What this keeps from WeKnora: the forced agent and KB, viewer role, HMAC session signature and Redis rate limits.

**Option C: the BFF uses a tenant API key.**
- Key with `capabilities:["chat","retrieve"]`, `knowledge_base_ids:[kb]` and `expires_at_unix`. Optionally add `X-External-User-ID` per visitor (`middleware/auth.go:23-24`, VERIFIED).
- **No WeKnora rate limiting applies.** The BFF must hard-code `agent_id` and `knowledge_base_ids` and never pass client fields through.

**Never:**
- expose an API key to the browser;
- use the static `data-token="em_..."` widget mode;
- rely on the built-in widget for deep links. It renders KB citations as non-link chips (`frontend/src/utils/citationMarkdown.ts`, CONFIRMED-BY-READER).

**Mandatory hardening:**
- **Dedicated tenant** for public content.
- Agent `kb_selection_mode:"selected"` + `knowledge_bases:[kb]`. This closes the tenant-wide `/embed/.../chunks/:id` read.
- Agent `access_level:"read_only"`. Empty means `auto_write` (`custom_agent.go:215-219`; values in `types/assistant.go:15-21`).
- `web_search_enabled:false`, `mcp_selection_mode:"none"`, `skills_selection_mode:"none"`.
- `allowed_tools:["thinking","todo_write","search_knowledge","read_document","list_documents"]`. Leave out `ask_user` and `search_conversations`.
- `memory_enabled:false`, `citation_enabled:true`.
- **Positive** `max_iterations` (e.g. 15-30), plus `max_completion_tokens`, `llm_call_timeout` and a fixed `reasoning_effort`.
- Channel settings: `allow_web_search:false`, `allow_file_upload:false`, tight `rate_limit_per_minute` / `rate_limit_per_day`, exact `allowed_origins`.
- Server settings: `GIN_MODE=release`, `SYSTEM_SIGNING_KEY` of at least 16 characters (otherwise 503 on session create, `embed_channel.go:526`), Redis, `DISABLE_REGISTRATION=true`.
- In the BFF:
  - Strip or overwrite `reasoning_effort`, `local_browser_enabled` and `assistant_access`.
  - Drop `thinking`, `tool_call` and `tool_result` frames from the client stream, after harvesting the refs.
  - Enforce a per-user token/cost budget. WeKnora counts requests, not tokens.
  - Show a "not legal advice" banner.
  - Never forward `tool_approval_required` or `/tool-approvals` to anonymous users.
  - Keep `metadata`/`custom_metadata` free of anything non-public, since they reach clients.

## 6. Remaining unknowns

1. The chat UI in front of the BFF was not chosen, so the BFF façade format (SSE, OpenAI-compatible, webhooks) is still open.
2. A live end-to-end check is still needed: one quick-answer and one agent turn against a real deployment. Confirm the `references` frame shape, that `<kb chunk_id>` resolves via `sub_chunk_id` or the chunk fetch, and that text locators are present on parent-child chunks.
3. Whether the heading splitter handles setext headings (`---`) correctly, and leftover `---` front-matter fences, if front matter is not stripped.
4. Headings inside admonitions, tabbed blocks (`combine_header_slug`) and `pymdownx.snippets` includes: do their ids and offsets in the raw source still line up with `search.json`? The anchor-assertion CI step will catch mismatches, but they are untested.
5. Rate-limit and identity behaviour when the BFF calls embed routes with a forwarded `X-Forwarded-For`: whether `X-Embed-Visitor` / visitor-bound `exchange` should be used per user. Not tested.
6. No LLM token or cost quota was found anywhere in WeKnora. Confirm that none exists in model or platform settings.
7. Order of `EnsureCreationDefaults` (0 → -1) versus `ValidateConfig` (0 → 5) on agent create. This doesn't matter if you always send a positive `max_iterations`.
8. Re-sync changes `knowledge_id` (there is no REST `ReplaceKnowledgeFile`). Old sessions' stored refs then point to deleted knowledge. The BFF should keep old map entries, or map via the `metadata.page_url` and `src` stored in the refs themselves.
9. Doc/code mismatch: embed session HMAC is keyed by `SYSTEM_SIGNING_KEY`, while the docs say the publish token. Also, `reasoning_effort` is not capped on embed. Both are candidates for upstream issues.

**Memory items:** none. Nothing about the user was learned; everything above comes from the source trees and existing scratch builds (not kept).
