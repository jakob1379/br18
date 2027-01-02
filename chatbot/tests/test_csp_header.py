"""Tests for scripts/csp_header.py (docs-site CSP generation for deploy/Caddyfile)."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest


def _load() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "scripts" / "csp_header.py"
    spec = importlib.util.spec_from_file_location("csp_header", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


csp = _load()


def _sha(text: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(text.encode()).digest()).decode() + "'"


def _site(tmp_path: Path, pages: dict[str, str], bundle: str = "") -> Path:
    for rel, html in pages.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(html, encoding="utf-8")
    if bundle:
        js = tmp_path / "assets" / "javascripts" / "bundle.min.js"
        js.parent.mkdir(parents=True, exist_ok=True)
        js.write_text(bundle, encoding="utf-8")
    return tmp_path


def test_hashes_distinct_inline_code_and_skips_data_and_external(tmp_path: Path) -> None:
    site = _site(
        tmp_path,
        {
            "index.html": '<script>a="&amp;<"</script><script src="x.js"></script>'
            '<script type="application/json">{"k":1}</script><style>p{}</style>',
            "p/index.html": '<script>a="&amp;<"</script><script>b()</script>',
        },
    )
    found = csp.collect(site)
    assert found.scripts == {'a="&amp;<"', "b()"}  # raw text, entities not decoded
    assert found.styles == {"p{}"}
    policy = csp.build_policy(found.scripts, found.styles, [])
    script_hashes = " ".join(sorted([_sha('a="&amp;<"'), _sha("b()")]))
    assert f"script-src 'self' {script_hashes};" in policy
    assert f"style-src 'self' {_sha('p{}')};" in policy
    for directive in (
        "default-src 'none'",
        "frame-ancestors 'none'",
        "connect-src 'self';",
        "frame-src 'self';",
        "object-src 'none'",
    ):
        assert directive in policy
    assert "unsafe-inline" not in policy and "unsafe-eval" not in policy


def test_bundle_injected_style_constant_is_hashed(tmp_path: Path) -> None:
    bundle = """var Mc='.m{content:"\\\\2014"}\\n.s{x:y}';a.appendChild(H("style",{},Mc.toString()));"""
    site = _site(tmp_path, {"index.html": "<p>x</p>"}, bundle)
    assert csp.collect(site).styles == {'.m{content:"\\2014"}\n.s{x:y}'}


@pytest.mark.parametrize(
    ("bundle", "message"),
    [
        ('a.appendChild(H("style",{},Zz.toString()));', "cannot resolve"),
        ('document.createElement("style")', "dynamically"),
        ("""var Q='\\u{1F600}';H("style",{},Q.toString())""", "unsupported escape"),
    ],
)
def test_unresolvable_bundle_styles_fail_closed(tmp_path: Path, bundle: str, message: str) -> None:
    site = _site(tmp_path, {"index.html": "<p>x</p>"}, bundle)
    with pytest.raises(csp.UnhashableInline, match=message):
        csp.collect(site)


@pytest.mark.parametrize("html", ['<a onclick="x()">x</a>', '<p style="color:red">x</p>'])
def test_inline_handlers_and_style_attributes_fail_closed(tmp_path: Path, html: str) -> None:
    with pytest.raises(csp.UnhashableInline):
        csp.collect(_site(tmp_path, {"index.html": html}))


def test_connect_src_accepts_only_https_and_loopback_origins() -> None:
    for origin in ("https://bff.example", "http://127.0.0.1:8787"):
        policy = csp.build_policy(set(), set(), [f"{origin}/"])
        for directive in ("script-src", "connect-src", "frame-src"):
            assert f"{directive} 'self' {origin};" in policy
    for bad in ("http://bff.example", "https://bff.example/api", "*"):
        with pytest.raises(ValueError):
            csp.build_policy(set(), set(), [bad])


def test_cli_writes_caddy_snippet(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    site = _site(tmp_path / "site", {"index.html": "<script>x()</script>"})
    out = tmp_path / "caddy" / "csp.caddy"
    assert csp.main(["--site", str(site), "--out", str(out)]) == 0
    line = out.read_text().splitlines()[1]
    assert line.startswith('header Content-Security-Policy "default-src') and _sha("x()") in line
    assert csp.main(["--site", str(tmp_path / "empty"), "--out", str(out)]) == 1
    assert "no HTML pages" in capsys.readouterr().err
