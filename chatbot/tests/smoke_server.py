"""Mock stack for the chat window's browser smoke test (ui/tests/smoke.mjs).

Two origins, like a site and its BFF: the strictly built Zensical site on ``localhost``, with
``navigation.instant`` as on legoleze and the Content-Security-Policy that ``scripts/csp_header.py``
derives from it, and on ``127.0.0.1`` the real BFF (``UPSTREAM_MODE=mock``: the fake WeKnora
in-process) with the built window from ``ui/dist`` under ``/chat/``.

A request header ``X-Test-Mode`` (set by the test through Playwright request routing) bends the
``/api/chat`` stream the BFF produced:

* ``slow``      ~120 ms between frames, to observe progressive rendering and the stop button
* ``xss``       hostile markdown/HTML appended to the first delta and to ``done.answer``, plus
                citations with ``javascript:``/``data:``/off-site URLs
* ``span``      a citation of a ``<span id>`` inside a paragraph, as on the legoleze law texts
* ``midstream`` an ``error`` event after the first delta
* ``cut``       the stream ends after the first delta, without ``done``

Usage: ``uv run python tests/smoke_server.py --port 29123 --bff-port 29124 --workdir DIR`` prints
``READY <url>`` once serving. ``tests/test_ui_smoke.py`` drives it.
"""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import re
import secrets
import shutil
import subprocess
import sys
from collections.abc import Awaitable, Callable, MutableMapping
from pathlib import Path
from types import ModuleType
from typing import Any

import uvicorn
from starlette.staticfiles import StaticFiles

from legalbot.anchors import AnchorStore, build_anchor_map
from legalbot.bff.app import create_app
from legalbot.chat_ui import ChatUI
from legalbot.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]
Receive = Callable[[], Awaitable[Message]]
Send = Callable[[Message], Awaitable[None]]
ASGIApp = Callable[[Scope, Receive, Send], Awaitable[None]]

HOSTILE = (
    '\n\nINJECTED: <img src=x onerror="window.__xss=(window.__xss||0)+1"> '
    "<script>window.__xss=(window.__xss||0)+1</script> "
    "[click me](javascript:window.__xss=(window.__xss||0)+1) "
    "[JaVaScRiPt](JaVaScRiPt:window.__xss=1) [entity](&#106;avascript:window.__xss=1) "
    "[ctl](java\tscript:window.__xss=1) [vb](vbscript:msgbox(1)) "
    "[data](data:text/html;base64,PHNjcmlwdD5hbGVydCgxKTwvc2NyaXB0Pg==) "
    "[phish](https://evil.example/login) ![pixel](https://evil.example/pixel.png) "
    '<a href="javascript:window.__xss=1">raw anchor</a> '
    "\\[esc](javascript:window.__xss=1) [[nested](javascript:x)](https://evil.example/) "
    "[ref link][r] <https://evil.example/autolink> <javascript:window.__xss=1> "
    "[99] [98] [97]\n\n[r]: javascript:window.__xss=1\n\n"
)
HOSTILE_CITATIONS = [
    {"n": 99, "url": "javascript:window.__xss=1//https://docs/", "page_title": "x", "section_title": "x"},
    {"n": 98, "url": "https://evil.example/contracts/msa/#s9-2", "page_title": "evil", "section_title": ""},
    {
        "n": 97,
        "url": "data:text/html,<script>window.__xss=1</script>",
        "page_title": "d",
        "section_title": "",
    },
]
STATUS = "Teksten er som udstedt og er ændret af 2 senere ændringslove, som ikke er indarbejdet."
SPAN_PAGE = "da/saerlige-vilkaar"
SPAN_PARAGRAPH = '\n\n<span id="p5-stk2"><em>Stk. 2.</em></span> Et afsnit med sit anker inde i teksten, som på legoleze.\n'


