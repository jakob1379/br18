"""One chat turn: upstream WeKnora frames → public events (CONTRACT §5).

Only four kinds of public event leave this module: ``status`` (a coarse stage, never
tool names, arguments or thinking text), ``delta`` (answer text with ``[n]`` markers),
``citation`` (public fields only) and a terminal ``done`` or ``error``. Everything else
upstream sends - thinking, reflection, tool calls and results, approval prompts, ids,
usage - is consumed here and dropped. Error messages are fixed strings; upstream error
text is never forwarded.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncGenerator, AsyncIterator, Awaitable
from contextlib import asynccontextmanager
from typing import Any, Final, Literal, TypeVar

from legalbot.resolver import CitationResolver, CitationRewriter
from legalbot.sse import Event
from legalbot.weknora import ChatUpstream, UpstreamConv, UpstreamError, UpstreamTimeout

__all__ = ["ERROR_MESSAGES", "TurnTranslator", "error_event", "run_turn", "upstream_error_event"]

log = logging.getLogger(__name__)

Stage = Literal["searching", "reading", "reasoning", "writing"]
T = TypeVar("T")

ERROR_MESSAGES: Final = {
    "upstream": "The assistant is unavailable right now. Please try again in a moment.",
    "timeout": "The answer took too long. Please try again, perhaps with a narrower question.",
    "busy": "The assistant is busy. Please wait a moment and try again.",
    "no_answer": "No answer could be produced for this question. Please rephrase it.",
}
_TOOL_STAGES: Final[dict[str, Stage]] = {
    "search_knowledge": "searching",
    "list_documents": "searching",
    "grep_chunks": "searching",
    "read_document": "reading",
}
_REASONING_FRAMES: Final = frozenset({"agent_query", "thinking", "reflection"})
_MESSAGES_TO_LOAD: Final = 5


class TurnFailed(Exception):
    """Upstream reported a failed turn (``error`` frame)."""


def error_event(kind: str, retry_after: int | None = None) -> Event:
    return Event("error", {"message": ERROR_MESSAGES[kind], "retry_after": retry_after})


def upstream_error_event(exc: Exception) -> Event:
    """Public error for an upstream failure; only status and ``Retry-After`` are used."""
    if isinstance(exc, TimeoutError | UpstreamTimeout):
        return error_event("timeout")
    if isinstance(exc, UpstreamError) and exc.status in (409, 429):
        return error_event("busy", exc.retry_after)
    if not isinstance(exc, UpstreamError | TurnFailed):
        log.error("turn failed", exc_info=exc, extra={"event": "turn_internal_error"})
    return error_event("upstream")


class TurnTranslator:
    """Stateful mapping of individual upstream frames to public events."""

    def __init__(self, resolver: CitationResolver, rewriter: CitationRewriter) -> None:
        self._resolver = resolver
        self._rewriter = rewriter
        self._stage: Stage | None = None
        self.completed = False
        self.final_content = ""
        self.streamed_answer = False

    def _status(self, stage: Stage) -> list[Event]:
        if stage == self._stage:
            return []
        self._stage = stage
        return [Event("status", {"stage": stage})]

    async def handle(self, frame: dict[str, Any]) -> list[Event]:
        kind = frame.get("response_type")
        raw = frame.get("data")
        data: dict[str, Any] = raw if isinstance(raw, dict) else {}
        if kind in _REASONING_FRAMES:
            return self._status("reasoning")
        if kind == "tool_call":
            return self._status(_TOOL_STAGES.get(str(data.get("tool_name")), "reasoning"))
        if kind == "tool_result":
            self._harvest_tool_result(data)
            return []
        if kind == "references":
            refs = frame.get("knowledge_references")
            refs = refs if isinstance(refs, list) else data.get("references")
            self._resolver.set_references(refs if isinstance(refs, list) else [])
            return []
        if kind == "answer":
            return await self._answer(frame.get("content"))
        if kind == "complete":
            self.completed = True
            final = data.get("final_content")
            self.final_content = final if isinstance(final, str) else ""
            return []
        if kind == "error":
            raise TurnFailed
        return []  # approval prompts, titles, usage, memory, ... are never public

    def _harvest_tool_result(self, data: dict[str, Any]) -> None:
        """Agent mode has no live ``references`` event: search rows carry the refs."""
        results = data.get("results")
        if isinstance(results, list):
            self._resolver.add_refs(results)

    async def _answer(self, content: object) -> list[Event]:
        if not isinstance(content, str) or not content:
            return []
        self.streamed_answer = True
        return self._status("writing") + await self._rewriter.feed(content)


async def run_turn(
    upstream: ChatUpstream,
    conv: UpstreamConv,
    query: str,
    client_ip: str | None,
    resolver: CitationResolver,
    *,
    timeout_s: float,
) -> AsyncGenerator[Event, None]:
    """Stream one turn's public events, ending with exactly one ``done`` or ``error``.

    ``timeout_s`` bounds the whole turn (stream, chunk fetches and the
    ``messages/load`` fallback). Closing this generator closes the upstream stream.
    """
    deadline = asyncio.get_running_loop().time() + timeout_s

    async def bounded(awaitable: Awaitable[T]) -> T:
        async with asyncio.timeout_at(deadline):
            return await awaitable

    async def fetch_chunk(chunk_id: str) -> dict[str, Any] | None:
        return await upstream.get_chunk(conv, chunk_id, client_ip)

    rewriter = CitationRewriter(resolver, fetch_chunk)
    translator = TurnTranslator(resolver, rewriter)
    try:
        async with _closing(upstream.stream(conv, query, client_ip)) as frames:
            while not translator.completed:
                try:
                    frame = await bounded(anext(frames))
                except StopAsyncIteration:
                    break
                if isinstance(frame, dict):
                    for event in await bounded(translator.handle(frame)):
                        yield event
        if not translator.completed:
            raise UpstreamError("upstream stream ended before completion", code="incomplete_stream")
        if not translator.streamed_answer and translator.final_content:
            for event in await bounded(rewriter.feed(translator.final_content)):
                yield event
        for event in await bounded(rewriter.flush()):
            yield event
        if rewriter.unresolved:
            for event in await bounded(_load_fallback(upstream, conv, client_ip, resolver, rewriter)):
                yield event
    except Exception as exc:  # noqa: BLE001 - every failure becomes one generic public error event
        yield upstream_error_event(exc)
        return
    if not rewriter.answer.strip():
        yield error_event("no_answer")
        return
    yield Event("done", {"answer": rewriter.answer, "citations": rewriter.citations()})


@asynccontextmanager
async def _closing(frames: AsyncIterator[T]) -> AsyncIterator[AsyncIterator[T]]:
    """Close an upstream iterator (an async generator holding an HTTP stream) on exit."""
    try:
        yield frames
    finally:
        aclose = getattr(frames, "aclose", None)
        if aclose is not None:
            await aclose()


async def _load_fallback(
    upstream: ChatUpstream,
    conv: UpstreamConv,
    client_ip: str | None,
    resolver: CitationResolver,
    rewriter: CitationRewriter,
) -> list[Event]:
    """After ``complete``: harvest persisted refs and retry unresolved tags.

    Agent turns persist ``knowledge_references: []`` (verified live on v0.9.1); their search
    rows survive only in ``agent_steps[].tool_calls[].result.data.results``, the same rows
    the live ``tool_result`` frames carried. Both places are harvested.
    """
    try:
        messages = await upstream.load_messages(conv, client_ip, _MESSAGES_TO_LOAD)
    except (UpstreamError, ValueError):  # best effort: the answer itself is complete
        log.warning("messages/load fallback failed", extra={"event": "load_messages_failed"})
        return []
    for message in messages:
        if message.get("role") == "assistant":
            resolver.add_refs(_persisted_refs(message))
    return await rewriter.resolve_pending()


def _persisted_refs(message: dict[str, Any]) -> list[Any]:
    refs = message.get("knowledge_references")
    found: list[Any] = list(refs) if isinstance(refs, list) else []
    steps = message.get("agent_steps")
    for step in steps if isinstance(steps, list) else []:
        calls = step.get("tool_calls") if isinstance(step, dict) else None
        for call in calls if isinstance(calls, list) else []:
            result = call.get("result") if isinstance(call, dict) else None
            data = result.get("data") if isinstance(result, dict) else None
            rows = data.get("results") if isinstance(data, dict) else None
            if isinstance(rows, list):
                found.extend(rows)
    return found
