"""Async client for Tencent WeKnora v0.9.1 (API-key and anonymous embed modes).

Every path and field below was checked against WeKnora ``cf7befb`` (VERSION 0.9.1); the
``file:line`` references are relative to that tree. Two clients share one chat surface:

* :class:`WeKnoraClient` authenticates with ``X-API-Key`` (``internal/middleware/auth.go``).
  It carries the admin/ingest calls used by :mod:`legalbot.ingest` and
  :mod:`legalbot.bootstrap` as well as chat.
* :class:`EmbedClient` uses the public embed channel (``internal/router/routes_agent.go:233-273``)
  and keeps the long-lived ``em_`` publish token server-side, exchanging it for short-lived
  ``ems_`` session tokens where the server can issue them.

Both implement :class:`ChatUpstream`, which is all the BFF needs. Errors surface as
:class:`UpstreamError` whose message never contains upstream response bodies.
"""

from __future__ import annotations

import asyncio
import ipaddress
import json
import logging
import re
import time
from collections.abc import AsyncGenerator, AsyncIterator, Callable, Iterable, Mapping
from contextlib import aclosing
from dataclasses import asdict, dataclass
from typing import Any, Final, Protocol, Self, TypeGuard, runtime_checkable
from urllib.parse import quote

import httpx

__all__ = [
    "API_PREFIX",
    "MAX_SSE_LINE_BYTES",
    "UPSTREAM_MAX_CONNECTIONS",
    "ChatUpstream",
    "DuplicateKnowledgeError",
    "EmbedClient",
    "SSEEvent",
    "SSEParser",
    "UpstreamConv",
    "UpstreamError",
    "UpstreamTimeout",
    "WeKnoraClient",
    "iter_stream_responses",
]

log = logging.getLogger(__name__)

API_PREFIX: Final = "/api/v1"
#: Largest SSE line / event we buffer. Reference frames reach hundreds of KiB; the Go SDK
#: raises its scanner limit to 4 MiB (client/agent.go:139). We allow twice that.
MAX_SSE_LINE_BYTES: Final = 8 * 1024 * 1024
#: Connection pool size of one client. The BFF keeps its concurrent turns below it.
UPSTREAM_MAX_CONNECTIONS: Final = 100
#: ``StreamResponse.response_type`` values that end a turn (types/chat.go:238-328).
_TERMINAL_TYPES: Final = frozenset({"complete"})
_BOM: Final = b"\xef\xbb\xbf"
_EOL: Final = re.compile(rb"[\r\n]")
#: Ids are interpolated into URL paths; chunk ids come from model output, so they are
#: untrusted. WeKnora ids are UUIDs or short slugs; nothing legitimate needs ``/`` or ``%``.
_ID_RE: Final = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_ERROR_CODE_RE: Final = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
_DEFAULT_TIMEOUT: Final = httpx.Timeout(30.0, connect=5.0, pool=5.0)
#: Heartbeats arrive every 10 s (handler/session/stream.go:189), so 60 s of silence is dead.
_DEFAULT_STREAM_READ_TIMEOUT: Final = 60.0
_BATCH_DELETE_MAX: Final = 200  # handler/knowledge.go BatchDeleteKnowledge maxBatch
#: ``/exchange`` answer of a server without Redis (handler/embed_channel.go:363-366).
_NO_SESSION_TOKENS: Final = "session tokens unavailable"
#: How long the publish token stands in for session tokens before ``/exchange`` is retried.
_PUBLISH_TOKEN_RETRY_S: Final = 300.0


# --------------------------------------------------------------------------- errors


