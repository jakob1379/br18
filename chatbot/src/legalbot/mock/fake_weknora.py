"""Deterministic in-memory fake of the WeKnora v0.9.1 HTTP API surface legalbot uses.

Run it with::

    python -m legalbot.mock.fake_weknora --port 8080 [--anchor-store build/anchor_store.json]

Wire shapes follow WeKnora ``cf7befb`` (``file:line`` references are into that tree):

* Envelopes ``{"success": true, "data": ...}``; app errors ``{"success": false, "error":
  {"code", "message"}}`` (middleware/error_handler.go); embed errors ``{"error": "..."}``
  (middleware/embed_auth.go).
* SSE exactly as Gin writes it (gin-contrib/sse ``Encode``): ``event:message\\ndata:<json>\\n\\n``
  where ``<json>`` is Go ``encoding/json`` output, i.e. ``<``, ``>`` and ``&`` arrive as
  ``\\u003c``/``\\u003e``/``\\u0026``. Payloads are ``types.StreamResponse`` (types/chat.go:343).
* Agent turn: ``agent_query`` → heartbeat → ``thinking`` deltas → ``tool_call`` →
  ``tool_result`` (``display_type:"search_results"`` rows built as in
  agent/tools/search_knowledge.go:1121-1156) → ``answer`` deltas → ``complete``
  (handler/session/agent_stream_handler.go). Smart-reasoning mode emits no ``references`` event.
* Text ``source_locators`` are a port of internal/sourceloc (``TextBlocks``, ``Locators``,
  ``AppendLocator``): paragraph spans in runes, full paragraph span even when the chunk covers
  part of it, folded when the gap is ≤ 2 runes, zero values omitted (``omitempty``).

Deliberate differences from the real server (documented so tests do not over-trust it):

* Retrieval is deterministic keyword overlap, not embeddings + rerank.
* Answer deltas cut ``<kb .../>`` tags mid-tag (``split_tags``). Real WeKnora holds partial tags
  back (modelcontext/citations.go citationStreamExpander); the fake is stricter on purpose so
  the BFF's own hold-back logic is exercised.
* With ``parent_child`` chunking the inline ``<kb chunk_id>`` names the matched *child* chunk
  while ``tool_result`` rows carry the parent id (as after WeKnora's parent expansion), so a
  citation resolves only via ``sub_chunk_id`` (``messages/load``) or ``chunks/by-id``.
* Parsing is synchronous: uploads are ``completed`` immediately. Visitor-bound embed sessions,
  stop/continue-stream and quick-answer mode are not implemented.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import email.parser
import email.policy
import hashlib
import hmac
import html
import ipaddress
import itertools
import json
import math
import os
import re
import time
import uuid
from collections import defaultdict, deque
from collections.abc import AsyncIterator, Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Final

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from legalbot.anchors import AnchorStore
from legalbot.resolver import plain_text

__all__ = [
    "DEFAULT_API_KEY",
    "DEFAULT_CHANNEL_ID",
    "DEFAULT_ORIGIN",
    "DEFAULT_PUBLISH_TOKEN",
    "THINKING_MARKER",
    "ChannelSeed",
    "ChunkingConfig",
    "FakeConfig",
    "FakeWeKnora",
    "chunk_spans",
    "create_app",
    "go_json",
    "locators_for",
    "parse_multipart",
    "sse_frame",
    "text_blocks",
]

API: Final = "/api/v1"
DEFAULT_API_KEY: Final = "sk-fake-weknora"
DEFAULT_KB_ID: Final = "kb-legal-docs"
DEFAULT_AGENT_ID: Final = "agent-legal-docs"
DEFAULT_CHANNEL_ID: Final = "ch-legalbot"
DEFAULT_PUBLISH_TOKEN: Final = "em_fake_publish_token_legalbot"
DEFAULT_ORIGIN: Final = "http://localhost:8000"
#: Every ``thinking`` delta contains this, so tests can assert the BFF never forwards it.
THINKING_MARKER: Final = "[fake-weknora internal reasoning]"
#: WeKnora's default trusted proxies: loopback, RFC1918 and ULA (router/router.go:115-121).
DEFAULT_TRUSTED_PROXIES: Final = (
    "127.0.0.0/8",
    "::1/128",
    "10.0.0.0/8",
    "172.16.0.0/12",
    "192.168.0.0/16",
    "fc00::/7",
)
EMBED_SESSION_TTL: Final = 1800  # service/embed_session.go:24
_TENANT_ID: Final = 1
_MAX_UPLOAD_BYTES: Final = 20 * 1024 * 1024
_MAX_JSON_BYTES: Final = 1024 * 1024
_TOOL_RESULT_LIMIT: Final = 5
_MAX_CITED: Final = 3
_MATCH_TYPE_KEYWORDS: Final = 1  # types/embedding.go MatchTypeKeywords
_ID_NAMESPACE: Final = uuid.UUID("6f1c2a52-6d1e-4a38-9c2e-6b0a4d8e9f10")
_EMBED_GLOBAL_FACTOR: Final = 20  # middleware/embed_auth.go embedGlobalMinuteFactor
_EMBED_GLOBAL_FLOOR: Final = 120
_STOPWORDS: Final = frozenset(
    "a an and are as at be by can do does for from how i if in is it its may of on or "  # noqa: SIM905
    "the that this to under was what when which who will with".split()
)

# --------------------------------------------------------------------------- Go wire helpers


def go_json(value: Any) -> str:
    """Serialise like Go ``encoding/json``: compact, UTF-8, HTML-sensitive runes escaped."""
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return (
        text.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


def sse_frame(payload: Mapping[str, Any]) -> bytes:
    """One frame exactly as ``c.SSEvent("message", response)`` writes it."""
    return f"event:message\ndata:{go_json(payload)}\n\n".encode()


def go_html_escape(value: str) -> str:
    """Go ``html.EscapeString`` (``&#39;``/``&#34;``, unlike Python's ``html.escape``)."""
    return (
        value.replace("&", "&amp;")
        .replace("'", "&#39;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&#34;")
    )


def _go_time(ts: float) -> str:
    """RFC 3339 with nanoseconds, as Go marshals ``time.Time`` in UTC."""
    moment = dt.datetime.fromtimestamp(ts, tz=dt.UTC)
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond:06d}000Z"


def _omit_zero(values: Mapping[str, Any], keep: Iterable[str] = ()) -> dict[str, Any]:
    """Drop Go zero values (``omitempty``) except the keys in ``keep``."""
    kept = set(keep)
    return {k: v for k, v in values.items() if k in kept or v not in (0, "", None, False, [], {})}


# --------------------------------------------------------------------------- source locators


def text_blocks(content: str) -> list[tuple[int, int]]:
    """Paragraph rune spans of a text original (port of ``sourceloc.TextBlocks``)."""
    blocks: list[tuple[int, int]] = []
    start, line_start, blank_run, line_has_text = -1, 0, 0, False
    for pos, char in enumerate(content):
        if char == "\n":
            if not line_has_text:
                blank_run += 1
                if blank_run == 1 and start >= 0:
                    if line_start > start:
                        blocks.append((start, line_start))
                    start = -1
            else:
                blank_run = 0
            line_has_text = False
            line_start = pos + 1
        elif char not in " \t\r":
            if not line_has_text and start < 0:
                start = line_start
            line_has_text = True
    if start >= 0 and len(content) > start:
        blocks.append((start, len(content)))
    return blocks


_QUOTE_IMAGE: Final = re.compile(r"!\[[^\]\n]*\]\([^)\n]*\)")
_QUOTE_LINK: Final = re.compile(r"\[([^\]\n]*)\]\([^)\n]*\)")
_QUOTE_TAG: Final = re.compile(r"</?[a-zA-Z][^>\n]*>|<!--.*?-->")
_QUOTE_SPACE: Final = re.compile(r"[\t\n\f\r ]+")


def _full_quote(text: str) -> str:
    """``sourceloc.fullQuote``: drop link targets and tags, unescape, collapse spaces."""
    text = _QUOTE_IMAGE.sub(" ", text)
    text = _QUOTE_LINK.sub(r"\1", text)
    text = _QUOTE_TAG.sub(" ", text)
    return _QUOTE_SPACE.sub(" ", html.unescape(text)).strip()


