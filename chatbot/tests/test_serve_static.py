"""Tests for scripts/serve_static.py, the demos' file server."""

from __future__ import annotations

import functools
import importlib.util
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


TAG = '<script src="http://127.0.0.1:8787/chat/legalbot.js" defer></script>'


@pytest.fixture
def injecting(tmp_path: Path) -> Iterator[str]:
    site = tmp_path / "site"
    (site / "dok").mkdir(parents=True)
    (site / "empty").mkdir()
    (tmp_path / "secret.txt").write_text("secret\n", encoding="utf-8")
    (site / "link.txt").symlink_to(tmp_path / "secret.txt")
    (site / "link.html").symlink_to(tmp_path / "secret.txt")
    (site / "dok" / "index.html").write_text("<body><p>\u00e6</p></body>", encoding="utf-8")
    (site / "done.html").write_text(f"<body>{TAG}</body>", encoding="utf-8")
    (site / "search.json").write_text('{"text": "</body>"}', encoding="utf-8")
    snippet = tmp_path / "csp.caddy"
    snippet.write_text(
        "header Content-Security-Policy \"script-src 'self'; upgrade-insecure-requests\"\n", encoding="utf-8"
    )
    handler = functools.partial(
        serve_static.Handler,
        directory=str(site),
        chat_tag=TAG,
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


def test_other_content_is_untouched(injecting: str) -> None:
    assert _get(injecting + "/search.json")[1] == '{"text": "</body>"}'


@pytest.mark.parametrize(
    "path",
    ["/link.txt", "/link.html", "/../secret.txt", "/%2e%2e/secret.txt", "/empty/"],
)
def test_paths_outside_the_site_and_listings_are_refused(injecting: str, path: str) -> None:
    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(injecting + path, timeout=5)
    assert refused.value.code == 404
