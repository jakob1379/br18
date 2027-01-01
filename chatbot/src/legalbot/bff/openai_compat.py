"""OpenAI-compatible façade for server-side chat UIs (LibreChat and similar).

``POST /v1/chat/completions`` (stream and non-stream) and ``GET /v1/models``, both
requiring ``Authorization: Bearer <one of BFF_SERVER_KEYS>``. Only the last user message
is used; conversation continuity comes from the ``X-Conversation`` header or the
``user`` field, scoped to the calling key. Citations are appended as a markdown
"Kilder" list. Client-supplied model, temperature, tools, etc. are ignored.

Each key is limited as a whole (``SERVER_KEY_RATE_PER_MIN``/``_PER_DAY`` and
``SERVER_KEY_MAX_STREAMS``) and each of its scopes like one public client, so new scopes
never mint fresh budgets. Answer text goes through :class:`CommonMarkSafe`: chat UIs
render markdown, and the only links (and no images or HTML) they get point under
``DOCS_SITE_URL``.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from collections.abc import AsyncGenerator
from contextlib import aclosing
from typing import Any, ClassVar, Final

from fastapi import APIRouter, Request
from starlette.responses import JSONResponse, Response

from legalbot.bff.limits import Limited
from legalbot.bff.markdown import SafeMarkdown
from legalbot.bff.responses import SSEResponse, read_json_object
from legalbot.bff.runtime import Runtime
from legalbot.bff.security import ConversationRef, InvalidMessage, match_server_key, sanitize_message
from legalbot.sse import OPENAI_DONE, Event, encode_openai_chunk

__all__ = ["MODEL_ID", "CommonMarkSafe", "router", "sources_markdown"]

MODEL_ID: Final = "legalbot"
#: A conversation scope: printable ASCII without spaces (ids, emails, UUIDs), so it is
#: always encodable and never carries control or lone-surrogate characters.
_SCOPE: Final = re.compile(r"[\x21-\x7e]{1,256}")
_MD_SPECIAL: Final = str.maketrans({c: "\\" + c for c in "\\`*_[]<>|"})

router = APIRouter()


def _error(
    status: int, message: str, kind: str, code: str | None = None, retry_after: int | None = None
) -> JSONResponse:
    headers = {"retry-after": str(retry_after)} if retry_after is not None else None
    payload = {"error": {"message": message, "type": kind, "param": None, "code": code}}
    return JSONResponse(payload, status_code=status, headers=headers)


def _unauthorized() -> JSONResponse:
    response = _error(401, "Ugyldig API-nøgle.", "invalid_request_error", "invalid_api_key")
    response.headers["www-authenticate"] = "Bearer"
    return response


def _authorized(request: Request) -> int | None:
    runtime: Runtime = request.app.state.runtime
    return match_server_key(request.headers.get("authorization"), runtime.settings.server_keys)


def _last_user_text(messages: object) -> str | None:
    """Text of the last ``user`` message (string content or ``text`` parts)."""
    if not isinstance(messages, list):
        return None
    for message in reversed(messages):
        if not isinstance(message, dict) or message.get("role") != "user":
            continue
        content = message.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = [p.get("text") for p in content if isinstance(p, dict) and p.get("type") == "text"]
            return "\n".join(p for p in parts if isinstance(p, str))
        return None
    return None


def _conversation(runtime: Runtime, key_index: int, scope: str | None) -> ConversationRef:
    """Stable per (key, scope); a fresh conversation per request without a scope."""
    if not scope:
        return runtime.tokens.start()
    digest = hmac.new(runtime.openai_key, f"{key_index}|{scope}".encode(), hashlib.sha256).hexdigest()
    return runtime.tokens.start(f"oa-{digest[:40]}")


class CommonMarkSafe(SafeMarkdown):
    """:class:`SafeMarkdown` for CommonMark/GFM renderers (LibreChat and similar).

    On top of the inline-link rewrite, ``]:`` is broken up too, so no link reference
    definition (``[x]: https://...``) can feed ``[text][x]`` or ``![x][x]``, and ``<`` is
    escaped, so neither autolinks nor raw HTML such as ``<img src=...>`` survive. Bare URLs
    stay plain text, which GFM may still show as a link: visible, but never fetched
    without a click.
    """

    _AFTER_CLOSE: ClassVar[str] = "(:"

    def _escape(self, text: str) -> str:
        return text.replace("<", "&lt;")


def _md_url(url: str) -> str:
    return url.replace("(", "%28").replace(")", "%29")


def sources_markdown(citations: list[dict[str, Any]], disclaimer: str = "") -> str:
    """``**Kilder**`` list of markdown links, one per citation number, then ``disclaimer``.

    Chat UIs show only the answer, so the disclaimer the native widget shows separately
    ends every answer here.
    """
    lines = ["", "", "**Kilder**", ""] if citations else []
    for c in citations:
        label = (
            c["page_title"]
            if c["section_title"] in ("", c["page_title"])
            else f"{c['page_title']} - {c['section_title']}"
        )
        status = f" – {c['status'].translate(_MD_SPECIAL)}" if c["status"] else ""
        lines.append(f"{c['n']}. [{label.translate(_MD_SPECIAL)}]({_md_url(c['url'])}){status}")
    footer = f"\n\n_{disclaimer.translate(_MD_SPECIAL)}_" if disclaimer else ""
    return "\n".join(lines) + footer


@router.get("/v1/models", response_model=None)
async def models(request: Request) -> Response:
    if _authorized(request) is None:
        return _unauthorized()
    return JSONResponse(
        {
            "object": "list",
            "data": [{"id": MODEL_ID, "object": "model", "created": 0, "owned_by": "legalbot"}],
        }
    )


@router.post("/v1/chat/completions", response_model=None)
async def chat_completions(request: Request) -> Response:
    key_index = _authorized(request)
    if key_index is None:
        return _unauthorized()
    runtime: Runtime = request.app.state.runtime
    body = await read_json_object(request)
    text = _last_user_text(body.get("messages")) if body else None
    if text is None:
        return _error(400, "Forespørgslen mangler en brugerbesked.", "invalid_request_error")
    try:
        query = sanitize_message(text, runtime.settings.max_message_chars)
    except InvalidMessage:
        limit = runtime.settings.max_message_chars
        return _error(400, f"Beskeden skal være på 1 til {limit} tegn.", "invalid_request_error")
    scope = request.headers.get("x-conversation") or (body or {}).get("user")
    if not isinstance(scope, str | None) or (scope and not _SCOPE.fullmatch(scope)):
        return _error(400, "Ugyldigt samtale-id.", "invalid_request_error")

    conversation = _conversation(runtime, key_index, scope)
    key = f"key:{key_index}"
    try:
        # The scope's own bucket first: a scope over its limit never spends the key's.
        runtime.limiter.hit(f"{key}:{scope or ''}")
        runtime.key_limiter.hit(key)
        releases = runtime.admit(conversation.id, runtime.key_streams, ((key, 1),))
    except Limited as exc:
        return _error(
            429,
            "Du har sendt for mange forespørgsler. Vent lidt, og prøv igen.",
            "rate_limit_error",
            exc.reason,
            exc.retry_after,
        )

    events = runtime.chat_events(conversation, query, runtime.client_ip(request), with_meta=False)
    completion_id = f"chatcmpl-{secrets.token_hex(12)}"
    markdown = CommonMarkSafe(runtime.settings.docs_site_url)
    disclaimer = runtime.settings.disclaimer
    if (body or {}).get("stream") is True:
        return SSEResponse(_stream(events, completion_id, markdown, disclaimer), on_close=releases)
    try:
        return await _complete(events, completion_id, markdown, disclaimer)
    finally:
        for release in releases:
            release()


def _chunk(completion_id: str, created: int, delta: dict[str, str], finish: str | None = None) -> bytes:
    return encode_openai_chunk(
        {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": created,
            "model": MODEL_ID,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }
    )


async def _stream(
    events: AsyncGenerator[Event, None], completion_id: str, markdown: SafeMarkdown, disclaimer: str
) -> AsyncGenerator[bytes, None]:
    created = int(time.time())
    yield _chunk(completion_id, created, {"role": "assistant", "content": ""})
    async with aclosing(events):
        async for event in events:
            if event.type == "delta" and (text := markdown.feed(event.data["text"])):
                yield _chunk(completion_id, created, {"content": text})
            elif event.type == "done":
                if tail := markdown.flush() + sources_markdown(event.data["citations"], disclaimer):
                    yield _chunk(completion_id, created, {"content": tail})
                yield _chunk(completion_id, created, {}, "stop")
            elif event.type == "error":
                yield encode_openai_chunk(
                    {"error": {"message": event.data["message"], "type": "server_error"}}
                )
    yield OPENAI_DONE


async def _complete(
    events: AsyncGenerator[Event, None], completion_id: str, markdown: SafeMarkdown, disclaimer: str
) -> Response:
    async with aclosing(events):
        async for event in events:
            if event.type == "done":
                answer = markdown.feed(event.data["answer"]) + markdown.flush()
                content = answer + sources_markdown(event.data["citations"], disclaimer)
                return JSONResponse(
                    {
                        "id": completion_id,
                        "object": "chat.completion",
                        "created": int(time.time()),
                        "model": MODEL_ID,
                        "choices": [
                            {
                                "index": 0,
                                "message": {"role": "assistant", "content": content},
                                "finish_reason": "stop",
                            }
                        ],
                        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                    }
                )
            if event.type == "error":
                retry_after = event.data["retry_after"]
                status = 429 if retry_after is not None else 502
                return _error(status, event.data["message"], "server_error", retry_after=retry_after)
    return _error(502, "Der kom intet svar. Prøv igen.", "server_error")
