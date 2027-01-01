"""Assert that a captured BFF response is a well-formed answer whose citations deep-link correctly.

Usage (from ``chatbot``)::

    python scripts/check_stream.py sse    RESPONSE --site-url http://localhost:8000/ --site-dir docs-site/site
    python scripts/check_stream.py openai RESPONSE --site-url http://localhost:8000/ --site-dir docs-site/site
    python scripts/check_stream.py sse    RESPONSE ... --expect s9-2 --expect a1-3

``sse`` checks a ``POST /api/chat`` event stream (CONTRACT §5): a ``meta`` event first, at least
one ``delta`` and one ``citation``, exactly one terminal ``done``, no ``error``, consistent
citation numbering. ``openai`` checks a non-streaming ``/v1/chat/completions`` body and its
"Sources" links. Both modes assert that no WeKnora citation markup leaks (``<kb``/``<web``, raw,
HTML-escaped or JSON-escaped), and that every citation URL starts with the docs site URL, names
a page that exists in the built site, and has a fragment that exists as an ``id=`` in that page.
``--expect FRAGMENT`` (repeatable) additionally requires a citation deep-linking to each fragment
(the golden questions in ``tests/golden.json``, run by ``scripts/eval_golden.py``).

Exit status 0 on success, 1 with a one-line reason on failure. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

__all__ = [
    "CheckFailed",
    "SiteIndex",
    "check_expected",
    "check_no_leaks",
    "check_openai",
    "check_sse",
    "parse_sse",
]

_LEAK_PATTERNS = re.compile(r"<\s*(kb|web)\b|&lt;\s*(kb|web)\b|\\u003c\s*(kb|web)\b", re.IGNORECASE)
_MARKER = re.compile(r"\[(\d+)\]")
_MD_LINK = re.compile(r"\]\((https?://[^)\s]+)\)")


class CheckFailed(AssertionError):
    """The response violates one of the asserted properties."""


@dataclass(frozen=True, slots=True)
class SseEvent:
    type: str
    data: dict[str, Any]


class _IdCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.ids.update(value for name, value in attrs if name == "id" and value)


class SiteIndex:
    """Resolves citation URLs against the built static site (``site_dir``)."""

    def __init__(self, site_url: str, site_dir: Path) -> None:
        self.site_url = site_url if site_url.endswith("/") else site_url + "/"
        self.site_dir = site_dir.resolve()
        self._ids: dict[Path, set[str]] = {}

    def check_url(self, url: str) -> None:
        """Raise :class:`CheckFailed` unless ``url`` deep-links to an existing page section."""
        if not url.startswith(self.site_url):
            raise CheckFailed(f"citation URL {url!r} is not under {self.site_url!r}")
        parts = urlsplit(url)
        if parts.query:
            raise CheckFailed(f"citation URL {url!r} carries a query string")
        page = self._page_file(unquote(url[len(self.site_url) :].split("#", 1)[0]))
        fragment = unquote(parts.fragment)
        if fragment and fragment not in self._page_ids(page):
            raise CheckFailed(f"fragment #{fragment} of {url!r} is not an id in {page}")

    def _page_file(self, relative: str) -> Path:
        candidate = (self.site_dir / relative).resolve()
        if not candidate.is_relative_to(self.site_dir):
            raise CheckFailed(f"citation path {relative!r} escapes the site directory")
        if relative == "" or relative.endswith("/"):
            candidate = candidate / "index.html"
        if not candidate.is_file():
            raise CheckFailed(f"cited page {relative!r} does not exist in the built site")
        return candidate

    def _page_ids(self, page: Path) -> set[str]:
        if page not in self._ids:
            collector = _IdCollector()
            collector.feed(page.read_text(encoding="utf-8"))
            self._ids[page] = collector.ids
        return self._ids[page]


def parse_sse(raw: str) -> list[SseEvent]:
    """Parse named SSE frames (``event:``/``data:`` lines, blank-line separated)."""
    events = []
    for block in raw.replace("\r\n", "\n").replace("\r", "\n").split("\n\n"):
        name, data_lines = "message", []
        for line in block.split("\n"):
            field, _, value = line.partition(":")
            value = value.removeprefix(" ")
            if field == "event":
                name = value
            elif field == "data":
                data_lines.append(value)
        if data_lines:
            try:
                payload = json.loads("\n".join(data_lines))
            except json.JSONDecodeError as exc:
                raise CheckFailed(f"{name} event carries invalid JSON: {exc}") from None
            if not isinstance(payload, dict):
                raise CheckFailed(f"{name} event data is not a JSON object")
            events.append(SseEvent(name, payload))
    return events


def check_no_leaks(raw: str) -> None:
    """No WeKnora citation tags in any form (raw, HTML-escaped or JSON-escaped)."""
    match = _LEAK_PATTERNS.search(raw)
    if match:
        raise CheckFailed(f"upstream citation markup leaked: {match.group(0)!r}")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise CheckFailed(message)


def check_sse(raw: str, site: SiteIndex, expect: Iterable[str] = ()) -> dict[str, int]:
    """Validate a ``/api/chat`` stream; returns event counts for reporting.

    ``expect`` lists anchor fragments the answer must cite (see :func:`check_expected`).
    """
    check_no_leaks(raw)
    events = parse_sse(raw)
    counts: dict[str, int] = {}
    for event in events:
        counts[event.type] = counts.get(event.type, 0) + 1
    _require(not counts.get("error"), f"stream contains an error event: {_first(events, 'error')}")
    _require(bool(events) and events[0].type == "meta", "first event is not meta")
    _require(bool(events[0].data.get("conversation")), "meta event has no conversation token")
    _require(counts.get("delta", 0) > 0, "no delta events")
    _require(counts.get("citation", 0) > 0, "no citation events")
    _require(
        counts.get("done") == 1 and events[-1].type == "done", "stream does not end with exactly one done"
    )

    streamed = {e.data["n"]: e.data for e in events if e.type == "citation"}
    _require(len(streamed) == counts["citation"], "a citation number was emitted twice")
    done = events[-1].data
    final = {c["n"]: c for c in done.get("citations", [])}
    _require(set(streamed) <= set(final), "done.citations is missing a streamed citation")
    _check_markers(str(done.get("answer", "")), set(final))
    for citation in final.values():
        site.check_url(citation["url"])
    check_expected([str(c["url"]) for c in final.values()], expect)
    return counts


def check_expected(urls: Iterable[str], expect: Iterable[str]) -> None:
    """Every fragment in ``expect`` is the fragment of at least one cited URL."""
    cited = {unquote(urlsplit(url).fragment) for url in urls}
    missing = [fragment for fragment in expect if fragment not in cited]
    _require(not missing, f"answer does not cite expected sections {missing} (cited: {sorted(cited)})")


def _check_markers(answer: str, numbers: set[int]) -> None:
    used = {int(n) for n in _MARKER.findall(answer)}
    _require(bool(used), "done.answer contains no [n] citation markers")
    _require(used <= numbers, f"answer cites unknown numbers {sorted(used - numbers)}")
    _require(numbers <= used, f"citations {sorted(numbers - used)} are never referenced in the answer")


def check_openai(raw: str, site: SiteIndex, expect: Iterable[str] = ()) -> dict[str, int]:
    """Validate a non-streaming ``/v1/chat/completions`` body and its Sources links."""
    check_no_leaks(raw)
    try:
        content = json.loads(raw)["choices"][0]["message"]["content"]
    except (json.JSONDecodeError, KeyError, IndexError, TypeError):
        raise CheckFailed("not an OpenAI chat.completion body") from None
    _require("**Sources**" in content, "answer has no Sources list")
    links = _MD_LINK.findall(content)
    _require(bool(links), "Sources list has no links")
    for url in links:
        site.check_url(url)
    check_expected(links, expect)
    return {"links": len(links)}


def _first(events: list[SseEvent], kind: str) -> dict[str, Any] | None:
    return next((e.data for e in events if e.type == kind), None)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("mode", choices=("sse", "openai"))
    parser.add_argument("response", type=Path, help="captured response body")
    parser.add_argument("--site-url", required=True, help="DOCS_SITE_URL the BFF was started with")
    parser.add_argument("--site-dir", required=True, type=Path, help="built Zensical site directory")
    parser.add_argument(
        "--expect", action="append", default=[], metavar="FRAGMENT", help="anchor the answer must cite"
    )
    args = parser.parse_args(argv)
    raw = args.response.read_text(encoding="utf-8")
    site = SiteIndex(args.site_url, args.site_dir)
    try:
        summary = (check_sse if args.mode == "sse" else check_openai)(raw, site, args.expect)
    except CheckFailed as exc:
        print(f"FAIL ({args.mode}): {exc}", file=sys.stderr)
        return 1
    print(f"OK ({args.mode}): " + ", ".join(f"{k}={v}" for k, v in sorted(summary.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