def _append_locator(out: list[dict[str, Any]], loc: dict[str, Any]) -> None:
    """``sourceloc.AppendLocator`` for text locators: fold when the gap is ≤ 2 runes."""
    if out:
        last = out[-1]
        if not (loc["start"] > last["end"] + 2 or loc["end"] < last["start"]):
            last["start"] = min(last["start"], loc["start"])
            last["end"] = max(last["end"], loc["end"])
            last["quote"] = f"{last['quote']} {loc['quote']}".strip()
            return
    out.append(loc)


def locators_for(text: str, blocks: Sequence[tuple[int, int]], start: int, end: int) -> list[dict[str, Any]]:
    """Text locators of the paragraphs overlapping ``[start, end)`` (``Index.Locators``).

    Each locator spans the *whole* paragraph; only ``quote`` is clipped to the overlap.
    Returned dicts are already in wire form (zero values omitted).
    """
    start, end = max(start, 0), min(end, len(text))
    if end <= start:
        return []
    out: list[dict[str, Any]] = []
    covered, partial = start, False
    for b_start, b_end in blocks:
        if b_end <= start:
            continue
        if b_start >= end:
            break
        lo, hi = max(b_start, start), min(b_end, end)
        if lo > covered and _full_quote(text[covered:lo]):
            partial = True
        covered = max(covered, hi)
        quote = _full_quote(text[lo:hi])
        if quote:
            loc = {
                "type": "text",
                "mapping": "exact",
                "start": b_start,
                "end": b_end,
                "quote": quote,
            }
            _append_locator(out, loc)
    if covered < end and _full_quote(text[covered:end]):
        partial = True
    return [_omit_zero({**loc, "partial": partial}, keep=("type",)) for loc in out]


# --------------------------------------------------------------------------- chunking


@dataclass(frozen=True, slots=True)
class ChunkingConfig:
    """Chunk sizes in runes. ``parent_child`` mirrors ``enable_parent_child``."""

    chunk_size: int = 600
    chunk_overlap: int = 80
    parent_child: bool = False
    parent_size: int = 1600
    child_size: int = 400

    @classmethod
    def from_kb(cls, raw: object, default: ChunkingConfig) -> ChunkingConfig:
        """Read a ``KnowledgeBase.chunking_config`` body, falling back to ``default``."""
        if not isinstance(raw, dict):
            return default

        def size(key: str, fallback: int, floor: int = 1) -> int:
            value = raw.get(key)
            return value if isinstance(value, int) and value >= floor else fallback

        return cls(
            chunk_size=size("chunk_size", default.chunk_size, 50),
            chunk_overlap=size("chunk_overlap", default.chunk_overlap, 0),
            parent_child=bool(raw.get("enable_parent_child", default.parent_child)),
            parent_size=size("parent_chunk_size", default.parent_size, 50),
            child_size=size("child_chunk_size", default.child_size, 50),
        )


def _split_point(text: str, pos: int, limit: int) -> int:
    """End of an oversize span: the last whitespace before ``limit``, else ``limit``."""
    cut = max(text.rfind(" ", pos + 1, limit), text.rfind("\n", pos + 1, limit))
    return cut if cut > pos else limit


def _next_start(text: str, end: int, prev_start: int, overlap: int) -> int:
    """Where the next chunk begins: the next non-space rune, pulled back by ``overlap``."""
    nxt = end
    while nxt < len(text) and text[nxt].isspace():
        nxt += 1
    candidate = end - overlap
    if overlap <= 0 or candidate <= prev_start:
        return nxt
    while candidate < end and not (text[candidate - 1].isspace() and not text[candidate].isspace()):
        candidate += 1
    return candidate if prev_start < candidate < end else nxt


def chunk_spans(
    text: str, blocks: Sequence[tuple[int, int]], size: int, overlap: int = 0
) -> list[tuple[int, int]]:
    """Greedy paragraph packing into spans of at most ``size`` runes.

    A paragraph longer than ``size`` is split at whitespace, so some chunks cover only part
    of a paragraph; ``overlap`` makes a chunk start inside the previous one (possibly in the
    previous section), like WeKnora's ``chunk_overlap``.
    """
    if not blocks:
        return []
    spans: list[tuple[int, int]] = []
    pos, final = blocks[0][0], blocks[-1][1]
    while pos < final:
        limit = pos + size
        fitting = [b_end for _, b_end in blocks if pos < b_end <= limit]
        end = max(fitting) if fitting else _split_point(text, pos, limit)
        spans.append((pos, end))
        if end >= final:
            break
        pos = _next_start(text, end, pos, overlap)
    return spans


# --------------------------------------------------------------------------- domain


@dataclass(slots=True)
class Chunk:
    id: str
    knowledge_id: str
    kb_id: str
    chunk_index: int
    start: int
    end: int
    content: str
    chunk_type: str
    source_locators: list[dict[str, Any]]
    parent_chunk_id: str = ""
    children: list[str] = field(default_factory=list)

    def to_json(self, created_at: str) -> dict[str, Any]:
        """``types.Chunk`` (types/chunk.go:132-201)."""
        body: dict[str, Any] = {
            "id": self.id,
            "seq_id": self.chunk_index + 1,
            "tenant_id": _TENANT_ID,
            "knowledge_id": self.knowledge_id,
            "knowledge_base_id": self.kb_id,
            "tag_id": "",
            "content": self.content,
            "content_revision": 0,
            "index_status": "indexed",
            "last_editor_id": "",
            "chunk_index": self.chunk_index,
            "is_enabled": True,
            "flags": 1,
            "status": 2,
            "start_at": self.start,
            "end_at": self.end,
            "pre_chunk_id": "",
            "next_chunk_id": "",
            "chunk_type": self.chunk_type,
            "parent_chunk_id": self.parent_chunk_id,
            "relation_chunks": None,
            "indirect_relation_chunks": None,
            "metadata": None,
            "content_hash": hashlib.md5(self.content.encode()).hexdigest(),
            "image_info": "",
            "created_at": created_at,
            "updated_at": created_at,
            "deleted_at": None,
        }
        if self.source_locators:
            body["source_locators"] = self.source_locators
        return body


@dataclass(slots=True)
class Knowledge:
    id: str
    kb_id: str
    title: str
    file_name: str
    folder_path: str
    text: str
    raw: bytes
    metadata: dict[str, str]
    created_at: str
    channel: str = "api"
    description: str = ""
    custom_metadata: dict[str, Any] = field(default_factory=dict)
    chunk_ids: list[str] = field(default_factory=list)

    def custom_metadata_text(self) -> str:
        """``Knowledge.CustomMetadataText``: sorted ``key: value`` lines."""
        lines = []
        for key in sorted(self.custom_metadata):
            value = self.custom_metadata[key]
            text = "" if value is None else str(value).strip()
            if key.strip() and text:
                lines.append(f"{key.strip()}: {text}")
        return "\n".join(lines)

    def to_json(self, kb_name: str) -> dict[str, Any]:
        """``types.Knowledge`` (types/knowledge.go:169-252)."""
        return {
            "id": self.id,
            "tenant_id": _TENANT_ID,
            "knowledge_base_id": self.kb_id,
            "tags": [],
            "type": "file",
            "title": self.title,
            "description": self.description,
            "source": "",
            "channel": self.channel,
            "parse_status": "completed",
            "pending_subtasks_count": 0,
            "summary_status": "none",
            "enable_status": "enabled",
            "embedding_model_id": "",
            "file_name": self.file_name,
            "folder_path": self.folder_path,
            "file_type": self.file_name.rsplit(".", 1)[-1].lower(),
            "file_size": len(self.raw),
            "file_hash": hashlib.md5(self.raw).hexdigest(),
            "file_path": "",
            "storage_size": len(self.raw),
            "metadata": dict(self.metadata),
            "custom_metadata": dict(self.custom_metadata) or None,
            "last_faq_import_result": None,
            "created_at": self.created_at,
            "updated_at": self.created_at,
            "processed_at": self.created_at,
            "error_message": "",
            "deleted_at": None,
            "knowledge_base_name": kb_name,
        }


