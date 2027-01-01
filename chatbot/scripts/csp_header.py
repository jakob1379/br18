"""Generate the docs site's Content-Security-Policy as a Caddyfile snippet.

Zensical pages carry a few small inline ``<script>`` blocks (theme bootstrap, palette, tab
restore) whose text varies with page depth, and the theme bundle injects one ``<style>`` (the
search dialog's CSS, a string constant) into a shadow root at runtime. Instead of allowing
``'unsafe-inline'`` this script hashes every distinct inline script/style found in the built
pages and every style constant the bundles inject, and emits::

    header Content-Security-Policy "default-src 'none'; script-src 'self' 'sha256-…' …"

``deploy/Caddyfile`` imports the snippet, so the policy always matches the deployed build.
Re-run it after every site build (a stale snippet blocks the changed scripts: fail closed).
Inline event handlers and ``style=`` attributes cannot be allowed by hash, so their presence
is an error rather than a reason to weaken the policy.

Usage::

    python scripts/csp_header.py --site docs-site/site --out build/caddy/csp.caddy \\
        [--connect-src https://bff.example]   # only if the BFF is on another origin

Plain ``http`` is accepted in ``--connect-src`` for loopback only (the local demo).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

__all__ = ["InlineCollector", "UnhashableInline", "build_policy", "bundle_styles", "collect", "main"]

_LOOPBACK = frozenset({"127.0.0.1", "localhost"})
_NON_EXECUTED_TYPES = frozenset({"application/json", "application/ld+json", "text/template"})
# Theme bundle: ``H("style",{},NAME.toString())`` appends <style>NAME</style> to a shadow root.
_STYLE_INJECTION = re.compile(r'\(\s*"style"\s*,\s*\{\}\s*,\s*([A-Za-z_$][\w$]*)\.toString\(\)\s*\)')
_CREATE_STYLE = re.compile(r"""createElement\(\s*["']style["']""")
_JS_ESCAPE = re.compile(r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", re.DOTALL)
_SIMPLE_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", "'": "'", '"': '"', "/": "/"}


class UnhashableInline(ValueError):
    """The site contains inline code that a hash-based CSP cannot allow."""


class InlineCollector(HTMLParser):
    """Collects inline ``<script>``/``<style>`` bodies and flags inline handlers/styles."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)  # hashes are over the raw element text
        self.scripts: set[str] = set()
        self.styles: set[str] = set()
        self.problems: list[str] = []
        self._capture: str | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        names = dict(attrs)
        for name, _ in attrs:
            if name.startswith("on") or name == "style":
                self.problems.append(f"<{tag} {name}=...>")
        if tag == "script" and "src" not in names and (names.get("type") or "") not in _NON_EXECUTED_TYPES:
            self._capture = "script"
        elif tag == "style":
            self._capture = "style"
        self._buffer = []

    def handle_data(self, data: str) -> None:
        if self._capture:
            self._buffer.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == self._capture:
            body = "".join(self._buffer)
            (self.scripts if tag == "script" else self.styles).add(body)
            self._capture = None


def _js_string(literal: str) -> str:
    """Runtime value of a JS string literal body; unknown escapes are an error, not a guess."""

    def unescape(match: re.Match[str]) -> str:
        esc = match.group(1)
        if esc[0] in "ux" and len(esc) > 1:
            return chr(int(esc[1:], 16))
        if esc in _SIMPLE_ESCAPES:
            return _SIMPLE_ESCAPES[esc]
        raise UnhashableInline(f"unsupported escape \\{esc} in a bundled style constant")

    return _JS_ESCAPE.sub(unescape, literal)


def bundle_styles(site_dir: Path) -> set[str]:
    """CSS text the theme's JavaScript bundles inject as ``<style>`` elements at runtime."""
    styles = set()
    for bundle in sorted(site_dir.glob("assets/javascripts/**/*.js")):
        source = bundle.read_text(encoding="utf-8")
        if _CREATE_STYLE.search(source):
            raise UnhashableInline(f"{bundle.name} creates <style> elements dynamically")
        for name in set(_STYLE_INJECTION.findall(source)):
            pattern = rf"""(?:var|let|const)\s+{re.escape(name)}\s*=\s*(['"])((?:(?!\1)[^\\]|\\.)*)\1"""
            match = re.search(pattern, source, re.DOTALL)
            if match is None:
                raise UnhashableInline(f"{bundle.name}: cannot resolve injected style constant {name}")
            styles.add(_js_string(match.group(2)))
    return styles


def _hash(body: str) -> str:
    return "'sha256-" + base64.b64encode(hashlib.sha256(body.encode()).digest()).decode() + "'"


def collect(site_dir: Path) -> InlineCollector:
    """Scan every built page; raise :class:`UnhashableInline` on handlers/style attributes."""
    collector = InlineCollector()
    pages = sorted(site_dir.rglob("*.html"))
    if not pages:
        raise FileNotFoundError(f"no HTML pages under {site_dir} (build the site first)")
    for page in pages:
        collector.feed(page.read_text(encoding="utf-8"))
        collector.close()
        collector.reset()
    if collector.problems:
        raise UnhashableInline(", ".join(sorted(set(collector.problems))))
    collector.styles |= bundle_styles(site_dir)
    return collector


def _origin(value: str) -> str:
    parts = urlsplit(value)
    secure = parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in _LOOPBACK)
    if not secure or not parts.hostname or parts.path not in ("", "/") or parts.query:
        raise ValueError(f"--connect-src {value!r} must be an https origin")
    return f"{parts.scheme}://{parts.netloc}"


def build_policy(scripts: set[str], styles: set[str], connect_src: list[str]) -> str:
    """The CSP for the docs site: same-origin everything, hashed inline code, no framing."""
    # The BFF also serves the chat window: its loader script and the page in its iframe.
    bff = sorted({_origin(o) for o in connect_src})
    script_src = " ".join(["'self'", *bff, *sorted(_hash(s) for s in scripts)])
    style_src = " ".join(["'self'", *sorted(_hash(s) for s in styles)])
    connect = " ".join(["'self'", *bff])
    return "; ".join(
        [
            "default-src 'none'",
            f"script-src {script_src}",
            f"style-src {style_src}",
            # Theme icons are CSS mask images with data: URIs.
            "img-src 'self' data:",
            "font-src 'self'",
            f"connect-src {connect}",
            f"frame-src {connect}",
            "worker-src 'self'",
            "manifest-src 'self'",
            "base-uri 'self'",
            "form-action 'none'",
            "frame-ancestors 'none'",
            "object-src 'none'",
            "upgrade-insecure-requests",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--site", type=Path, required=True, help="built Zensical site directory")
    parser.add_argument("--out", type=Path, required=True, help="Caddyfile snippet to write")
    parser.add_argument(
        "--connect-src",
        action="append",
        default=[],
        help="https origin of the BFF and its chat window, if not the site's own",
    )
    args = parser.parse_args(argv)
    try:
        found = collect(args.site)
        policy = build_policy(found.scripts, found.styles, args.connect_src)
    except (UnhashableInline, FileNotFoundError, ValueError) as exc:
        print(f"csp_header: {exc}", file=sys.stderr)
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        f"# Generated by scripts/csp_header.py from {args.site} - do not edit.\n"
        f'header Content-Security-Policy "{policy}"\n',
        encoding="utf-8",
    )
    print(f"wrote {args.out}: {len(found.scripts)} script hash(es), {len(found.styles)} style hash(es)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
