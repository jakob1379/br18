"""The BFF plus the built chat window under ``/chat/``: ``uvicorn legalbot.chat_ui:app``.

The window (``ui/``, built with ``npm run build``) runs in an iframe on the site and must come from
the BFF's origin, so that it can call ``/api/*`` without CORS. ``CHAT_UI_DIST`` names the build
folder (default ``ui/dist``); ``ALLOWED_ORIGINS`` must contain the BFF's own public origin, because
the browser sends that origin with the window's questions.
"""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path
from urllib.parse import urlsplit

from starlette.applications import Starlette
from starlette.datastructures import MutableHeaders
from starlette.routing import Mount
from starlette.staticfiles import StaticFiles
from starlette.types import ASGIApp, Message, Receive, Scope, Send

__all__ = ["ChatUI"]


class ChatUI:
    """Serve ``dist`` under ``/chat/`` and pass every other request to ``bff``."""

    def __init__(self, bff: ASGIApp, dist: Path, site_url: str) -> None:
        self._bff = bff
        self._window = Starlette(routes=[Mount("/chat", StaticFiles(directory=dist, html=True))])
        site = urlsplit(site_url)
        self._headers = {
            "content-security-policy": (
                "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                "img-src data:; base-uri 'none'; form-action 'none'; "
                f"frame-ancestors {site.scheme}://{site.netloc}"
            ),
            "x-content-type-options": "nosniff",
            "referrer-policy": "no-referrer",
            # The site loads the loader script from another origin.
            "cross-origin-resource-policy": "cross-origin",
            "cache-control": "no-cache",
        }

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith("/chat/"):
            await self._bff(scope, receive, send)
            return

        async def with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).update(self._headers)
            await send(message)

        await self._window(scope, receive, with_headers)


@cache
def _default_app() -> ChatUI:
    from legalbot.bff.app import app as bff

    dist = Path(os.environ.get("CHAT_UI_DIST") or "ui/dist")
    return ChatUI(bff, dist, bff.state.runtime.settings.docs_site_url)


def __getattr__(name: str) -> ChatUI:
    if name == "app":
        return _default_app()
    raise AttributeError(name)