class UpstreamError(Exception):
    """A WeKnora call failed.

    ``status`` is the HTTP status (``None`` for transport failures), ``code`` a short
    machine code (WeKnora's ``code`` field when it is a plain identifier, otherwise ours),
    ``retry_after`` the parsed ``Retry-After`` seconds on 429. The message is generic on
    purpose: upstream bodies can contain internal detail and must never reach users.
    """

    def __init__(
        self,
        message: str,
        *,
        status: int | None = None,
        code: str | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.retry_after = retry_after


class UpstreamTimeout(UpstreamError):
    """WeKnora did not answer (or went silent mid-stream) within the timeout."""


class DuplicateKnowledgeError(UpstreamError):
    """409 ``duplicate_file``: identical bytes already exist in the KB.

    ``existing`` is the existing Knowledge object WeKnora returns in ``data``
    (handler/knowledge.go:227-240, service/knowledge_create.go:122-134).
    """

    def __init__(self, existing: dict[str, Any]) -> None:
        super().__init__("knowledge already exists", status=409, code="duplicate_file")
        self.existing = existing


# --------------------------------------------------------------------------- SSE


@dataclass(frozen=True, slots=True)
class SSEEvent:
    """One dispatched SSE event (``event:`` name and joined ``data:`` lines)."""

    event: str
    data: str


class SSEParser:
    """Incremental Server-Sent Events decoder (WHATWG rules, as WeKnora's client/sse.go).

    Accepts LF, CRLF and bare CR line endings, including a CRLF split across reads,
    strips one leading BOM, ignores comment lines (WeKnora pads pauses with a 32 KiB
    ``:`` comment, handler/session/resource_urls.go:25), joins multi-line ``data:`` with
    ``\\n`` and enforces ``max_line_bytes`` per line and per event.
    """

    def __init__(self, max_line_bytes: int = MAX_SSE_LINE_BYTES) -> None:
        self._max = max_line_bytes
        self._buf = bytearray()
        self._skip_lf = False
        self._first_line = True
        self._event = ""
        self._data: list[str] = []
        self._data_size = 0

    def feed(self, chunk: bytes) -> list[SSEEvent]:
        """Consume ``chunk`` and return every event it completes."""
        if self._skip_lf and chunk:  # the previous read ended in CR
            self._skip_lf = False
            if chunk[:1] == b"\n":
                chunk = chunk[1:]
        self._buf += chunk
        events: list[SSEEvent] = []
        start = 0
        while (match := _EOL.search(self._buf, start)) is not None:
            eol = match.start()
            line = bytes(self._buf[start:eol])
            start = eol + 1
            if self._buf[eol] == 0x0D:  # CR: swallow a following LF, now or in the next read
                if start < len(self._buf):
                    if self._buf[start] == 0x0A:
                        start += 1
                else:
                    self._skip_lf = True
            if (event := self._process_line(line)) is not None:
                events.append(event)
        del self._buf[:start]
        if len(self._buf) > self._max:
            raise UpstreamError("upstream event too large", code="sse_line_too_large")
        return events

    def close(self) -> None:
        """Signal EOF; undispatched data means the stream was cut mid-event."""
        if self._buf:
            self._process_line(bytes(self._buf))
            self._buf.clear()
        if self._data:
            raise UpstreamError("upstream stream ended mid-event", code="incomplete_stream")

    def _process_line(self, raw: bytes) -> SSEEvent | None:
        if self._first_line:
            self._first_line = False
            raw = raw.removeprefix(_BOM)
        if len(raw) > self._max:
            raise UpstreamError("upstream event too large", code="sse_line_too_large")
        if not raw:
            return self._dispatch()
        if raw[:1] == b":":
            return None
        try:
            line = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise UpstreamError("upstream sent invalid UTF-8", code="bad_encoding") from exc
        field, sep, value = line.partition(":")
        if sep and value.startswith(" "):
            value = value[1:]
        if field == "data":
            self._data_size += len(raw)
            if self._data_size > self._max:
                raise UpstreamError("upstream event too large", code="sse_line_too_large")
            self._data.append(value)
        elif field == "event":
            self._event = value
        return None  # id/retry/unknown fields carry nothing we use

    def _dispatch(self) -> SSEEvent | None:
        event = SSEEvent(self._event or "message", "\n".join(self._data)) if self._data else None
        self._event, self._data, self._data_size = "", [], 0
        return event


async def iter_stream_responses(
    chunks: AsyncIterator[bytes], *, max_line_bytes: int = MAX_SSE_LINE_BYTES
) -> AsyncIterator[dict[str, Any]]:
    """Yield WeKnora ``StreamResponse`` objects (types/chat.go:343-360) from raw SSE bytes.

    Heartbeats (``{"response_type":"heartbeat"}``, handler/session/stream.go:199) are
    dropped. Iteration ends after the terminal frame: ``complete``, or ``error`` with
    ``done: true`` (which is yielded so the caller can report it). A stream that ends
    before either raises :class:`UpstreamError` (code ``incomplete_stream``).
    """
    parser = SSEParser(max_line_bytes)
    async for chunk in chunks:
        for event in parser.feed(chunk):
            frame = _decode_frame(event.data)
            kind = frame.get("response_type")
            if kind == "heartbeat":
                continue
            yield frame
            if kind in _TERMINAL_TYPES or (kind == "error" and frame.get("done") is True):
                return
    parser.close()
    raise UpstreamError("upstream stream ended before completion", code="incomplete_stream")


def _decode_frame(data: str) -> dict[str, Any]:
    try:
        frame = json.loads(data)
    except json.JSONDecodeError as exc:
        raise UpstreamError("upstream sent a malformed event", code="bad_event") from exc
    if not isinstance(frame, dict):
        raise UpstreamError("upstream sent a malformed event", code="bad_event")
    return frame


# --------------------------------------------------------------------------- shared types


@dataclass(frozen=True, slots=True)
class UpstreamConv:
    """Upstream conversation handle: WeKnora session id plus the embed HMAC ``sig``."""

    session_id: str
    sig: str | None = None

    def to_dict(self) -> dict[str, str | None]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> UpstreamConv:
        session_id, sig = raw.get("session_id"), raw.get("sig")
        if not isinstance(session_id, str) or not _ID_RE.fullmatch(session_id):
            raise ValueError("invalid session_id")
        if sig is not None and not isinstance(sig, str):
            raise ValueError("invalid sig")
        return cls(session_id, sig)


@runtime_checkable
class ChatUpstream(Protocol):
    """The chat surface the BFF uses, identical for API-key and embed mode."""

    async def new_conversation(self, client_ip: str | None = None) -> UpstreamConv: ...

    def stream(
        self, conv: UpstreamConv, query: str, client_ip: str | None = None
    ) -> AsyncIterator[dict[str, Any]]: ...

    async def get_chunk(
        self, conv: UpstreamConv, chunk_id: str, client_ip: str | None = None
    ) -> dict[str, Any] | None: ...

    async def load_messages(
        self, conv: UpstreamConv, client_ip: str | None = None, limit: int = 5
    ) -> list[dict[str, Any]]: ...


# --------------------------------------------------------------------------- HTTP base


def _api_root(base_url: str) -> str:
    """Accept ``http://host:8080`` or ``http://host:8080/api/v1``; return the server root."""
    root = base_url.strip().rstrip("/")
    if not root.startswith(("http://", "https://")):
        raise ValueError("WeKnora base_url must be an http(s) URL")
    return root.removesuffix(API_PREFIX)


def _seg(value: str) -> str:
    """Validate an id before it becomes a URL path segment."""
    if not isinstance(value, str) or not _ID_RE.fullmatch(value):
        raise ValueError("invalid WeKnora id")
    return quote(value, safe="")


def _valid_id(value: object) -> TypeGuard[str]:
    return isinstance(value, str) and _ID_RE.fullmatch(value) is not None


def _object(data: object) -> dict[str, Any]:
    """Require a JSON object as ``data``."""
    if not isinstance(data, dict):
        raise UpstreamError("WeKnora returned an unexpected response", code="bad_envelope")
    return data


def _object_or_none(data: object) -> dict[str, Any] | None:
    return None if data is None else _object(data)


def _objects(data: object) -> list[dict[str, Any]]:
    """Require a JSON array (``null`` reads as empty) and keep its object items."""
    if data is None:
        return []
    if not isinstance(data, list):
        raise UpstreamError("WeKnora returned an unexpected response", code="bad_envelope")
    return [item for item in data if isinstance(item, dict)]


def _client_ip_header(client_ip: str | None) -> dict[str, str]:
    """``X-Forwarded-For`` for WeKnora's per-IP embed rate limit; only real IPs pass."""
    if not client_ip:
        return {}
    try:
        return {"X-Forwarded-For": str(ipaddress.ip_address(client_ip.strip()))}
    except ValueError:
        return {}


def _retry_after(response: httpx.Response) -> int | None:
    raw = response.headers.get("Retry-After", "")
    return int(raw) if raw.isdigit() else None


def _error_code(body: object) -> str | None:
    code = body.get("code") if isinstance(body, dict) else None
    return code if isinstance(code, str) and _ERROR_CODE_RE.fullmatch(code) else None


def _safe_json(response: httpx.Response) -> object:
    try:
        return response.json()
    except ValueError:
        return None


def _error_text(response: httpx.Response) -> str | None:
    """The ``error`` string of a gin ``{"error": …}`` body (embed routes use this shape)."""
    body = _safe_json(response)
    error = body.get("error") if isinstance(body, dict) else None
    return error if isinstance(error, str) else None


def _http_error(response: httpx.Response, body: object = None) -> UpstreamError:
    return UpstreamError(
        f"WeKnora returned HTTP {response.status_code}",
        status=response.status_code,
        code=_error_code(body),
        retry_after=_retry_after(response),
    )


class _HTTPBase:
    """Shared httpx plumbing: envelope unwrapping, typed errors, SSE streaming."""

    def __init__(
        self,
        base_url: str,
        *,
        timeout: httpx.Timeout | float,
        stream_read_timeout: float,
        transport: httpx.AsyncBaseTransport | None,
    ) -> None:
        self._root = _api_root(base_url)
        self._timeout = timeout if isinstance(timeout, httpx.Timeout) else httpx.Timeout(timeout)
        self._stream_timeout = httpx.Timeout(
            connect=self._timeout.connect,
            read=stream_read_timeout,
            write=self._timeout.write,
            pool=self._timeout.pool,
        )
        self._http = httpx.AsyncClient(
            base_url=self._root,
            timeout=self._timeout,
            transport=transport,
            follow_redirects=False,  # never replay credentials to a redirect target
            limits=httpx.Limits(max_connections=UPSTREAM_MAX_CONNECTIONS, max_keepalive_connections=20),
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self.aclose()

    async def _send(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            return await self._http.request(method, path, **kwargs)
        except httpx.TimeoutException as exc:
            raise UpstreamTimeout("WeKnora request timed out", code="timeout") from exc
        except httpx.HTTPError as exc:
            raise UpstreamError("WeKnora unreachable", code="transport") from exc

    @staticmethod
    def _unwrap(response: httpx.Response) -> Any:
        """Return ``data`` from a ``{"success": true, "data": ...}`` envelope."""
        body = _safe_json(response)
        if response.status_code >= 400:
            raise _http_error(response, body)
        if not isinstance(body, dict) or body.get("success") is not True:
            raise UpstreamError(
                "WeKnora returned an unexpected response",
                status=response.status_code,
                code=_error_code(body) or "bad_envelope",
            )
        return body.get("data")

    async def _json(self, method: str, path: str, **kwargs: Any) -> Any:
        return self._unwrap(await self._send(method, path, **kwargs))

    async def _json_or_none(self, method: str, path: str, **kwargs: Any) -> Any:
        """Like :meth:`_json` but maps 403/404 to ``None`` (missing or out of scope)."""
        response = await self._send(method, path, **kwargs)
        if response.status_code in (403, 404):
            return None
        return self._unwrap(response)

    async def _sse(
        self, path: str, payload: Mapping[str, Any], headers: Mapping[str, str]
    ) -> AsyncGenerator[dict[str, Any], None]:
        """POST ``payload`` and yield parsed stream frames (see :func:`iter_stream_responses`)."""
        request_headers = {"Accept": "text/event-stream", **headers}
        try:
            async with self._http.stream(
                "POST",
                path,
                json=dict(payload),
                headers=request_headers,
                timeout=self._stream_timeout,
            ) as response:
                if response.status_code != 200:
                    await response.aread()
                    raise _http_error(response, _safe_json(response))
                content_type = response.headers.get("content-type", "")
                if not content_type.startswith("text/event-stream"):
                    raise UpstreamError(
                        "WeKnora did not return an event stream",
                        status=response.status_code,
                        code="bad_content_type",
                    )
                async for frame in iter_stream_responses(response.aiter_bytes()):
                    yield frame
        except httpx.TimeoutException as exc:
            raise UpstreamTimeout("WeKnora stream timed out", code="timeout") from exc
        except httpx.HTTPError as exc:
            raise UpstreamError("WeKnora stream failed", code="transport") from exc


# --------------------------------------------------------------------------- API-key client


class WeKnoraClient(_HTTPBase):
    """``X-API-Key`` client: chat plus the admin/ingest calls.

    For chat (:class:`ChatUpstream`) pass ``agent_id`` and ``knowledge_base_ids``; they are
    hard-coded into every request body and nothing but the query comes from the caller.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str | None = None,
        timeout: httpx.Timeout | float = _DEFAULT_TIMEOUT,
        *,
        agent_id: str | None = None,
        knowledge_base_ids: Iterable[str] = (),
        stream_read_timeout: float = _DEFAULT_STREAM_READ_TIMEOUT,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(
            base_url, timeout=timeout, stream_read_timeout=stream_read_timeout, transport=transport
        )
        if api_key:
            self._http.headers["X-API-Key"] = api_key
        self._agent_id = agent_id
        self._kb_ids = list(knowledge_base_ids)

    # -- health ---------------------------------------------------------------

    async def health(self) -> bool:
        """``GET /health`` (router.go:152) — unauthenticated liveness."""
        try:
            response = await self._send("GET", "/health")
        except UpstreamError:
            return False
        return bool(response.status_code == 200)

    # -- chat -----------------------------------------------------------------

    async def create_session(self, title: str = "") -> str:
        """``POST /sessions`` → 201 ``data.id`` (handler/session/handler.go:251)."""
        data = await self._json("POST", f"{API_PREFIX}/sessions", json={"title": title})
        session_id = data.get("id") if isinstance(data, dict) else None
        if not _valid_id(session_id):
            raise UpstreamError("WeKnora returned no session id", code="bad_envelope")
        return session_id

    def agent_chat(self, session_id: str, payload: Mapping[str, Any]) -> AsyncIterator[dict[str, Any]]:
        """``POST /agent-chat/:session_id`` SSE (routes_chat.go:161)."""
        return self._sse(f"{API_PREFIX}/agent-chat/{_seg(session_id)}", payload, {})

    async def chunk_by_id(self, chunk_id: str) -> dict[str, Any] | None:
        """``GET /chunks/by-id/:id`` (routes_knowledge.go:37); ``None`` if absent or invalid."""
        if not _valid_id(chunk_id):
            return None
        data = await self._json_or_none("GET", f"{API_PREFIX}/chunks/by-id/{_seg(chunk_id)}")
        return data if isinstance(data, dict) else None

    async def session_messages(self, session_id: str, limit: int = 5) -> list[dict[str, Any]]:
        """``GET /messages/:session_id/load?limit=`` (routes_chat.go:32, handler/message.go:189)."""
        data = await self._json(
            "GET", f"{API_PREFIX}/messages/{_seg(session_id)}/load", params={"limit": limit}
        )
        return _objects(data)

    def build_chat_payload(self, query: str) -> dict[str, Any]:
        """The only body we ever send (CreateKnowledgeQARequest, handler/session/types.go:49-101).

        ``reasoning_effort`` is deliberately absent so the agent's fixed setting applies;
        ``disable_title`` avoids an extra LLM call per session.
        """
        if not self._agent_id or not self._kb_ids:
            raise RuntimeError("WeKnoraClient needs agent_id and knowledge_base_ids for chat")
        return {
            "query": query,
            "agent_id": self._agent_id,
            "agent_enabled": True,
            "knowledge_base_ids": list(self._kb_ids),
            "web_search_enabled": False,
            "disable_title": True,
            "channel": "api",
        }

    # ChatUpstream ------------------------------------------------------------

    async def new_conversation(self, client_ip: str | None = None) -> UpstreamConv:
        return UpstreamConv(await self.create_session("legalbot"))

    def stream(
        self, conv: UpstreamConv, query: str, client_ip: str | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        return self.agent_chat(conv.session_id, self.build_chat_payload(query))

    async def get_chunk(
        self, conv: UpstreamConv, chunk_id: str, client_ip: str | None = None
    ) -> dict[str, Any] | None:
        return await self.chunk_by_id(chunk_id)

    async def load_messages(
        self, conv: UpstreamConv, client_ip: str | None = None, limit: int = 5
    ) -> list[dict[str, Any]]:
        return await self.session_messages(conv.session_id, limit)

    # -- models (routes_infra.go:21-47) -----------------------------------------

    async def list_models(self) -> list[dict[str, Any]]:
        return _objects(await self._json("GET", f"{API_PREFIX}/models"))

    async def create_model(self, body: Mapping[str, Any]) -> dict[str, Any]:
        """``POST /models`` with ``CreateModelRequest`` (handler/model.go:51-58) → 201."""
        return _object(await self._json("POST", f"{API_PREFIX}/models", json=dict(body)))

    async def update_model(self, model_id: str, body: Mapping[str, Any]) -> None:
        """``PUT /models/:id``; it ignores credentials (handler/model.go UpdateModel)."""
        await self._json("PUT", f"{API_PREFIX}/models/{_seg(model_id)}", json=dict(body))

    async def set_model_api_key(self, model_id: str, api_key: str) -> None:
        """``PUT /models/:id/credentials`` (handler/model_credentials.go)."""
        await self._json(
            "PUT", f"{API_PREFIX}/models/{_seg(model_id)}/credentials", json={"api_key": api_key}
        )

    # -- knowledge bases (routes_knowledge.go:216+) --------------------------------

    async def list_kbs(self) -> list[dict[str, Any]]:
        return _objects(await self._json("GET", f"{API_PREFIX}/knowledge-bases"))

    async def create_kb(self, body: Mapping[str, Any]) -> dict[str, Any]:
        """``POST /knowledge-bases`` with a ``types.KnowledgeBase`` body → 201."""
        return _object(await self._json("POST", f"{API_PREFIX}/knowledge-bases", json=dict(body)))

    async def get_kb(self, kb_id: str) -> dict[str, Any] | None:
        return _object_or_none(await self._json_or_none("GET", f"{API_PREFIX}/knowledge-bases/{_seg(kb_id)}"))

    # -- knowledge (routes_knowledge.go:67-163) -------------------------------------

    async def upload_markdown(
        self,
        kb_id: str,
        upload_name: str,
        text: str,
        metadata: Mapping[str, str],
        process_config: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Multipart ``POST /knowledge-bases/:id/knowledge/file`` (handler/knowledge.go:358-509).

        ``fileName`` keeps the folder path (types.SplitKnowledgeRelativePath); ``metadata``
        must be a string→string map (parsed into ``map[string]string`` at :424).
        ``process_config`` holds per-document parse settings (types.KnowledgeProcessOverrides,
        types/knowledge_process.go). Raises :class:`DuplicateKnowledgeError` on 409
        ``duplicate_file``.
        """
        if not upload_name.endswith((".md", ".markdown")):
            raise ValueError("upload_name must be a Markdown file name")
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in metadata.items()):
            raise ValueError("metadata must map str to str")
        fields = {
            "fileName": upload_name,
            "metadata": json.dumps(dict(metadata), ensure_ascii=False, separators=(",", ":")),
            "channel": "api",
        }
        if process_config is not None:
            fields["process_config"] = json.dumps(dict(process_config))
        response = await self._send(
            "POST",
            f"{API_PREFIX}/knowledge-bases/{_seg(kb_id)}/knowledge/file",
            files={"file": (upload_name.rsplit("/", 1)[-1], text.encode("utf-8"), "text/markdown")},
            data=fields,
        )
        if response.status_code == 409:
            body = _safe_json(response)
            existing = body.get("data") if isinstance(body, dict) else None
            if _error_code(body) == "duplicate_file" and isinstance(existing, dict):
                raise DuplicateKnowledgeError(existing)
        return _object(self._unwrap(response))

    async def get_knowledge(self, knowledge_id: str) -> dict[str, Any] | None:
        """``GET /knowledge/:id`` (handler/knowledge.go:692); ``None`` when gone."""
        return _object_or_none(
            await self._json_or_none("GET", f"{API_PREFIX}/knowledge/{_seg(knowledge_id)}")
        )

    async def update_knowledge(
        self,
        knowledge_id: str,
        *,
        title: str | None = None,
        description: str | None = None,
        custom_metadata: Mapping[str, str | int | float | bool | None] | None = None,
    ) -> dict[str, Any]:
        """``PUT /knowledge/:id`` (UpdateKnowledgeRequest, handler/knowledge.go:2401-2408).

        ``custom_metadata`` replaces the whole object: ≤20 keys, key ≤64 chars, scalar
        values ≤1000 chars (service/knowledge.go:881-897). It is shown to the model.
        """
        body: dict[str, Any] = {}
        if title is not None:
            body["title"] = title
        if description is not None:
            body["description"] = description
        if custom_metadata is not None:
            body["custom_metadata"] = dict(custom_metadata)
        return _object(await self._json("PUT", f"{API_PREFIX}/knowledge/{_seg(knowledge_id)}", json=body))

    async def delete_knowledge(self, knowledge_id: str) -> bool:
        """Async ``DELETE /knowledge/:id`` (handler/knowledge.go:1861); ``False`` if already gone."""
        data = await self._json_or_none("DELETE", f"{API_PREFIX}/knowledge/{_seg(knowledge_id)}")
        return data is not None

    async def batch_delete_knowledge(self, kb_id: str, ids: Iterable[str]) -> None:
        """``POST /knowledge/batch-delete {kb_id, ids}`` in batches of ≤200.

        WeKnora rejects the whole batch if any id is missing (handler/knowledge.go:1995),
        so callers should pass ids they know exist.
        """
        pending = list(ids)
        if not all(_valid_id(i) for i in pending):
            raise ValueError("invalid WeKnora id")
        for start in range(0, len(pending), _BATCH_DELETE_MAX):
            await self._json(
                "POST",
                f"{API_PREFIX}/knowledge/batch-delete",
                json={"kb_id": kb_id, "ids": pending[start : start + _BATCH_DELETE_MAX]},
            )

    async def list_chunks(
        self, knowledge_id: str, page: int = 1, page_size: int = 100
    ) -> list[dict[str, Any]]:
        """``GET /chunks/:knowledge_id?page=&page_size=`` (handler/chunk.go:106; size ≤100).

        Defaults to ``chunk_type=text`` — the child chunks when parent-child is on.
        """
        data = await self._json(
            "GET",
            f"{API_PREFIX}/chunks/{_seg(knowledge_id)}",
            params={"page": page, "page_size": page_size},
        )
        return _objects(data)

    # -- agents (routes_agent.go:23-46) ---------------------------------------------

    async def list_agents(self) -> list[dict[str, Any]]:
        return _objects(await self._json("GET", f"{API_PREFIX}/agents"))

    async def create_agent(self, body: Mapping[str, Any]) -> dict[str, Any]:
        """``POST /agents`` ``{name, description, avatar, config}`` (handler/custom_agent.go:82)."""
        return _object(await self._json("POST", f"{API_PREFIX}/agents", json=dict(body)))

    async def update_agent(self, agent_id: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """``PUT /agents/:id`` — replaces the whole config (handler/custom_agent.go:214-223)."""
        return _object(await self._json("PUT", f"{API_PREFIX}/agents/{_seg(agent_id)}", json=dict(body)))

    # -- embed channel management (routes_agent.go:282-300) ---------------------------

    async def list_embed_channels(self, agent_id: str) -> list[dict[str, Any]]:
        return _objects(await self._json("GET", f"{API_PREFIX}/agents/{_seg(agent_id)}/embed-channels"))

    async def create_embed_channel(self, agent_id: str, body: Mapping[str, Any]) -> dict[str, Any]:
        """→ 201 with ``publish_token`` in ``data`` (handler/embed_channel.go:119-170, :1051)."""
        return _object(
            await self._json("POST", f"{API_PREFIX}/agents/{_seg(agent_id)}/embed-channels", json=dict(body))
        )

    async def update_embed_channel(self, channel_id: str, body: Mapping[str, Any]) -> dict[str, Any]:
        return _object(
            await self._json("PUT", f"{API_PREFIX}/embed-channels/{_seg(channel_id)}", json=dict(body))
        )

    async def rotate_embed_token(self, channel_id: str) -> dict[str, Any]:
        """Issues a new ``em_`` token and invalidates every session signature."""
        return _object(
            await self._json("POST", f"{API_PREFIX}/embed-channels/{_seg(channel_id)}/rotate-token")
        )


# --------------------------------------------------------------------------- embed client


class EmbedClient(_HTTPBase):
    """Server-side client for the anonymous embed channel (``/api/v1/embed/:channel_id``).

    The ``em_`` publish token is normally only sent to ``/exchange``
    (handler/embed_channel.go:342-387); everything else uses the ``ems_`` session token
    (30 min TTL, service/embed_session.go:22-24), refreshed before it expires and once
    more on a 401. Session tokens live in Redis, so a server without it (WeKnora Lite)
    answers ``/exchange`` with 503 "session tokens unavailable"
    (service/embed_session.go:46-47). Every embed route also accepts the publish token
    itself (``LookupForEmbed``, middleware/embed_auth.go:99-110), so the client then sends
    that instead and retries ``/exchange`` every few minutes. ``Origin`` must be in the channel's ``allowed_origins``
    (middleware/embed_auth.go:122-128). ``X-Forwarded-For`` carries the visitor IP for the
    per-IP rate limit; WeKnora only honours it from ``WEKNORA_TRUSTED_PROXIES``.
    The agent and KB are forced by the channel (``patchEmbedChatPayload``,
    handler/embed_channel.go:944-1004).
    """

    def __init__(
        self,
        base_url: str,
        channel_id: str,
        publish_token: str,
        origin: str,
        timeout: httpx.Timeout | float = _DEFAULT_TIMEOUT,
        *,
        stream_read_timeout: float = _DEFAULT_STREAM_READ_TIMEOUT,
        transport: httpx.AsyncBaseTransport | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not publish_token.startswith("em_") or publish_token.startswith("ems_"):
            raise ValueError("publish_token must be an em_ token")
        if not origin.startswith(("http://", "https://")):
            raise ValueError("origin must be an http(s) origin")
        super().__init__(
            base_url, timeout=timeout, stream_read_timeout=stream_read_timeout, transport=transport
        )
        self._base = f"{API_PREFIX}/embed/{_seg(channel_id)}"
        self._publish_token = publish_token
        self._http.headers["Origin"] = origin.rstrip("/")
        self._clock = clock
        self._session_token: str | None = None
        self._refresh_at = 0.0
        self._lock = asyncio.Lock()

    async def exchange(self) -> str:
        """``POST /exchange`` → ``{session_token: "ems_…", expires_in}``; caches the token.

        Returns (and caches for a while) the publish token itself when the server cannot
        issue session tokens.
        """
        response = await self._send(
            "POST",
            f"{self._base}/exchange",
            headers={"Authorization": f"Embed {self._publish_token}"},
        )
        if response.status_code == 503 and _error_text(response) == _NO_SESSION_TOKENS:
            log.warning(
                "WeKnora issues no embed session tokens (no Redis); using the publish token",
                extra={"event": "embed_session_tokens_unavailable"},
            )
            self._session_token = self._publish_token
            self._refresh_at = self._clock() + _PUBLISH_TOKEN_RETRY_S
            return self._publish_token
        data = self._unwrap(response)
        token = data.get("session_token") if isinstance(data, dict) else None
        ttl = data.get("expires_in") if isinstance(data, dict) else None
        if not isinstance(token, str) or not token.startswith("ems_"):
            raise UpstreamError("embed exchange returned no session token", code="bad_envelope")
        ttl_s = float(ttl) if isinstance(ttl, int | float) and ttl > 0 else 1800.0
        margin = min(max(30.0, ttl_s * 0.2), ttl_s / 2)
        self._session_token = token
        self._refresh_at = self._clock() + ttl_s - margin
        return token

    async def _token(self, rejected: str | None = None) -> str:
        """The current token, exchanging when missing, due, or equal to ``rejected``.

        ``rejected`` is the token a request just got a 401 for. It is only replaced while
        it is still current, so a burst of concurrent 401s shares one ``/exchange``.
        """
        async with self._lock:
            if (
                self._session_token is None
                or self._session_token == rejected
                or self._clock() >= self._refresh_at
            ):
                return await self.exchange()
            return self._session_token

    @staticmethod
    def _headers(token: str, client_ip: str | None, sig: str | None = None) -> dict[str, str]:
        headers = {"Authorization": f"Embed {token}"}
        headers.update(_client_ip_header(client_ip))
        if sig is not None:
            headers["X-Embed-Session"] = sig
        return headers

    async def _authed(
        self, method: str, path: str, client_ip: str | None, sig: str | None = None, **kwargs: Any
    ) -> httpx.Response:
        """Send with the session token; on 401 re-exchange once and retry."""
        token = await self._token()
        response = await self._send(method, path, headers=self._headers(token, client_ip, sig), **kwargs)
        if response.status_code == 401:
            headers = self._headers(await self._token(rejected=token), client_ip, sig)
            response = await self._send(method, path, headers=headers, **kwargs)
        return response

    async def create_session(self, client_ip: str | None = None) -> tuple[str, str]:
        """``POST /sessions`` → 201 ``{id, sig}`` (handler/embed_channel.go:524-583)."""
        data = self._unwrap(await self._authed("POST", f"{self._base}/sessions", client_ip))
        session_id = data.get("id") if isinstance(data, dict) else None
        sig = data.get("sig") if isinstance(data, dict) else None
        if not _valid_id(session_id) or not isinstance(sig, str) or not sig:
            raise UpstreamError("embed session response incomplete", code="bad_envelope")
        return session_id, sig

    async def agent_chat(
        self,
        session_id: str,
        sig: str,
        payload: Mapping[str, Any],
        client_ip: str | None = None,
    ) -> AsyncGenerator[dict[str, Any], None]:
        """``POST /agent-chat/:session_id`` SSE; re-exchanges once if the token was rejected."""
        path = f"{self._base}/agent-chat/{_seg(session_id)}"
        token = await self._token()
        try:
            # aclosing: closing this generator closes the upstream stream at once, not
            # on a later loop tick through the async-generator finalizer.
            async with aclosing(self._sse(path, payload, self._headers(token, client_ip, sig))) as frames:
                async for frame in frames:
                    yield frame
            return
        except UpstreamError as exc:
            if exc.status != 401:
                raise
        headers = self._headers(await self._token(rejected=token), client_ip, sig)
        async with aclosing(self._sse(path, payload, headers)) as frames:
            async for frame in frames:
                yield frame

    async def fetch_chunk(self, chunk_id: str, client_ip: str | None = None) -> dict[str, Any] | None:
        """``GET /chunks/:chunk_id`` (handler/embed_channel.go:403); scoped to the agent's KBs."""
        if not _valid_id(chunk_id):
            return None
        response = await self._authed("GET", f"{self._base}/chunks/{_seg(chunk_id)}", client_ip)
        if response.status_code in (403, 404):
            return None
        data = self._unwrap(response)
        return data if isinstance(data, dict) else None

    async def session_messages(
        self, session_id: str, sig: str, limit: int = 5, client_ip: str | None = None
    ) -> list[dict[str, Any]]:
        """``GET /messages/:session_id/load?limit=`` (handler/embed_channel.go:592)."""
        response = await self._authed(
            "GET",
            f"{self._base}/messages/{_seg(session_id)}/load",
            client_ip,
            sig,
            params={"limit": limit},
        )
        return _objects(self._unwrap(response))

    @staticmethod
    def build_chat_payload(query: str) -> dict[str, Any]:
        """Embed body: the channel forces agent/KB; we additionally pin web search off."""
        return {"query": query, "web_search_enabled": False, "disable_title": True}

    # ChatUpstream ------------------------------------------------------------

    async def new_conversation(self, client_ip: str | None = None) -> UpstreamConv:
        session_id, sig = await self.create_session(client_ip)
        return UpstreamConv(session_id, sig)

    def stream(
        self, conv: UpstreamConv, query: str, client_ip: str | None = None
    ) -> AsyncIterator[dict[str, Any]]:
        if not conv.sig:
            raise ValueError("embed conversations need a session signature")
        return self.agent_chat(conv.session_id, conv.sig, self.build_chat_payload(query), client_ip)

    async def get_chunk(
        self, conv: UpstreamConv, chunk_id: str, client_ip: str | None = None
    ) -> dict[str, Any] | None:
        return await self.fetch_chunk(chunk_id, client_ip)

    async def load_messages(
        self, conv: UpstreamConv, client_ip: str | None = None, limit: int = 5
    ) -> list[dict[str, Any]]:
        if not conv.sig:
            raise ValueError("embed conversations need a session signature")
        return await self.session_messages(conv.session_id, conv.sig, limit, client_ip)