@dataclass(frozen=True, slots=True)
class Hit:
    """One retrieval result: ``result`` is what references carry, ``cite`` what the model cites."""

    result: Chunk
    cite: Chunk
    score: float
    sub_chunk_ids: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class ChannelSeed:
    """An embed channel present at startup (``types.EmbedChannel``)."""

    id: str = DEFAULT_CHANNEL_ID
    publish_token: str = DEFAULT_PUBLISH_TOKEN
    allowed_origins: tuple[str, ...] = (DEFAULT_ORIGIN,)
    agent_id: str = DEFAULT_AGENT_ID
    rate_limit_per_minute: int = 30
    rate_limit_per_day: int = 10000
    name: str = "legalbot-public"


@dataclass(frozen=True, slots=True)
class FakeConfig:
    api_key: str = DEFAULT_API_KEY
    signing_key: bytes = b"fake-weknora-system-signing-key"
    kb_id: str = DEFAULT_KB_ID
    chunking: ChunkingConfig = ChunkingConfig()
    channels: tuple[ChannelSeed, ...] = (ChannelSeed(),)
    trusted_proxies: tuple[str, ...] = DEFAULT_TRUSTED_PROXIES
    split_tags: bool = True
    model_id: str = "fake-llm"
    clock: Callable[[], float] = time.time


class AppError(Exception):
    """Rendered as WeKnora's ``ErrorHandler`` envelope."""

    def __init__(self, status: int, message: str, code: int | None = None) -> None:
        super().__init__(message)
        self.status, self.message, self.code = status, message, code or status * 10


class EmbedError(Exception):
    """Rendered as the embed middleware's flat ``{"error": "..."}`` body."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status, self.message = status, message


# --------------------------------------------------------------------------- text helpers

_WORD: Final = re.compile(r"\w+")
#: A sentence ends at ``.``/``;``/``!``/``?`` before a capital or an opening bracket, never
#: after an abbreviation such as ``No.`` and never before a number or lower-case word
#: (``Amendment No. 1``, ``den 1. januar``).
_SENTENCE_END: Final = re.compile(r"(?<=[.;!?])(?<!\bNo\.)(?<!\bnr\.)\s+(?=[A-ZÆØÅ(\"])")


def _terms(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if w not in _STOPWORDS and (len(w) > 1 or w.isdigit())}


def _plain(text: str) -> str:
    """Markdown chunk text reduced to prose (no headings, markup, list or table markers)."""
    return _full_quote(plain_text(text)).replace("<", " ").replace(">", " ").strip()


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    cut = text.rfind(" ", 0, limit)
    return text[: cut if cut > 0 else limit].rstrip(",;: ") + "…"


def _first_sentence(text: str, limit: int = 180) -> str:
    prose = _plain(text)
    sentence = _SENTENCE_END.split(prose, maxsplit=1)[0] if prose else ""
    return _clip(sentence or prose, limit)


def _snippet(content: str, terms: set[str], limit: int = 200) -> str:
    """Rough ``extractSnippetForQueries``: the first sentence that mentions a query term."""
    for sentence in _SENTENCE_END.split(_plain(content)):
        if terms & _terms(sentence):
            return _clip(sentence, limit)
    return _first_sentence(content, limit)


def _kb_tag(title: str, chunk_id: str, kb_id: str) -> str:
    """Public citation tag as ``citationTag`` renders it (modelcontext/citations.go:219-238)."""
    attrs = f'doc="{go_html_escape(title)}" chunk_id="{go_html_escape(chunk_id)}"'
    if kb_id:
        attrs += f' kb_id="{go_html_escape(kb_id)}"'
    return f"<kb {attrs} />"


def _delta_cuts(text: str, split_tags: bool, step: int = 24) -> list[str]:
    """Split answer text into deltas; with ``split_tags`` every ``<kb`` tag is cut twice."""
    cuts = set(range(step, len(text), step))
    if split_tags:
        for match in re.finditer(r"<kb\b[^>]*/>", text):
            cuts.update({match.start() + 3, (match.start() + match.end()) // 2})
    bounds = [0, *sorted(c for c in cuts if 0 < c < len(text)), len(text)]
    return [text[a:b] for a, b in itertools.pairwise(bounds) if b > a]


# --------------------------------------------------------------------------- multipart


def parse_multipart(content_type: str, body: bytes) -> dict[str, tuple[str | None, bytes]]:
    """Parse ``multipart/form-data`` with the stdlib (no python-multipart dependency).

    Returns ``name -> (filename, raw bytes)``; raises ``ValueError`` on malformed input.
    """
    if not content_type.lower().startswith("multipart/form-data") or "boundary=" not in content_type:
        raise ValueError("expected multipart/form-data with a boundary")
    header = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1")
    message = email.parser.BytesParser(policy=email.policy.HTTP).parsebytes(header + body)
    if not message.is_multipart():
        raise ValueError("malformed multipart body")
    fields: dict[str, tuple[str | None, bytes]] = {}
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not isinstance(name, str) or not name:
            raise ValueError("multipart part without a name")
        payload = part.get_payload(decode=True)
        fields[name] = (part.get_filename(), payload if isinstance(payload, bytes) else b"")
    return fields


# --------------------------------------------------------------------------- the fake


class _RateLimiter:
    """Sliding-window counter keyed by string (stands in for WeKnora's Redis Lua limiter)."""

    def __init__(self, window: float, clock: Callable[[], float]) -> None:
        self._window, self._clock = window, clock
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, limit: int) -> bool:
        now = self._clock()
        hits = self._hits[key]
        while hits and hits[0] <= now - self._window:
            hits.popleft()
        if limit > 0 and len(hits) >= limit:
            return False
        hits.append(now)
        return True


@dataclass(slots=True)
class _Session:
    id: str
    title: str
    description: str
    messages: list[dict[str, Any]] = field(default_factory=list)


