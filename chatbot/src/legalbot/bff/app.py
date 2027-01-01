"""The public backend-for-frontend (CONTRACT §5): ``uvicorn legalbot.bff.app:app``.

Routes: ``POST /api/chat`` (SSE), ``GET /api/config``, ``GET /healthz``, the
OpenAI-compatible ``/v1`` routes from :mod:`legalbot.bff.openai_compat`.

Request admission for ``/api/chat``, cheapest check first: Origin/CORS and body size
(middleware) → JSON shape and message sanitisation → per-client token buckets (IPv6: per
/64, /56 and /48) → Turnstile (new or server-forgotten conversations, and every
``TURNSTILE_TURNS_PER_SOLVE`` turns) → global concurrent-turn cap → per-client stream cap →
one turn at a time per conversation → global daily budget. Only then is WeKnora contacted.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, AsyncIterator
from contextlib import AsyncExitStack, aclosing, asynccontextmanager
from functools import cache
from typing import Any

import httpx
from fastapi import FastAPI, Request
from starlette.responses import JSONResponse, Response

from legalbot.anchors import AnchorStore
from legalbot.bff.jsonlog import configure_logging
from legalbot.bff.limits import Limited
from legalbot.bff.middleware import (
    AccessLogMiddleware,
    BodyLimitMiddleware,
    OriginPolicyMiddleware,
    SecurityHeadersMiddleware,
)
from legalbot.bff.openai_compat import router as openai_router
from legalbot.bff.responses import SSEResponse, read_json_object, reject
from legalbot.bff.runtime import Runtime
from legalbot.bff.security import InvalidMessage, TurnstileVerifier, rate_keys, sanitize_message
from legalbot.bff.upstream import build_upstream
from legalbot.settings import Settings
from legalbot.sse import Event, encode_event
from legalbot.weknora import ChatUpstream

__all__ = ["create_app"]

_LIMIT_MESSAGES = {
    "rate_limited": "Too many questions. Please wait a little before asking again.",
    "daily_budget_exhausted": "The assistant has reached its daily limit. Please come back tomorrow.",
    "too_many_streams": "Please wait for the current answer to finish.",
    "busy": "The assistant is busy right now. Please try again in a moment.",
}


def create_app(
    settings: Settings,
    *,
    store: AnchorStore | None = None,
    upstream: ChatUpstream | None = None,
    http_client: httpx.AsyncClient | None = None,
) -> FastAPI:
    """Build the BFF. ``store``/``upstream``/``http_client`` are injectable for tests;
    anything created here is closed on shutdown."""
    anchor_store = store or AnchorStore.load(settings.anchor_store)
    owned: list[Any] = []
    if upstream is None:
        upstream = build_upstream(settings, anchor_store.kb_id)
        owned.append(upstream)
    turnstile = None
    if settings.turnstile_secret:
        if http_client is None:
            http_client = httpx.AsyncClient(follow_redirects=False)
            owned.append(http_client)
        turnstile = TurnstileVerifier(settings.turnstile_secret, http_client)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        async with AsyncExitStack() as stack:
            for resource in owned:
                stack.push_async_callback(resource.aclose)
            yield

    app = FastAPI(title="legalbot BFF", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.runtime = Runtime.build(settings, anchor_store, upstream, turnstile)
    app.include_router(openai_router)
    _add_public_routes(app)
    # Added last = outermost: headers and access log cover every rejection below them.
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_body_bytes)
    app.add_middleware(OriginPolicyMiddleware, allowed_origins=settings.allowed_origins)
    app.add_middleware(
        AccessLogMiddleware,
        trusted_proxies=settings.trusted_proxies,
        log_key=app.state.runtime.log_key,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    return app


def _limited(exc: Limited) -> JSONResponse:
    return reject(429, _LIMIT_MESSAGES[exc.reason], exc.retry_after)


def _add_public_routes(app: FastAPI) -> None:
    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/config")
    async def config(request: Request) -> dict[str, Any]:
        settings = request.app.state.runtime.settings
        return {
            "disclaimer": settings.disclaimer,
            "site_url": settings.docs_site_url,
            "max_message_chars": settings.max_message_chars,
            "turnstile_site_key": settings.turnstile_site_key or None,
        }

    @app.post("/api/chat")
    async def chat(request: Request) -> Response:
        runtime: Runtime = request.app.state.runtime
        settings = runtime.settings
        body = await read_json_object(request)
        message, token = (body or {}).get("message"), (body or {}).get("conversation")
        if body is None or not isinstance(message, str) or not isinstance(token, str | None):
            return reject(400, "Invalid request.")
        try:
            message = sanitize_message(message, settings.max_message_chars)
        except InvalidMessage:
            return reject(400, f"Please enter a question of 1 to {settings.max_message_chars} characters.")

        ip = runtime.client_ip(request)
        keys = rate_keys(ip)
        conversation = runtime.tokens.verify(token)
        try:
            runtime.limiter.hit_many(keys)
        except Limited as exc:
            return _limited(exc)
        solve = runtime.challenge_due(conversation)
        if (
            solve
            and runtime.turnstile is not None
            and not await runtime.turnstile.verify(request.headers.get("x-turnstile-token"), ip)
        ):
            return reject(403, "Please complete the verification challenge.")
        conversation = conversation or runtime.tokens.start()
        try:
            releases = runtime.admit(conversation.id, runtime.streams, keys)
        except Limited as exc:
            return _limited(exc)
        runtime.spend_verified_turn(conversation.id, solved=solve)

        events = runtime.chat_events(conversation, message, ip, with_meta=True)
        return SSEResponse(_encode(events), on_close=releases)


async def _encode(events: AsyncGenerator[Event, None]) -> AsyncGenerator[bytes, None]:
    async with aclosing(events):
        async for event in events:
            yield encode_event(event)


@cache
def _default_app() -> FastAPI:
    settings = Settings.from_env()
    configure_logging(settings.log_level)
    return create_app(settings)


def __getattr__(name: str) -> FastAPI:
    """``legalbot.bff.app:app`` is built from the environment on first access, so importing
    this module (e.g. in tests) needs no configuration."""
    if name == "app":
        return _default_app()
    raise AttributeError(name)
