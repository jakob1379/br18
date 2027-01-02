"""Streaming rewrite of untrusted answer text for markdown renderers.

:class:`SafeMarkdown` rewrites the answer so the only links in it are citation deep links and
model links under ``DOCS_SITE_URL``, and never splits a link across frames. The OpenAI-compatible
façade uses its CommonMark subclass (:class:`legalbot.bff.openai_compat.CommonMarkSafe`).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, ClassVar, Final

__all__ = ["SafeMarkdown", "citation_link"]

_MAX_PENDING: Final = 2048

#: An inline link ``[text](url)`` with an optional ``"title"`` (without &<>"'): the subset of
#: markdown link syntax that is kept when ``url`` is allowed; every other ``](`` is broken up.
_LINK: Final = re.compile(r"""\[([^\]\n]+)\]\(([^)\s]+)(?:\s+"[^"&<>']*")?\)""")
#: Text that more input could still turn into a :data:`_LINK` match.
_LINK_PREFIX: Final = re.compile(r"""\[(?:[^\]\n]+(?:\](?:\((?:[^)\s]+(?:\s+(?:"[^"&<>']*"?)?)?)?)?)?)?\Z""")
_MARKER: Final = re.compile(r"\[(\d{1,4})\]")
_CONTROL: Final = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
_UNSAFE_URL: Final = re.compile(r"[\x00-\x20\x7f]")


def _link_target(url: str) -> str:
    """A URL that a ``[^)\\s]+`` link-target pattern reads in full."""
    return url.replace("(", "%28").replace(")", "%29")


def citation_link(n: int, url: str) -> str:
    """Inline citation ``［n］`` linked to its deep URL.

    Link text cannot contain ``]``, so ``[[n]](url)`` would not be a link; full-width
    brackets keep the familiar ``[n]`` look inside a working link.
    """
    return f"[\uff3b{n}\uff3d]({_link_target(url)})"


class SafeMarkdown:
    """Streaming rewrite of answer text for a markdown renderer.

    * ``[n]`` markers of announced citations become :func:`citation_link` links, also
      when ``(`` follows (the citation is never read as the label of a model link).
    * A model-written ``[text](url)`` stays a link only when ``url`` is under the docs
      site; otherwise only ``text`` is kept.
    * Every other ``](`` in model text is broken up (``] (``), including across frames,
      so an unmatched ``[`` can never pair with later text into a link. The only ``](``
      the renderer ever sees are those of the links written here.
    * A link written here never directly follows a ``!``, so it cannot become an image
      (``![x](url)``), which markdown renderers fetch without a click.
    * Text from an opening ``[`` is held back until it is known whether it starts a link
      (at most ``_MAX_PENDING`` characters), so no frame ends inside a link.
    """

    #: Characters broken away from a preceding ``]`` of model text (``](`` starts a link target).
    _AFTER_CLOSE: ClassVar[str] = "("

    def __init__(self, site_url: str) -> None:
        self._site_url = site_url
        self._citations: dict[int, str] = {}
        self._pending = ""
        self._last = ""

    def cite(self, citation: Mapping[str, Any]) -> None:
        n, url = citation.get("n"), citation.get("url")
        if isinstance(n, int) and isinstance(url, str) and self._allowed(url):
            self._citations[n] = url

    def feed(self, text: str) -> str:
        self._pending += text
        return self._drain(final=False)

    def flush(self) -> str:
        return self._drain(final=True)

    def _allowed(self, url: str) -> bool:
        return url.startswith(self._site_url) and not _UNSAFE_URL.search(url)

    def _drain(self, *, final: bool) -> str:
        out: list[str] = []
        while self._pending:
            start = self._pending.find("[")
            if start < 0:
                start = len(self._pending)
            if start:
                out.append(self._plain(self._pending[:start]))
                self._pending = self._pending[start:]
                continue
            consumed = self._bracket(out, final)
            if not consumed:
                break  # wait for the text that decides this bracket
            self._pending = self._pending[consumed:]
        return "".join(out)

    def _bracket(self, out: list[str], final: bool) -> int:
        """Handle the ``[`` at the start of the pending text; returns characters consumed."""
        text = self._pending
        marker = _MARKER.match(text)
        if marker and (url := self._citations.get(int(marker.group(1)))) is not None:
            # Wins over a model link: in ``[1](note)`` the citation keeps its link and
            # ``(note)`` stays plain text.
            out.append(self._raw(citation_link(int(marker.group(1)), url)))
            return marker.end()
        if link := _LINK.match(text):
            label, url = link.groups()
            out.append(self._raw(f"[{label}]({url})") if self._allowed(url) else self._plain(label))
            return link.end()
        if not final and len(text) <= _MAX_PENDING and _LINK_PREFIX.match(text):
            return 0
        out.append(self._plain("["))
        return 1

    def _escape(self, text: str) -> str:
        """Hook for renderer-specific escaping of everything emitted (none here)."""
        return text

    def _plain(self, text: str) -> str:
        text = _CONTROL.sub("", text)
        for char in self._AFTER_CLOSE:
            text = text.replace("]" + char, "] " + char)
        if text[:1] and text[0] in self._AFTER_CLOSE and self._last == "]":
            text = " " + text
        text = self._escape(text)
        self._last = text[-1:] or self._last
        return text

    def _raw(self, text: str) -> str:
        if self._last == "!":
            text = " " + text
        self._last = text[-1]
        return self._escape(text)