class FakeWeKnora:
    """All state of one fake WeKnora instance (single tenant, in memory, deterministic)."""

    def __init__(self, config: FakeConfig) -> None:
        self.config = config
        self.kbs: dict[str, dict[str, Any]] = {}
        self.knowledge: dict[str, Knowledge] = {}
        self.chunks: dict[str, Chunk] = {}
        self.sessions: dict[str, _Session] = {}
        self.models: dict[str, dict[str, Any]] = {}
        self.agents: dict[str, dict[str, Any]] = {}
        self.channels: dict[str, dict[str, Any]] = {}
        self.session_tokens: dict[str, tuple[str, float]] = {}
        #: Every chat body as received (embed: after ``patchEmbedChatPayload``), for tests.
        self.chat_requests: list[dict[str, Any]] = []
        self._counter = itertools.count(1)
        self._minute = _RateLimiter(60.0, config.clock)
        self._day = _RateLimiter(86400.0, config.clock)
        self._trusted = [ipaddress.ip_network(n, strict=False) for n in config.trusted_proxies]
        self.create_kb({"name": "legal-docs"}, kb_id=config.kb_id)
        for seed in config.channels:
            self._seed_channel(seed)

    # -- ids / time ------------------------------------------------------------

    def new_id(self, kind: str) -> str:
        """Deterministic UUID per instance (stable across runs with the same call order)."""
        return str(uuid.uuid5(_ID_NAMESPACE, f"{kind}:{next(self._counter)}"))

    def now(self) -> str:
        return _go_time(self.config.clock())

    # -- knowledge bases, agents, channels ----------------------------------------

    def create_kb(self, body: Mapping[str, Any], kb_id: str | None = None) -> dict[str, Any]:
        kb_id = kb_id or self.new_id("kb")
        stamp = self.now()
        kb = {
            **{k: v for k, v in body.items() if k not in ("id", "tenant_id")},
            "id": kb_id,
            "tenant_id": _TENANT_ID,
            "name": str(body.get("name") or kb_id),
            "type": body.get("type", "document"),
            "is_builtin": False,
            "created_at": stamp,
            "updated_at": stamp,
        }
        self.kbs[kb_id] = kb
        return kb

    def _chunking_for(self, kb_id: str) -> ChunkingConfig:
        return ChunkingConfig.from_kb(self.kbs[kb_id].get("chunking_config"), self.config.chunking)

    def _seed_channel(self, seed: ChannelSeed) -> None:
        self.agents.setdefault(
            seed.agent_id,
            {
                "id": seed.agent_id,
                "name": "Legal docs reasoner",
                "is_builtin": False,
                "config": {
                    "agent_mode": "smart-reasoning",
                    "kb_selection_mode": "selected",
                    "knowledge_bases": [self.config.kb_id],
                },
            },
        )
        self.channels[seed.id] = {
            "id": seed.id,
            "name": seed.name,
            "agent_id": seed.agent_id,
            "enabled": True,
            "publish_token": seed.publish_token,
            "allowed_origins": list(seed.allowed_origins),
            "rate_limit_per_minute": seed.rate_limit_per_minute,
            "rate_limit_per_day": seed.rate_limit_per_day,
            "allow_web_search": False,
            "allow_file_upload": False,
        }

    def agent_kb_ids(self, agent_id: str | None) -> list[str]:
        """KBs an agent may search; unknown agents and ``all`` mode search every KB."""
        agent = self.agents.get(agent_id or "")
        config = agent.get("config", {}) if agent else {}
        if config.get("kb_selection_mode") == "selected":
            return [kb for kb in config.get("knowledge_bases", []) if kb in self.kbs]
        return list(self.kbs)

    # -- knowledge -------------------------------------------------------------

    def add_knowledge(
        self,
        kb_id: str,
        upload_name: str,
        raw: bytes,
        metadata: Mapping[str, str],
        *,
        knowledge_id: str | None = None,
        title: str | None = None,
        channel: str = "api",
    ) -> Knowledge:
        """Store an upload and chunk it (the BOM is not part of the rune offsets)."""
        text = raw.decode("utf-8").removeprefix("\ufeff")
        folder, _, file_name = upload_name.replace("\\", "/").rpartition("/")
        kid = knowledge_id or self.new_id("knowledge")
        knowledge = Knowledge(
            id=kid,
            kb_id=kb_id,
            title=title or file_name,
            file_name=file_name,
            folder_path=folder,
            text=text,
            raw=raw,
            metadata=dict(metadata),
            created_at=self.now(),
            channel=channel,
        )
        self.knowledge[kid] = knowledge
        self._chunk(knowledge, self._chunking_for(kb_id))
        return knowledge

    def _chunk(self, knowledge: Knowledge, cfg: ChunkingConfig) -> None:
        text = knowledge.text
        blocks = text_blocks(text)
        if not cfg.parent_child:
            for index, (start, end) in enumerate(
                chunk_spans(text, blocks, cfg.chunk_size, cfg.chunk_overlap)
            ):
                self._add_chunk(knowledge, index, start, end, "text", blocks)
            return
        child_index = 0
        for p_index, (p_start, p_end) in enumerate(chunk_spans(text, blocks, cfg.parent_size)):
            parent = self._add_chunk(knowledge, p_index, p_start, p_end, "parent_text", blocks)
            inner = [(max(s, p_start), min(e, p_end)) for s, e in blocks if s < p_end and e > p_start]
            for c_start, c_end in chunk_spans(text, inner, cfg.child_size):
                child = self._add_chunk(knowledge, child_index, c_start, c_end, "text", blocks)
                child.parent_chunk_id = parent.id
                parent.children.append(child.id)
                child_index += 1

    def _add_chunk(
        self,
        knowledge: Knowledge,
        index: int,
        start: int,
        end: int,
        chunk_type: str,
        blocks: Sequence[tuple[int, int]],
    ) -> Chunk:
        chunk = Chunk(
            id=self.new_id("chunk"),
            knowledge_id=knowledge.id,
            kb_id=knowledge.kb_id,
            chunk_index=index,
            start=start,
            end=end,
            content=knowledge.text[start:end],
            chunk_type=chunk_type,
            source_locators=locators_for(knowledge.text, blocks, start, end),
        )
        self.chunks[chunk.id] = chunk
        knowledge.chunk_ids.append(chunk.id)
        return chunk

    def delete_knowledge(self, knowledge_id: str) -> None:
        knowledge = self.knowledge.pop(knowledge_id)
        for chunk_id in knowledge.chunk_ids:
            self.chunks.pop(chunk_id, None)

    def find_duplicate(self, kb_id: str, raw: bytes, file_type: str) -> Knowledge | None:
        """WeKnora dedups by MD5 of the bytes + file type within a KB (knowledge_create.go)."""
        digest = hashlib.md5(raw).digest()
        return next(
            (
                k
                for k in self.knowledge.values()
                if k.kb_id == kb_id
                and k.file_name.rsplit(".", 1)[-1].lower() == file_type
                and hashlib.md5(k.raw).digest() == digest
            ),
            None,
        )

    def load_anchor_store(self, path: str | os.PathLike[str]) -> int:
        """Preload the pages of an anchor store under their stored knowledge ids.

        This makes the fake agree with a BFF reading the same store without running ingest.
        Retired entries and entries whose sha no longer matches the page are skipped.
        """
        store = AnchorStore.load(path)
        if store.kb_id not in self.kbs:
            self.create_kb({"name": "legal-docs"}, kb_id=store.kb_id)
            for seed in self.config.channels:
                config = self.agents[seed.agent_id].setdefault("config", {})
                config.setdefault("knowledge_bases", []).append(store.kb_id)
        loaded = 0
        for kid, entry in store.knowledge.items():
            page = store.pages.get(entry["src"])
            if entry.get("retired") or page is None or page["sha256"] != entry["sha256"]:
                continue
            self.add_knowledge(
                store.kb_id,
                page["upload_name"],
                page["text"].encode("utf-8"),
                {
                    "page_url": page["page_url"],
                    "url": store.site_url + page["page_url"],
                    "src": page["src"],
                    "sha256": page["sha256"],
                },
                knowledge_id=kid,
                title=page["title"],
            )
            loaded += 1
        return loaded

    # -- retrieval ---------------------------------------------------------------

    def search(self, query: str, kb_ids: Iterable[str], limit: int) -> list[Hit]:
        """IDF-weighted keyword overlap; parent-child hits collapse to their parent.

        The score is the share of the query's IDF mass a chunk (plus its document title)
        covers, so rare legal terms outweigh common words. Ties keep insertion order.
        """
        terms = _terms(query)
        scope = set(kb_ids)
        candidates = [
            (chunk, _terms(chunk.content + " " + self.knowledge[chunk.knowledge_id].title))
            for chunk in self.chunks.values()
            if chunk.kb_id in scope and chunk.chunk_type == "text"
        ]
        if not terms or not candidates:
            return []
        idf = {
            term: math.log(1 + len(candidates) / (1 + sum(term in words for _, words in candidates)))
            for term in terms
        }
        total = sum(idf.values())
        scored: list[tuple[float, int, Chunk]] = []
        for order, (chunk, words) in enumerate(candidates):
            if matched := terms & words:
                scored.append((sum(idf[t] for t in matched) / total, order, chunk))
        scored.sort(key=lambda item: (-item[0], item[1]))
        hits: list[Hit] = []
        by_parent: dict[str, int] = {}
        for score, _, chunk in scored:
            parent = self.chunks.get(chunk.parent_chunk_id)
            if parent is not None and parent.id in by_parent:
                prev = hits[by_parent[parent.id]]
                hits[by_parent[parent.id]] = replace(prev, sub_chunk_ids=(*prev.sub_chunk_ids, chunk.id))
            elif len(hits) < limit and parent is not None:
                by_parent[parent.id] = len(hits)
                hits.append(Hit(parent, chunk, round(score, 4), (chunk.id,)))
            elif len(hits) < limit:
                hits.append(Hit(chunk, chunk, round(score, 4)))
        return hits

    def search_result(self, hit: Hit) -> dict[str, Any]:
        """Full ``types.SearchResult`` (types/search.go:159-243), as in messages/load."""
        chunk, knowledge = hit.result, self.knowledge[hit.result.knowledge_id]
        body: dict[str, Any] = {
            "id": chunk.id,
            "content": chunk.content,
            "knowledge_id": knowledge.id,
            "chunk_index": chunk.chunk_index,
            "knowledge_title": knowledge.title,
            "start_at": chunk.start,
            "end_at": chunk.end,
            "seq": chunk.chunk_index,
            "score": hit.score,
            "match_type": _MATCH_TYPE_KEYWORDS,
            "sub_chunk_id": list(hit.sub_chunk_ids) or None,
            "metadata": dict(knowledge.metadata),
            "chunk_type": chunk.chunk_type,
            "parent_chunk_id": chunk.parent_chunk_id,
            "image_info": "",
            "knowledge_filename": knowledge.file_name,
            "knowledge_source": "",
            "knowledge_channel": knowledge.channel,
            "knowledge_base_id": knowledge.kb_id,
        }
        if knowledge.description:
            body["knowledge_description"] = knowledge.description
        if custom := knowledge.custom_metadata_text():
            body["knowledge_custom_metadata"] = custom
        if chunk.source_locators:
            body["source_locators"] = chunk.source_locators
        return body

    def tool_row(self, hit: Hit, index: int, query: str) -> dict[str, Any]:
        """One ``search_results`` row (agent/tools/search_knowledge.go:1121-1156)."""
        chunk, knowledge = hit.result, self.knowledge[hit.result.knowledge_id]
        row: dict[str, Any] = {
            "result_index": index,
            "content": chunk.content,
            "chunk_type": chunk.chunk_type,
            "knowledge_id": knowledge.id,
            "knowledge_base_id": knowledge.kb_id,
            "knowledge_title": knowledge.title,
            "knowledge_metadata": knowledge.custom_metadata_text(),
            "match_type": _MATCH_TYPE_KEYWORDS,
            "match_snippet": _snippet(chunk.content, _terms(query)),
            "score": hit.score,
            "source_query": query,
            "query_type": "hybrid",
            "knowledge_base_type": "document",
            "chunk_id": chunk.id,
            "chunk_index": chunk.chunk_index,
        }
        if knowledge.file_name:
            row["knowledge_filename"] = knowledge.file_name
        if chunk.source_locators:
            row["source_locators"] = chunk.source_locators
        return row

    # -- sessions & chat -----------------------------------------------------------

    def create_session(self, title: str, description: str = "") -> _Session:
        session = _Session(self.new_id("session"), title, description)
        self.sessions[session.id] = session
        return session

    def agent_turn(
        self, session: _Session, query: str, kb_ids: list[str], request_id: str, agent_id: str
    ) -> list[dict[str, Any]]:
        """Run one smart-reasoning turn; return its ``StreamResponse`` frames and persist it."""
        user_id, assistant_id = self.new_id("message"), self.new_id("message")
        stamp = self.now()
        hits = self.search(query, kb_ids, _TOOL_RESULT_LIMIT)
        call_id = f"call_{self.new_id('tool')[:8]}"
        answer = self._compose_answer(hits[:_MAX_CITED], _terms(query))

        def frame(kind: str, content: str = "", done: bool = False, **extra: Any) -> dict[str, Any]:
            return {
                "id": request_id,
                "response_type": kind,
                "content": content,
                "done": done,
                **extra,
            }

        frames = [
            frame(
                "agent_query",
                done=True,
                session_id=session.id,
                assistant_message_id=assistant_id,
                data={
                    "session_id": session.id,
                    "assistant_message_id": assistant_id,
                    "user_message_id": user_id,
                    "user_created_at": stamp,
                    "assistant_created_at": stamp,
                },
            ),
            {"response_type": "heartbeat"},
            *self._thinking_frames(frame, query),
            frame(
                "tool_call",
                "Calling tool: search_knowledge",
                data={
                    "tool_name": "search_knowledge",
                    "arguments": {"query": query, "mode": "hybrid"},
                    "tool_call_id": call_id,
                },
            ),
            frame(
                "tool_result",
                f"Knowledge search returned {len(hits)} result(s) (details omitted from history)"
                if hits
                else "",
                data=self._tool_result_data(hits, query, kb_ids, call_id),
            ),
            *self._answer_frames(frame, answer),
        ]
        usage = {
            "prompt_tokens": 900,
            "completion_tokens": len(answer) // 4,
            "total_tokens": 900 + len(answer) // 4,
            "cache_reported": False,
        }
        frames.append(
            frame(
                "complete",
                done=True,
                data={
                    "total_steps": 2,
                    "total_duration_ms": 42,
                    "final_content": answer,
                    "usage": usage,
                    "model_id": self.config.model_id,
                },
                usage=usage,
            )
        )
        session.messages += [
            self._message(user_id, session.id, request_id, "user", query, [], stamp),
            {
                **self._message(
                    assistant_id,
                    session.id,
                    request_id,
                    "assistant",
                    answer,
                    [self.search_result(hit) for hit in hits],
                    stamp,
                ),
                "agent_id": agent_id,
                "agent_duration_ms": 42,
                "usage": usage,
                "model_id": self.config.model_id,
            },
        ]
        return frames

    def _thinking_frames(self, frame: Callable[..., dict[str, Any]], query: str) -> list[dict[str, Any]]:
        event = {"event_id": "thinking-1"}
        done = {**event, "duration_ms": 5, "completed_at": int(self.config.clock())}
        return [
            frame("thinking", f"{THINKING_MARKER} The user asks: ", data=event),
            frame("thinking", f"{query!r}. I should search the knowledge base.", data=event),
            frame("thinking", "", True, data=done),
        ]

    def _tool_result_data(
        self, hits: list[Hit], query: str, kb_ids: list[str], call_id: str
    ) -> dict[str, Any]:
        kb_counts: dict[str, int] = defaultdict(int)
        for hit in hits:
            kb_counts[hit.result.kb_id] += 1
        data: dict[str, Any] = {
            "tool_name": "search_knowledge",
            "success": True,
            "error": "",
            "duration_ms": 12,
            "tool_call_id": call_id,
            "knowledge_base_ids": kb_ids,
            "query": query,
            "queries": [query],
            "mode": "hybrid",
            "results": [self.tool_row(hit, i, query) for i, hit in enumerate(hits, start=1)],
            "count": len(hits),
            "display_type": "search_results",
        }
        if hits:
            data["kb_counts"] = dict(kb_counts)
        return data

    def _compose_answer(self, cited: list[Hit], terms: set[str]) -> str:
        if not cited:
            return (
                "I could not find provisions in the published documents that address this "
                "question. Please rephrase it or consult the documents directly."
            )
        lines = ["Here is what the published documents provide:", ""]
        for number, hit in enumerate(cited, start=1):
            knowledge = self.knowledge[hit.cite.knowledge_id]
            tag = _kb_tag(knowledge.title, hit.cite.id, knowledge.kb_id)
            sentence = _snippet(hit.cite.content, terms) or f"See {knowledge.title}."
            lines.append(f"{number}. {sentence} {tag}")
        return "\n".join(lines)

    def _answer_frames(self, frame: Callable[..., dict[str, Any]], answer: str) -> list[dict[str, Any]]:
        event = {"event_id": "answer-1"}
        pieces = _delta_cuts(answer, self.config.split_tags)
        deltas = [frame("answer", piece, data=event) for piece in pieces]
        done = {**event, "duration_ms": 20, "completed_at": int(self.config.clock())}
        return [*deltas, frame("answer", "", True, data=done)]

    def _message(
        self,
        message_id: str,
        session_id: str,
        request_id: str,
        role: str,
        content: str,
        refs: list[dict[str, Any]],
        stamp: str,
    ) -> dict[str, Any]:
        """``types.Message`` (types/message.go:473-552)."""
        return {
            "id": message_id,
            "session_id": session_id,
            "request_id": request_id,
            "content": content,
            "role": role,
            "knowledge_references": refs,
            "is_completed": True,
            "created_at": stamp,
            "updated_at": stamp,
            "channel": "api",
        }

    # -- embed ------------------------------------------------------------------------

    def client_ip(self, peer: str | None, forwarded: str | None) -> str:
        """Gin ``ClientIP`` with trusted proxies: walk ``X-Forwarded-For`` right to left."""
        peer = peer or ""
        if not forwarded or not self._is_trusted(peer):
            return peer
        items = [item.strip() for item in forwarded.split(",")]
        for index in range(len(items) - 1, -1, -1):
            try:
                ip = ipaddress.ip_address(items[index])
            except ValueError:
                break
            if index == 0 or not self._is_trusted(str(ip)):
                return items[index]
        return peer

    def _is_trusted(self, value: str) -> bool:
        try:
            ip = ipaddress.ip_address(value)
        except ValueError:
            return False
        return any(ip in network for network in self._trusted)

    def embed_auth(self, channel_id: str, request: Request) -> tuple[dict[str, Any], str]:
        """``EmbedAuth`` middleware: token, origin, then per-IP/channel/day rate limits."""
        auth = request.headers.get("authorization", "")
        token = auth.removeprefix("Embed ").strip() if auth.startswith("Embed ") else ""
        if not token:
            raise EmbedError(401, "embed publish token is required")
        channel = self.channels.get(channel_id)
        if token.startswith("ems_"):
            grant = self.session_tokens.get(token)
            if grant is None or grant[0] != channel_id or grant[1] <= self.config.clock():
                raise EmbedError(401, "invalid embed channel or token")
        elif channel is None or not hmac.compare_digest(token, channel["publish_token"]):
            raise EmbedError(401, "invalid embed channel or token")
        if channel is None:
            raise EmbedError(401, "invalid embed channel or token")
        if not channel["enabled"]:
            raise EmbedError(403, "embed channel is disabled")
        if not self._origin_allowed(request, channel["allowed_origins"]):
            raise EmbedError(403, "origin not allowed")
        ip = self.client_ip(
            request.client.host if request.client else None, request.headers.get("x-forwarded-for")
        )
        per_minute = int(channel["rate_limit_per_minute"])
        if not self._minute.allow(f"{channel_id}:{ip}", per_minute):
            raise EmbedError(429, "rate limit exceeded")
        global_budget = max(per_minute * _EMBED_GLOBAL_FACTOR, _EMBED_GLOBAL_FLOOR)
        if not self._minute.allow(f"{channel_id}:__global", global_budget):
            raise EmbedError(429, "rate limit exceeded")
        if not self._day.allow(channel_id, int(channel["rate_limit_per_day"])):
            raise EmbedError(429, "daily request limit exceeded")
        return channel, token

    @staticmethod
    def _origin_allowed(request: Request, allowed: list[str]) -> bool:
        origin = request.headers.get("origin", "").strip()
        if not origin and (referer := request.headers.get("referer", "").strip()):
            scheme, _, rest = referer.partition("://")
            origin = f"{scheme}://{rest.split('/', 1)[0]}" if rest else ""
        if request.headers.get("sec-fetch-site") == "same-origin":
            return True
        origin = origin.rstrip("/").lower()
        for entry in (a.rstrip("/").lower() for a in allowed):
            if entry == origin:
                return True
            if "://*." in entry:
                scheme, _, suffix = entry.partition("://*.")
                if origin.startswith(f"{scheme}://") and origin.endswith(f".{suffix}"):
                    return True
        return False

    def issue_session_token(self, channel_id: str) -> str:
        token = "ems_" + base64.urlsafe_b64encode(os.urandom(24)).decode().rstrip("=")
        self.session_tokens[token] = (channel_id, self.config.clock() + EMBED_SESSION_TTL)
        return token

    def sign_session(self, channel: Mapping[str, Any], session_id: str) -> str:
        """``SignEmbedSessionHandle`` (service/embed_session.go:173-186)."""
        message = f"embed-session:v2|{channel['publish_token']}|{channel['id']}|{session_id}"
        digest = hmac.new(self.config.signing_key, message.encode(), hashlib.sha256).digest()
        return base64.urlsafe_b64encode(digest).decode().rstrip("=")

    def embed_session(self, channel: Mapping[str, Any], session_id: str, sig: str) -> _Session:
        """``ensureEmbedSession``: the session must belong to the channel and carry its sig."""
        session = self.sessions.get(session_id)
        if session is None:
            raise EmbedError(404, "session not found")
        if session.description != _embed_marker(channel["id"]):
            raise EmbedError(403, "session not allowed for this embed channel")
        if not sig.strip() or not hmac.compare_digest(self.sign_session(channel, session_id), sig.strip()):
            raise EmbedError(403, "session signature invalid")
        return session


