"""Pure-ASGI middleware: security headers, access log, exact-origin CORS + Origin
enforcement for ``/api/*``, and a request body size limit.

Pure ASGI (rather than ``BaseHTTPMiddleware``) keeps streaming responses streaming and
lets client disconnects cancel the endpoint.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Collection, Sequence
from typing import Final

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from legalbot.bff.jsonlog import client_tag
from legalbot.bff.security import client_ip
from legalbot.settings import IPNetwork

__all__ = [
    "AccessLogMiddleware",
    "BodyLimitMiddleware",
    "OriginPolicyMiddleware",
    "SecurityHeadersMiddleware",
    "send_json",
]

access_log = logging.getLogger("legalbot.access")

SECURITY_HEADERS: Final = {
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
    "content-security-policy": (
        "default-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
    ),
    "cross-origin-opener-policy": "same-origin",
    "cross-origin-resource-policy": "same-origin",
    "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "strict-transport-security": "max-age=31536000; includeSubDomains",
    "cache-control": "no-store",
}
_CORS_METHODS: Final = "GET, POST"
_CORS_HEADERS: Final = "Content-Type, X-Turnstile-Token"
_SAFE_METHODS: Final = frozenset({"GET", "HEAD"})


async def send_json(send: Send, status: int, payload: object, headers: dict[str, str] | None = None) -> None:
    """Send a complete JSON response from middleware."""
    body = json.dumps(payload, separators=(",", ":")).encode()
    raw = [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]
    raw += [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()]
    await send({"type": "http.response.start", "status": status, "headers": raw})
    await send({"type": "http.response.body", "body": body})


class SecurityHeadersMiddleware:
    """Add :data:`SECURITY_HEADERS` to every HTTP response (unless already set)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in SECURITY_HEADERS.items():
                    headers.setdefault(name, value)
            await send(message)

        await self.app(scope, receive, send_with_headers)


class AccessLogMiddleware:
    """One structured line per request: method, path (no query), status, duration, client hash."""

    def __init__(self, app: ASGIApp, trusted_proxies: Sequence[IPNetwork], log_key: bytes) -> None:
        self.app = app
        self._trusted = trusted_proxies
        self._key = log_key

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        started = time.perf_counter()
        status = 500

        async def capture(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, capture)
        finally:
            peer = scope.get("client")
            ip = client_ip(
                peer[0] if peer else None, Headers(scope=scope).get("x-forwarded-for"), self._trusted
            )
            access_log.info(
                "request",
                extra={
                    "event": "http_request",
                    "method": scope["method"],
                    "path": scope["path"],
                    "status": status,
                    "duration_ms": round((time.perf_counter() - started) * 1000, 1),
                    "client": client_tag(self._key, ip),
                },
            )


class OriginPolicyMiddleware:
    """Exact-origin CORS for ``/api/*`` plus server-side Origin enforcement.

    * Preflight from an allowed origin → 204 with CORS headers; otherwise 403.
    * A request whose ``Origin`` is present but not allowed → 403.
    * A state-changing request (not GET/HEAD) without ``Origin`` → 403: browsers always
      send it on POST, so its absence means a non-browser client.

    CORS is a browser-side control; this check makes the allowlist server-side too
    (forgeable by scripts, which the rate limits and Turnstile address).
    """

    def __init__(self, app: ASGIApp, allowed_origins: Collection[str], prefix: str = "/api/") -> None:
        self.app = app
        self._allowed = frozenset(o.lower() for o in allowed_origins)
        self._prefix = prefix

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith(self._prefix):
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)
        origin = headers.get("origin")
        allowed = origin is not None and origin.lower() in self._allowed
        method = scope["method"]
        if method == "OPTIONS":
            if allowed and headers.get("access-control-request-method", "").upper() in ("GET", "POST"):
                await self._preflight(send, origin or "")
            else:
                await send_json(
                    send, 403, {"message": "Siden har ikke adgang til assistenten."}, {"vary": "Origin"}
                )
            return
        if (origin is not None and not allowed) or (origin is None and method not in _SAFE_METHODS):
            await send_json(
                send, 403, {"message": "Siden har ikke adgang til assistenten."}, {"vary": "Origin"}
            )
            return
        if not allowed:
            await self.app(scope, receive, send)
            return

        async def send_with_cors(message: Message) -> None:
            if message["type"] == "http.response.start":
                out = MutableHeaders(scope=message)
                out["access-control-allow-origin"] = origin or ""
                out["access-control-expose-headers"] = "Retry-After"
                out.add_vary_header("Origin")
            await send(message)

        await self.app(scope, receive, send_with_cors)

    @staticmethod
    async def _preflight(send: Send, origin: str) -> None:
        headers = [
            (b"access-control-allow-origin", origin.encode()),
            (b"access-control-allow-methods", _CORS_METHODS.encode()),
            (b"access-control-allow-headers", _CORS_HEADERS.encode()),
            (b"access-control-max-age", b"600"),
            (b"vary", b"Origin"),
            (b"content-length", b"0"),
        ]
        await send({"type": "http.response.start", "status": 204, "headers": headers})
        await send({"type": "http.response.body", "body": b""})


class _BodyTooLarge(Exception):
    pass


class BodyLimitMiddleware:
    """Reject request bodies over ``max_bytes`` (declared or streamed) with 413."""

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self._max = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        declared = Headers(scope=scope).get("content-length")
        if declared is not None and (not declared.isdigit() or int(declared) > self._max):
            await send_json(send, 413, {"message": "Forespørgslen er for stor."})
            return
        received = 0
        response_started = False

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self._max:
                    raise _BodyTooLarge
            return message

        async def tracking_send(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, limited_receive, tracking_send)
        except _BodyTooLarge:
            if response_started:
                raise
            await send_json(send, 413, {"message": "Forespørgslen er for stor."})
