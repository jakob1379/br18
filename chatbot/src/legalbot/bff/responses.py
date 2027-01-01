"""Request/response helpers shared by the public and OpenAI-compatible endpoints."""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator, Callable, Sequence
from contextlib import aclosing
from typing import Any

from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse
from starlette.types import Receive, Scope, Send

__all__ = ["SSEResponse", "read_json_object", "reject"]


class SSEResponse(StreamingResponse):
    """``text/event-stream`` response that always cleans up.

    The body generator is closed and every ``on_close`` callback runs when the response
    ends for any reason - completion, error, or client disconnect (which cancels the
    stream, and with it the upstream WeKnora request).
    """

    def __init__(
        self, content: AsyncGenerator[bytes, None], on_close: Sequence[Callable[[], None]] = ()
    ) -> None:
        super().__init__(
            content,
            media_type="text/event-stream; charset=utf-8",
            headers={"cache-control": "no-store, no-transform", "x-accel-buffering": "no"},
        )
        self._content = content
        self._on_close = tuple(on_close)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        try:
            async with aclosing(self._content):
                await super().__call__(scope, receive, send)
        finally:
            for callback in self._on_close:
                callback()


def reject(status: int, message: str, retry_after: int | None = None) -> JSONResponse:
    """A JSON error shaped like the public ``error`` event payload."""
    headers = {"retry-after": str(retry_after)} if retry_after is not None else None
    return JSONResponse({"message": message, "retry_after": retry_after}, status_code=status, headers=headers)


async def read_json_object(request: Request) -> dict[str, Any] | None:
    """The body as a JSON object, or ``None`` (wrong content type, bad JSON, not an object).

    Nesting too deep for the parser (``[[[[...``, which fits in any body limit) is bad JSON
    too, not a server error.
    """
    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        return None
    try:
        data = json.loads(await request.body())
    except (ValueError, RecursionError):  # UnicodeDecodeError is a ValueError
        return None
    return data if isinstance(data, dict) else None