def _csp_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("csp_header", ROOT / "scripts" / "csp_header.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def prepare(workdir: Path, site_url: str, bff_origin: str) -> tuple[Path, Path]:
    """Build the site for ``site_url`` and an anchor store for it; returns (site_dir, store)."""
    src = workdir / "docs-site"
    if src.exists():
        shutil.rmtree(src)
    shutil.copytree(ROOT / "docs-site" / "docs", src / "docs")
    config = (ROOT / "docs-site" / "zensical.toml").read_text(encoding="utf-8")
    config = re.sub(r"(?m)^site_url = .*$", f'site_url = "{site_url}"', config)
    config = config.replace("http://localhost:8787", bff_origin)
    config = config.replace("features = [", 'features = [\n  "navigation.instant",')
    (src / "zensical.toml").write_text(config, encoding="utf-8")
    page = src / "docs" / f"{SPAN_PAGE}.md"
    page.write_text(page.read_text(encoding="utf-8") + SPAN_PARAGRAPH, encoding="utf-8")
    subprocess.run(
        [sys.executable, "-m", "zensical", "build", "--strict", "--clean"],
        cwd=src,
        check=True,
        capture_output=True,
    )
    site = src / "site"
    anchor_map = build_anchor_map(src / "docs", site, site_url, src / "zensical.toml")
    pages = {p["src"]: p for p in anchor_map["pages"]}
    pages["contracts/msa.md"]["act"] = {"status": STATUS}
    knowledge = {f"k-{i}": {"src": s, "sha256": p["sha256"]} for i, (s, p) in enumerate(pages.items())}
    store_path = workdir / "anchor_store.json"
    AnchorStore(site_url, "kb-smoke", knowledge, pages).save(store_path)  # type: ignore[arg-type]
    return site, store_path


def _frames(text: str) -> tuple[list[str], str]:
    *blocks, rest = text.split("\n\n")
    return blocks, rest


def _parse(block: str) -> tuple[str, dict[str, Any]]:
    event, data = "message", []
    for line in block.split("\n"):
        if line.startswith("event:"):
            event = line[6:].strip()
        elif line.startswith("data:"):
            data.append(line[5:].lstrip())
    return event, json.loads("\n".join(data) or "{}")


def _encode(event: str, data: dict[str, Any]) -> bytes:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n".encode()


class StreamFaults:
    """Rewrites the BFF's /api/chat SSE body according to ``X-Test-Mode`` (see module doc)."""

    def __init__(self, app: ASGIApp, span_url: str) -> None:
        self.app = app
        self.span = {"n": 9, "url": span_url, "page_title": "Særlige vilkår", "section_title": "§ 5, stk. 2"}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        headers = dict(scope.get("headers") or [])
        mode = headers.get(b"x-test-mode", b"").decode()
        if scope["type"] != "http" or scope["path"] != "/api/chat" or not mode:
            await self.app(scope, receive, send)
            return
        state: dict[str, Any] = {"buf": "", "deltas": 0, "closed": False, "sse": False}

        async def emit(chunk: bytes, more: bool = True) -> None:
            if not state["closed"]:
                await send({"type": "http.response.body", "body": chunk, "more_body": more})
                state["closed"] = not more

        async def transform(event: str, data: dict[str, Any]) -> None:
            if mode == "slow":
                await asyncio.sleep(0.12)
            if event == "delta":
                state["deltas"] += 1
                if mode == "xss" and state["deltas"] == 1:
                    data["text"] += HOSTILE
                    for citation in HOSTILE_CITATIONS:
                        await emit(_encode("citation", citation))
                if mode == "span" and state["deltas"] == 1:
                    data["text"] = "Se bestemmelsen [9]. " + data["text"]
                    await emit(_encode("citation", self.span))
                await emit(_encode(event, data))
                if mode == "midstream" and state["deltas"] == 1:
                    await emit(
                        _encode("error", {"message": "Upstream failed mid-answer.", "retry_after": None})
                    )
                    await emit(b"", more=False)
                if mode == "cut" and state["deltas"] == 1:
                    await emit(b"", more=False)
                return
            if event == "done" and mode == "xss":
                data["answer"] += HOSTILE
                data["citations"] = list(data["citations"]) + HOSTILE_CITATIONS
            if event == "done" and mode == "span":
                data["answer"] = "Se bestemmelsen [9]. " + data["answer"]
                data["citations"] = [*data["citations"], self.span]
            await emit(_encode(event, data))

        async def wrapped(message: Message) -> None:
            if message["type"] == "http.response.start":
                ctype = dict(message.get("headers") or []).get(b"content-type", b"")
                state["sse"] = b"event-stream" in ctype
                await send(message)
                return
            if message["type"] != "http.response.body" or not state["sse"]:
                await send(message)
                return
            blocks, state["buf"] = _frames(state["buf"] + message.get("body", b"").decode())
            for block in blocks:
                await transform(*_parse(block))
            if not message.get("more_body", False):
                await emit(b"", more=False)

        await self.app(scope, receive, wrapped)


def with_csp(app: ASGIApp, policy: str) -> ASGIApp:
    async def wrapped(scope: Scope, receive: Receive, send: Send) -> None:
        async def with_header(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [
                    *message.get("headers", []),
                    (b"content-security-policy", policy.encode()),
                ]
            await send(message)

        await app(scope, receive, with_header)

    return wrapped


def build_apps(site: Path, store: Path, origin: str, bff_origin: str) -> tuple[ASGIApp, ASGIApp]:
    csp_header = _csp_module()
    found = csp_header.collect(site)
    # The production policy minus upgrade-insecure-requests, with a plain http BFF: a local stack.
    placeholder = "https://bff.example"
    policy = csp_header.build_policy(found.scripts, found.styles, [placeholder])
    policy = policy.replace("; upgrade-insecure-requests", "").replace(placeholder, bff_origin)
    settings = Settings.from_env(
        {
            "UPSTREAM_MODE": "mock",
            "DOCS_SITE_URL": origin + "/",
            "ANCHOR_STORE": str(store),
            "ALLOWED_ORIGINS": bff_origin,
            "BFF_SECRET": secrets.token_urlsafe(32),
            "RATE_PER_MIN": "1000",
            "RATE_PER_DAY": "10000",
            "MAX_STREAMS_PER_IP": "8",
            "LOG_LEVEL": "WARNING",
        }
    )
    bff = StreamFaults(create_app(settings), f"{origin}/{SPAN_PAGE}/#p5-stk2")
    window = ChatUI(bff, ROOT / "ui" / "dist", settings.docs_site_url)
    return with_csp(StaticFiles(directory=site, html=True), policy), window


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0] if __doc__ else None)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--bff-port", type=int, required=True)
    parser.add_argument("--workdir", type=Path, required=True)
    args = parser.parse_args(argv)
    origin, bff_origin = f"http://localhost:{args.port}", f"http://127.0.0.1:{args.bff_port}"
    args.workdir.mkdir(parents=True, exist_ok=True)
    site, store = prepare(args.workdir, origin + "/", bff_origin)
    apps = zip(build_apps(site, store, origin, bff_origin), (args.port, args.bff_port), strict=True)
    servers = [
        uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
        for app, port in apps
    ]

    async def run() -> None:
        tasks = [asyncio.create_task(server.serve()) for server in servers]
        while not all(server.started for server in servers):
            await asyncio.sleep(0.05)
        print(f"READY {origin}/", flush=True)
        await asyncio.gather(*tasks)

    asyncio.run(run())


if __name__ == "__main__":
    main()
