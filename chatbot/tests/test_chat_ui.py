"""The BFF with the built chat window under ``/chat/`` (legalbot.chat_ui)."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route

from legalbot.chat_ui import ChatUI


@pytest.fixture
def client(tmp_path: Path) -> httpx.AsyncClient:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html>vindue", encoding="utf-8")
    (dist / "legalbot.js").write_text("void 0", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("secret", encoding="utf-8")
    bff = Starlette(routes=[Route("/api/config", lambda _: PlainTextResponse("bff"))])
    transport = httpx.ASGITransport(app=ChatUI(bff, dist, "https://ret.example/lov/"))
    return httpx.AsyncClient(transport=transport, base_url="https://bff.example")


async def test_window_and_loader_are_served_for_framing_by_the_site_only(client: httpx.AsyncClient) -> None:
    page = await client.get("/chat/")
    assert page.status_code == 200 and "vindue" in page.text
    policy = page.headers["content-security-policy"]
    assert policy.endswith("frame-ancestors https://ret.example")
    assert "unsafe" not in policy and "x-frame-options" not in page.headers
    loader = await client.get("/chat/legalbot.js")
    assert loader.headers["content-type"].startswith("text/javascript")
    assert loader.headers["cross-origin-resource-policy"] == "cross-origin"


async def test_other_requests_reach_the_bff_unchanged(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/config")
    assert response.text == "bff" and "content-security-policy" not in response.headers


@pytest.mark.parametrize("path", ["/chat/missing.js", "/chat/%2e%2e/secret.txt"])
async def test_nothing_outside_the_build_is_served(client: httpx.AsyncClient, path: str) -> None:
    assert (await client.get(path)).status_code == 404