def _embed_marker(channel_id: str) -> str:
    return f"embed:{channel_id}"


# --------------------------------------------------------------------------- HTTP layer


def _ok(data: Any, status: int = 200, **extra: Any) -> JSONResponse:
    return JSONResponse({"success": True, "data": data, **extra}, status_code=status)


def _sse(frames: list[dict[str, Any]]) -> StreamingResponse:
    async def body() -> AsyncIterator[bytes]:
        for payload in frames:
            yield sse_frame(payload)

    return StreamingResponse(
        body(),
        media_type="text/event-stream;charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


async def _json_body(request: Request) -> dict[str, Any]:
    raw = await request.body()
    if len(raw) > _MAX_JSON_BYTES:
        raise AppError(413, "request body too large")
    try:
        body = json.loads(raw or b"{}")
    except json.JSONDecodeError:
        raise AppError(400, "invalid JSON body") from None
    if not isinstance(body, dict):
        raise AppError(400, "invalid JSON body")
    return body


def _query_of(body: Mapping[str, Any]) -> str:
    query = body.get("query")
    if not isinstance(query, str) or not query.strip():
        raise AppError(400, "query is required")
    return query.strip()


def _str_field(body: Mapping[str, Any], key: str) -> str:
    value = body.get(key)
    return value if isinstance(value, str) else ""


def _require(mapping: Mapping[str, Any], key: str, what: str) -> Any:
    if key not in mapping:
        raise AppError(404, f"{what} not found")
    return mapping[key]


def create_app(
    anchor_store_path: str | os.PathLike[str] | None = None, config: FakeConfig | None = None
) -> FastAPI:
    """Build the fake. ``app.state.fake`` exposes the :class:`FakeWeKnora` state to tests."""
    fake = FakeWeKnora(config or FakeConfig())
    if anchor_store_path is not None:
        fake.load_anchor_store(anchor_store_path)
    app = FastAPI(title="fake WeKnora", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.fake = fake

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        body = {"success": False, "error": {"code": exc.code, "message": exc.message}}
        return JSONResponse(body, status_code=exc.status)

    @app.exception_handler(EmbedError)
    async def _embed_error(_: Request, exc: EmbedError) -> JSONResponse:
        return JSONResponse({"error": exc.message}, status_code=exc.status)

    @app.middleware("http")
    async def _api_key(request: Request, call_next: Callable[[Request], Any]) -> Response:
        path = request.url.path
        if path.startswith(API) and not path.startswith(f"{API}/embed/"):
            supplied = request.headers.get("x-api-key", "")
            if not hmac.compare_digest(supplied.encode(), fake.config.api_key.encode()):
                body = {"success": False, "error": {"code": 4010, "message": "Unauthorized"}}
                return JSONResponse(body, status_code=401)
        response: Response = await call_next(request)
        return response

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    _register_admin_routes(app, fake)
    _register_knowledge_routes(app, fake)
    _register_chat_routes(app, fake)
    _register_embed_routes(app, fake)
    return app


def _register_admin_routes(app: FastAPI, fake: FakeWeKnora) -> None:
    """Models, KBs, agents and embed-channel management (what ``legalbot.bootstrap`` calls)."""

    @app.get(f"{API}/models")
    async def list_models() -> JSONResponse:
        return _ok(list(fake.models.values()))

    @app.post(f"{API}/models")
    async def create_model(request: Request) -> JSONResponse:
        body = await _json_body(request)
        model = {**body, "id": fake.new_id("model"), "tenant_id": _TENANT_ID, "is_builtin": False}
        fake.models[model["id"]] = model
        return _ok(model, 201)

    @app.put(f"{API}/models/{{model_id}}")
    async def update_model(model_id: str, request: Request) -> JSONResponse:
        model = _require(fake.models, model_id, "model")
        model.update(await _json_body(request))
        return _ok(model)

    @app.put(f"{API}/models/{{model_id}}/credentials")
    async def set_model_credentials(model_id: str, request: Request) -> JSONResponse:
        _require(fake.models, model_id, "model")["parameters"].update(await _json_body(request))
        return _ok({})

    @app.get(f"{API}/knowledge-bases")
    async def list_kbs() -> JSONResponse:
        return _ok(list(fake.kbs.values()))

    @app.post(f"{API}/knowledge-bases")
    async def create_kb(request: Request) -> JSONResponse:
        return _ok(fake.create_kb(await _json_body(request)), 201)

    @app.get(f"{API}/knowledge-bases/{{kb_id}}")
    async def get_kb(kb_id: str) -> JSONResponse:
        return _ok(_require(fake.kbs, kb_id, "knowledge base"))

    @app.get(f"{API}/agents")
    async def list_agents() -> JSONResponse:
        return _ok(list(fake.agents.values()))

    @app.post(f"{API}/agents")
    async def create_agent(request: Request) -> JSONResponse:
        body = await _json_body(request)
        agent = {**body, "id": fake.new_id("agent"), "is_builtin": False}
        fake.agents[agent["id"]] = agent
        return _ok(agent, 201)

    @app.put(f"{API}/agents/{{agent_id}}")
    async def update_agent(agent_id: str, request: Request) -> JSONResponse:
        _require(fake.agents, agent_id, "agent")
        fake.agents[agent_id] = {**await _json_body(request), "id": agent_id, "is_builtin": False}
        return _ok(fake.agents[agent_id])

    def public(channel: Mapping[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in channel.items() if k != "publish_token"}

    @app.get(f"{API}/agents/{{agent_id}}/embed-channels")
    async def list_channels(agent_id: str) -> JSONResponse:
        return _ok([public(c) for c in fake.channels.values() if c["agent_id"] == agent_id])

    @app.post(f"{API}/agents/{{agent_id}}/embed-channels")
    async def create_channel(agent_id: str, request: Request) -> JSONResponse:
        _require(fake.agents, agent_id, "agent")
        body = await _json_body(request)
        channel = {
            "rate_limit_per_minute": 30,
            "rate_limit_per_day": 10000,
            "enabled": True,
            **body,
            "id": fake.new_id("channel"),
            "agent_id": agent_id,
            "publish_token": "em_" + base64.urlsafe_b64encode(os.urandom(24)).decode().rstrip("="),
        }
        fake.channels[channel["id"]] = channel
        return _ok(channel, 201)

    @app.put(f"{API}/embed-channels/{{channel_id}}")
    async def update_channel(channel_id: str, request: Request) -> JSONResponse:
        channel = _require(fake.channels, channel_id, "embed channel")
        body = await _json_body(request)
        channel.update({k: v for k, v in body.items() if k not in ("id", "agent_id", "publish_token")})
        return _ok(public(channel))

    @app.post(f"{API}/embed-channels/{{channel_id}}/rotate-token")
    async def rotate_token(channel_id: str) -> JSONResponse:
        channel = _require(fake.channels, channel_id, "embed channel")
        channel["publish_token"] = "em_" + base64.urlsafe_b64encode(os.urandom(24)).decode().rstrip("=")
        return _ok(channel)


def _register_knowledge_routes(app: FastAPI, fake: FakeWeKnora) -> None:
    """Upload/poll/update/delete knowledge and list chunks (what ``legalbot.ingest`` calls)."""

    def knowledge_json(knowledge: Knowledge) -> dict[str, Any]:
        return knowledge.to_json(fake.kbs.get(knowledge.kb_id, {}).get("name", ""))

    @app.post(f"{API}/knowledge-bases/{{kb_id}}/knowledge/file")
    async def upload(kb_id: str, request: Request) -> JSONResponse:
        _require(fake.kbs, kb_id, "knowledge base")
        raw_body = await request.body()
        if len(raw_body) > _MAX_UPLOAD_BYTES:
            raise AppError(413, "file too large")
        upload_name, raw, metadata, channel = _upload_fields(
            request.headers.get("content-type", ""), raw_body
        )
        duplicate = fake.find_duplicate(kb_id, raw, upload_name.rsplit(".", 1)[-1].lower())
        if duplicate is not None:
            return JSONResponse(
                {
                    "success": False,
                    "message": "file already exists",
                    "data": knowledge_json(duplicate),
                    "code": "duplicate_file",
                },
                status_code=409,
            )
        try:
            knowledge = fake.add_knowledge(kb_id, upload_name, raw, metadata, channel=channel)
        except UnicodeDecodeError:
            raise AppError(400, "file is not valid UTF-8") from None
        return _ok(knowledge_json(knowledge))

    @app.get(f"{API}/knowledge/{{knowledge_id}}")
    async def get_knowledge(knowledge_id: str) -> JSONResponse:
        return _ok(knowledge_json(_require(fake.knowledge, knowledge_id, "knowledge")))

    @app.put(f"{API}/knowledge/{{knowledge_id}}")
    async def update_knowledge(knowledge_id: str, request: Request) -> JSONResponse:
        knowledge: Knowledge = _require(fake.knowledge, knowledge_id, "knowledge")
        body = await _json_body(request)
        if isinstance(body.get("title"), str):
            knowledge.title = body["title"]
        if isinstance(body.get("description"), str):
            knowledge.description = body["description"]
        if isinstance(body.get("custom_metadata"), dict):
            if len(body["custom_metadata"]) > 20:
                raise AppError(400, "custom_metadata allows at most 20 keys")
            knowledge.custom_metadata = dict(body["custom_metadata"])
        return _ok(knowledge_json(knowledge))

    @app.delete(f"{API}/knowledge/{{knowledge_id}}")
    async def delete_knowledge(knowledge_id: str) -> JSONResponse:
        _require(fake.knowledge, knowledge_id, "knowledge")
        fake.delete_knowledge(knowledge_id)
        return _ok({"task_id": fake.new_id("task")}, message="Delete task submitted")

    @app.post(f"{API}/knowledge/batch-delete")
    async def batch_delete(request: Request) -> JSONResponse:
        body = await _json_body(request)
        ids = body.get("ids")
        if not isinstance(body.get("kb_id"), str) or not isinstance(ids, list) or not ids:
            raise AppError(400, "ids cannot be empty")
        if len(ids) > 200:
            raise AppError(400, "too many ids (max 200 per batch)")
        if any(fake.knowledge.get(i) is None or fake.knowledge[i].kb_id != body["kb_id"] for i in ids):
            raise AppError(400, "One or more knowledge entries not found")
        for knowledge_id in ids:
            fake.delete_knowledge(knowledge_id)
        return _ok({"task_id": fake.new_id("task")}, message="Delete task submitted")

    @app.get(f"{API}/chunks/by-id/{{chunk_id}}")
    async def chunk_by_id(chunk_id: str) -> JSONResponse:
        chunk: Chunk = _require(fake.chunks, chunk_id, "chunk")
        return _ok(chunk.to_json(fake.knowledge[chunk.knowledge_id].created_at))

    @app.get(f"{API}/chunks/{{knowledge_id}}")
    async def list_chunks(knowledge_id: str, request: Request) -> JSONResponse:
        knowledge: Knowledge = _require(fake.knowledge, knowledge_id, "knowledge")
        page = _int_param(request, "page", 1, 1, 10000)
        size = _int_param(request, "page_size", 10, 1, 100)
        types = request.query_params.getlist("chunk_type") or ["text"]
        rows = [fake.chunks[c] for c in knowledge.chunk_ids if fake.chunks[c].chunk_type in types]
        window = rows[(page - 1) * size : page * size]
        return _ok(
            [chunk.to_json(knowledge.created_at) for chunk in window],
            total=len(rows),
            page=page,
            page_size=size,
        )


def _upload_fields(content_type: str, body: bytes) -> tuple[str, bytes, dict[str, str], str]:
    """Validate the upload form: ``(fileName, file bytes, metadata, channel)``."""
    try:
        form = parse_multipart(content_type, body)
        filename, raw = form["file"]
        upload_name = form.get("fileName", (None, b""))[1].decode("utf-8") or filename or ""
        channel = form.get("channel", (None, b""))[1].decode("utf-8") or "api"
    except KeyError:
        raise AppError(400, "file is required") from None
    except (ValueError, UnicodeDecodeError) as exc:
        raise AppError(400, f"invalid upload form: {exc.__class__.__name__}") from None
    parts = upload_name.replace("\\", "/").split("/")
    if upload_name.startswith("/") or any(p in ("", ".", "..") for p in parts):
        raise AppError(400, "invalid fileName")
    if not upload_name.lower().endswith((".md", ".markdown", ".txt")):
        raise AppError(400, "unsupported file type")
    return upload_name, raw, _parse_metadata(form.get("metadata", (None, b""))[1]), channel


def _parse_metadata(raw: bytes) -> dict[str, str]:
    """The upload ``metadata`` field: a JSON string→string map (handler/knowledge.go:424)."""
    if not raw.strip():
        return {}
    try:
        value = json.loads(raw)
    except json.JSONDecodeError:
        raise AppError(400, "invalid metadata") from None
    if not isinstance(value, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in value.items()
    ):
        raise AppError(400, "invalid metadata")
    return value


def _int_param(request: Request, name: str, default: int, low: int, high: int) -> int:
    raw = request.query_params.get(name)
    if raw is None:
        return default
    try:
        return min(max(int(raw), low), high)
    except ValueError:
        raise AppError(400, f"invalid {name}") from None


def _register_chat_routes(app: FastAPI, fake: FakeWeKnora) -> None:
    """API-key chat surface: sessions, agent-chat SSE, message history."""

    @app.post(f"{API}/sessions")
    async def create_session(request: Request) -> JSONResponse:
        body = await _json_body(request)
        title = _str_field(body, "title")
        session = fake.create_session(title)
        return _ok({"id": session.id, "kind": "", "title": title, "tenant_id": _TENANT_ID}, 201)

    @app.post(f"{API}/agent-chat/{{session_id}}")
    async def agent_chat(session_id: str, request: Request) -> StreamingResponse:
        session: _Session = _require(fake.sessions, session_id, "session")
        body = await _json_body(request)
        query = _query_of(body)
        agent_id = _str_field(body, "agent_id")
        if body.get("agent_enabled") and not agent_id:
            raise AppError(400, "agent_id is required when agent mode is enabled")
        requested = body.get("knowledge_base_ids")
        kb_ids = (
            [kb for kb in requested if isinstance(kb, str) and kb in fake.kbs]
            if isinstance(requested, list) and requested
            else fake.agent_kb_ids(agent_id)
        )
        fake.chat_requests.append(body)
        request_id = request.headers.get("x-request-id") or fake.new_id("request")
        return _sse(fake.agent_turn(session, query, kb_ids, request_id, agent_id))

    @app.get(f"{API}/messages/{{session_id}}/load")
    async def load_messages(session_id: str, request: Request) -> JSONResponse:
        session: _Session = _require(fake.sessions, session_id, "session")
        limit = _int_param(request, "limit", 20, 1, 100)
        return _ok(session.messages[-limit:])


#: Fields ``patchEmbedChatPayload`` forces empty or deletes (handler/embed_channel.go:944-1004).
_EMBED_EMPTIED: Final = (
    "knowledge_base_ids",
    "knowledge_ids",
    "tag_ids",
    "mentioned_items",
    "skill_names",
    "mcp_service_ids",
)
_EMBED_DELETED: Final = (
    "agent_source_tenant_id",
    "summary_model_id",
    "question_origin",
    "page_context",
    "images",
    "attachment_uploads",
    "attachment_ids",
)


def _register_embed_routes(app: FastAPI, fake: FakeWeKnora) -> None:
    """Anonymous embed channel: exchange, sessions, agent-chat, history, chunk lookup."""
    base = f"{API}/embed/{{channel_id}}"

    @app.post(f"{base}/exchange")
    async def exchange(channel_id: str, request: Request) -> JSONResponse:
        _, token = fake.embed_auth(channel_id, request)
        if token.startswith("ems_"):
            raise EmbedError(403, "publish token required")
        session_token = fake.issue_session_token(channel_id)
        return _ok({"session_token": session_token, "expires_in": EMBED_SESSION_TTL})

    @app.post(f"{base}/sessions")
    async def create_session(channel_id: str, request: Request) -> JSONResponse:
        channel, _ = fake.embed_auth(channel_id, request)
        session = fake.create_session("", _embed_marker(channel_id))
        return _ok({"id": session.id, "sig": fake.sign_session(channel, session.id)}, 201)

    @app.post(f"{base}/agent-chat/{{session_id}}")
    async def agent_chat(channel_id: str, session_id: str, request: Request) -> StreamingResponse:
        channel, _ = fake.embed_auth(channel_id, request)
        session = fake.embed_session(channel, session_id, request.headers.get("x-embed-session", ""))
        body = await _json_body(request)
        patched = {k: v for k, v in body.items() if k not in _EMBED_DELETED}
        patched.update({key: [] for key in _EMBED_EMPTIED})
        patched["agent_id"] = channel["agent_id"]
        patched["web_search_enabled"] = bool(channel.get("allow_web_search")) and bool(
            body.get("web_search_enabled")
        )
        query = _query_of(patched)
        fake.chat_requests.append(patched)
        request_id = request.headers.get("x-request-id") or fake.new_id("request")
        kb_ids = fake.agent_kb_ids(channel["agent_id"])
        return _sse(fake.agent_turn(session, query, kb_ids, request_id, channel["agent_id"]))

    @app.get(f"{base}/messages/{{session_id}}/load")
    async def load_messages(channel_id: str, session_id: str, request: Request) -> JSONResponse:
        channel, _ = fake.embed_auth(channel_id, request)
        session = fake.embed_session(channel, session_id, request.headers.get("x-embed-session", ""))
        limit = _int_param(request, "limit", 20, 1, 100)
        return _ok(session.messages[-limit:])

    @app.get(f"{base}/chunks/{{chunk_id}}")
    async def chunk(channel_id: str, chunk_id: str, request: Request) -> JSONResponse:
        channel, _ = fake.embed_auth(channel_id, request)
        found = fake.chunks.get(chunk_id)
        if found is None:
            raise EmbedError(404, "chunk not found")
        if found.kb_id not in fake.agent_kb_ids(channel["agent_id"]):
            raise EmbedError(403, "chunk not accessible")
        return _ok(found.to_json(fake.knowledge[found.knowledge_id].created_at))


# --------------------------------------------------------------------------- CLI


def _parser() -> argparse.ArgumentParser:
    env = os.environ.get
    parser = argparse.ArgumentParser(
        prog="python -m legalbot.mock.fake_weknora", description=__doc__.split("\n")[0]
    )
    parser.add_argument("--host", default=env("FAKE_WEKNORA_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(env("FAKE_WEKNORA_PORT", "8080")))
    parser.add_argument("--anchor-store", type=Path, default=env("ANCHOR_STORE") or None)
    parser.add_argument("--kb-id", default=env("FAKE_WEKNORA_KB_ID", DEFAULT_KB_ID))
    parser.add_argument("--api-key", default=env("FAKE_WEKNORA_API_KEY", DEFAULT_API_KEY))
    parser.add_argument("--channel-id", default=env("FAKE_WEKNORA_CHANNEL_ID", DEFAULT_CHANNEL_ID))
    parser.add_argument("--publish-token", default=env("FAKE_WEKNORA_PUBLISH_TOKEN", DEFAULT_PUBLISH_TOKEN))
    parser.add_argument(
        "--allowed-origin",
        action="append",
        default=None,
        help="embed channel origin allowlist entry (repeatable)",
    )
    parser.add_argument("--rate-per-minute", type=int, default=30)
    parser.add_argument("--rate-per-day", type=int, default=10000)
    parser.add_argument(
        "--parent-child",
        action="store_true",
        help="parent/child chunking: inline <kb chunk_id> names a sub-chunk",
    )
    parser.add_argument("--chunk-size", type=int, default=600)
    return parser


def config_from_args(args: argparse.Namespace) -> FakeConfig:
    origins = args.allowed_origin or [
        o.strip() for o in os.environ.get("FAKE_WEKNORA_ORIGINS", DEFAULT_ORIGIN).split(",") if o.strip()
    ]
    if not args.publish_token.startswith("em_"):
        raise SystemExit("--publish-token must start with em_")
    signing_key = os.environ.get("SYSTEM_SIGNING_KEY", "")
    return FakeConfig(
        api_key=args.api_key,
        signing_key=signing_key.encode() if len(signing_key) >= 16 else os.urandom(32),
        kb_id=args.kb_id,
        chunking=ChunkingConfig(chunk_size=args.chunk_size, parent_child=args.parent_child),
        channels=(
            ChannelSeed(
                id=args.channel_id,
                publish_token=args.publish_token,
                allowed_origins=tuple(origins),
                rate_limit_per_minute=args.rate_per_minute,
                rate_limit_per_day=args.rate_per_day,
            ),
        ),
    )


def main(argv: list[str] | None = None) -> None:
    import uvicorn

    args = _parser().parse_args(argv)
    app = create_app(args.anchor_store, config_from_args(args))
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
