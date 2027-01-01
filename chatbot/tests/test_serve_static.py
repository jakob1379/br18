"""Tests for scripts/serve_static.py: the demo file server sends CORS headers for the same paths as
the ``@modules`` matcher in deploy/Caddyfile (``/assets/*.mjs /assets/vendor/*``)."""

from __future__ import annotations

import functools
import importlib.util
import re
import sys
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("serve_static", ROOT / "scripts" / "serve_static.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


serve_static = _load()


@pytest.fixture
def base_url(tmp_path: Path) -> Iterator[str]:
    vendor = tmp_path / "assets" / "vendor" / "deep-chat"
    vendor.mkdir(parents=True)
    (vendor / "deepChat.bundle.mjs").write_text("export {};\n", encoding="utf-8")
    (vendor / "LICENSE").write_text("MIT\n", encoding="utf-8")
    (tmp_path / "assets" / "legalbot-chat.mjs").write_text("export {};\n", encoding="utf-8")
    (tmp_path / "assets" / "legalbot-widget.js").write_text("void 0;\n", encoding="utf-8")
    (tmp_path / "index.html").write_text("<!doctype html>\n", encoding="utf-8")
    handler = functools.partial(serve_static.Handler, directory=str(tmp_path))
    server = serve_static.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _headers(url: str) -> dict[str, str]:
    with urllib.request.urlopen(url, timeout=5) as response:
        return {k.lower(): v for k, v in response.headers.items()}


@pytest.mark.parametrize(
    ("path", "cors", "ctype"),
    [
        ("/assets/legalbot-chat.mjs", True, "text/javascript"),
        ("/assets/vendor/deep-chat/deepChat.bundle.mjs", True, "text/javascript"),
        ("/assets/vendor/deep-chat/LICENSE", True, None),
        ("/assets/legalbot-widget.js", False, None),
        ("/index.html", False, "text/html"),
    ],
)
def test_cors_matches_caddy_modules_matcher(base_url: str, path: str, cors: bool, ctype: str | None) -> None:
    headers = _headers(base_url + path)
    assert ("access-control-allow-origin" in headers) is cors
    if cors:
        assert headers["access-control-allow-origin"] == "*"
    if ctype:
        assert headers["content-type"].startswith(ctype)


def test_caddy_matcher_is_the_one_mirrored() -> None:
    caddyfile = (ROOT / "deploy" / "Caddyfile").read_text(encoding="utf-8")
    assert re.search(r"@modules path /assets/\*\.mjs /assets/vendor/\*\s*$", caddyfile, re.MULTILINE)


TAG = '<script src="/chat/loader.js" defer></script>'


@pytest.fixture
def injecting(tmp_path: Path) -> Iterator[str]:
    site, chat = tmp_path / "site", tmp_path / "chat"
    (site / "dok").mkdir(parents=True)
    (site / "empty").mkdir()
    chat.mkdir()
    (tmp_path / "secret.txt").write_text("secret\n", encoding="utf-8")
    (site / "link.txt").symlink_to(tmp_path / "secret.txt")
    (site / "link.html").symlink_to(tmp_path / "secret.txt")
    (site / "dok" / "index.html").write_text("<body><p>\u00e6</p></body>", encoding="utf-8")
    (site / "done.html").write_text(f"<body>{TAG}</body>", encoding="utf-8")
    (site / "search.json").write_text('{"text": "</body>"}', encoding="utf-8")
    (chat / "loader.js").write_text("void 0;\n", encoding="utf-8")
    snippet = tmp_path / "csp.caddy"
    snippet.write_text(
        "header Content-Security-Policy \"script-src 'self'; upgrade-insecure-requests\"\n", encoding="utf-8"
    )
    handler = functools.partial(
        serve_static.Handler,
        directory=str(site),
        chat_tag=TAG,
        chat_dir=str(chat),
        policy=serve_static.read_policy(snippet),
    )
    server = serve_static.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _get(url: str) -> tuple[dict[str, str], str]:
    with urllib.request.urlopen(url, timeout=5) as response:
        headers = {k.lower(): v for k, v in response.headers.items()}
        body = response.read()
    assert int(headers["content-length"]) == len(body)
    return headers, body.decode()


@pytest.mark.parametrize("path", ["/dok/", "/dok/index.html", "/done.html"])
def test_html_gets_the_chat_tag_once(injecting: str, path: str) -> None:
    headers, body = _get(injecting + path)
    assert body.count(TAG) == 1 and body.endswith(TAG + "</body>")
    assert headers["content-security-policy"] == "script-src 'self'"


def test_other_content_is_untouched_and_the_loader_is_served(injecting: str) -> None:
    assert _get(injecting + "/search.json")[1] == '{"text": "</body>"}'
    headers, body = _get(injecting + "/chat/loader.js")
    assert body == "void 0;\n" and headers["content-type"].startswith("text/javascript")


@pytest.mark.parametrize(
    "path",
    ["/link.txt", "/link.html", "/../secret.txt", "/%2e%2e/secret.txt", "/chat/../../secret.txt", "/empty/"],
)
def test_paths_outside_the_site_and_listings_are_refused(injecting: str, path: str) -> None:
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(injecting + path, timeout=5)
    assert refused.value.code == 404
