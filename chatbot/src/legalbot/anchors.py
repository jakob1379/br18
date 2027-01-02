"""Heading anchor map for the Zensical docs site (CONTRACT §1) and the anchor store (§2).

The anchor map ties every heading of every source page to

* the exact text uploaded to WeKnora (front matter and BOM stripped), as a
  ``[start, end)`` span in Unicode code points - the unit WeKnora uses for
  ``source_locators``; and
* the URL fragment Zensical gives that heading, so a citation can deep-link to
  ``site_url + page_url + "#" + id``.

Heading ids are not re-implemented here. They are obtained by running
Python-Markdown with the *site's own* ``markdown_extensions`` (read from
``zensical.toml``) and reading ``md.toc_tokens``, which is exactly how Zensical
renders a page. A small line scanner (which skips fenced code) supplies the
offsets; the two lists are aligned in document order and cross-checked by level
and text. Finally every resulting ``page_url#id`` is validated against the
built ``site/search.json``; any miss raises :class:`AnchorMismatch`.

Limitations (reported as :class:`AnchorMismatch`, never silently mis-linked):
headings nested inside indented blocks (admonitions, tabs, lists) or raw HTML
are not seen by the scanner.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import importlib
import json
import os
import re
import sys
import tempfile
import tomllib
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NotRequired, TypedDict
from urllib.parse import quote

import markdown

SCHEMA_VERSION = 1


class AnchorMismatch(Exception):
    """Computed anchors disagree with the built site. ``misses`` lists every problem."""

    def __init__(self, misses: Sequence[str]) -> None:
        self.misses = list(misses)
        super().__init__(
            f"{len(self.misses)} anchor problem(s):\n" + "\n".join(f"  - {m}" for m in self.misses)
        )


class ConfigError(ValueError):
    """The Zensical configuration cannot be reproduced faithfully."""


#: ``[start, end)`` in code points of a page's ``text``.
Span = tuple[int, int]


class Section(TypedDict):
    """A heading section; ``id`` is ``""`` for the section addressed by the bare page URL."""

    id: str
    level: int
    title: str
    start: int
    end: int


class Act(TypedDict):
    """What a citation of a law text shows besides the section's ``title``."""

    short_title: str
    document_type: str
    number: str
    date: str
    status: NotRequired[str]


class Page(TypedDict):
    src: str
    page_url: str
    title: str
    upload_name: str
    text: str
    sha256: str
    sections: list[Section]
    act: NotRequired[Act]


class KnowledgeEntry(TypedDict):
    src: str
    sha256: str
    retired: NotRequired[bool]


# --------------------------------------------------------------------------- config


@dataclass(frozen=True)
class SiteConfig:
    """The subset of ``zensical.toml`` that determines URLs and heading ids."""

    site_url: str | None
    use_directory_urls: bool
    extensions: list[str]
    extension_configs: dict[str, dict[str, Any]]

    def new_markdown(self) -> markdown.Markdown:
        """A Python-Markdown instance configured like Zensical's page renderer."""
        return markdown.Markdown(extensions=self.extensions, extension_configs=self.extension_configs)


def load_site_config(config_path: str | os.PathLike[str]) -> SiteConfig:
    """Read ``zensical.toml`` and normalise ``markdown_extensions`` the way Zensical 0.1.7 does.

    Mirrors ``zensical.config._convert_markdown_extensions``: ``toc`` and ``tables``
    are always first, ``pymdownx.*`` keys may be nested, and ``pymdownx.superfences``
    is appended when missing. Omitting ``markdown_extensions`` makes Zensical fall back
    to defaults containing Python objects, which we refuse rather than guess.
    """
    with open(config_path, "rb") as fh:
        raw = tomllib.load(fh)
    project = raw.get("project", raw)
    if "markdown_extensions" not in project:
        raise ConfigError(
            f"{config_path}: declare [project.markdown_extensions] explicitly "
            "(including attr_list and toc) so heading ids are reproducible"
        )
    extensions, configs = _normalise_extensions(project["markdown_extensions"])
    _resolve_callables(configs)
    site_url = project.get("site_url") or None
    return SiteConfig(
        site_url=site_url,
        use_directory_urls=bool(project.get("use_directory_urls", True)),
        extensions=extensions,
        extension_configs=configs,
    )


def _normalise_extensions(value: Any) -> tuple[list[str], dict[str, dict[str, Any]]]:
    entries: list[tuple[str, Any]] = []
    if isinstance(value, dict):
        for name, conf in value.items():
            if name == "pymdownx" and isinstance(conf, dict):
                entries.extend(_hoist_pymdownx(conf))
            else:
                entries.append((name, conf))
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, str):
                entries.append((item, {}))
            elif isinstance(item, dict) and len(item) == 1:
                entries.extend(item.items())
            else:
                raise ConfigError(f"unsupported markdown_extensions entry: {item!r}")
    else:
        raise ConfigError("markdown_extensions must be a table or a list")

    extensions = ["toc", "tables"]
    configs: dict[str, dict[str, Any]] = {"toc": {}, "tables": {}}
    for name, conf in entries:
        if conf and not isinstance(conf, dict):
            raise ConfigError(f"configuration of {name} must be a table")
        if name not in extensions:
            extensions.append(name)
        configs[name] = dict(conf or {})
    if "pymdownx.superfences" not in extensions:
        extensions.append("pymdownx.superfences")
        configs["pymdownx.superfences"] = {}
    return extensions, configs


def _hoist_pymdownx(conf: dict[str, Any]) -> Iterator[tuple[str, Any]]:
    for ext, ext_conf in conf.items():
        if ext == "blocks" and isinstance(ext_conf, dict):
            for block, block_conf in ext_conf.items():
                yield f"pymdownx.blocks.{block}", block_conf
        else:
            yield f"pymdownx.{ext}", ext_conf


def _import_object(dotted: str) -> Any:
    module, _, attr = dotted.rpartition(".")
    return getattr(importlib.import_module(module), attr)


def _resolve_callables(configs: dict[str, dict[str, Any]]) -> None:
    """Resolve the TOML spellings of callables that influence heading ids or fences."""
    toc = configs["toc"]
    # ``toc_depth`` only filters ``md.toc_tokens``; every heading still gets its id (and a
    # search.json section), so it is dropped to keep tokens and headings aligned.
    toc.pop("toc_depth", None)
    if isinstance(toc.get("slugify"), dict):
        spec = toc["slugify"]
        toc["slugify"] = _import_object(spec.get("object", "pymdownx.slugs.slugify"))(**spec.get("kwds", {}))
    for fence in configs.get("pymdownx.superfences", {}).get("custom_fences", []):
        fmt = fence.get("format")
        if isinstance(fmt, str):
            fence["format"] = _import_object(fmt)
        elif isinstance(fmt, dict):
            obj = fmt.get("object", "pymdownx.superfences.fence_code_format")
            fence["format"] = _import_object(obj)(**fmt.get("kwds", {}))
        validator = fence.get("validator")
        if isinstance(validator, str):
            fence["validator"] = _import_object(validator)


# --------------------------------------------------------------------------- source text

# MkDocs' front-matter rule (YAML between --- fences at the very start).
_FRONT_MATTER_RE = re.compile(r"\A-{3}[ \t]*\r?\n(?:.*?\r?\n)?(?:-{3}|\.{3})[ \t]*(?:\r?\n|\Z)", re.DOTALL)


def upload_text(raw: bytes) -> str:
    """The exact text uploaded to WeKnora: UTF-8, BOM and YAML front matter removed.

    Line endings are normalised to ``\n`` as WeKnora does before chunking
    (``chunker.NormalizeLineEndings``), so section offsets and WeKnora's
    ``start_at``/``source_locators`` count the same code points.
    """
    text = raw.decode("utf-8").removeprefix("\ufeff")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return _FRONT_MATTER_RE.sub("", text, count=1)


# --------------------------------------------------------------------------- heading scanner


@dataclass(frozen=True)
class ScannedHeading:
    offset: int  # code-point offset of the heading line start in the uploaded text
    level: int
    raw: str  # heading text as written (attr_list and closing hashes included)


# Python-Markdown's HashHeaderProcessor accepts "#title" without a space.
_ATX_RE = re.compile(r"^(#{1,6})(.*?)#*[ \t]*$")
_SETEXT_UNDERLINE_RE = re.compile(r"^(=+|-+)[ ]*$")
_FENCE_OPEN_RE = re.compile(r"^[ \t]*(`{3,}|~{3,})")


def _lines(text: str) -> list[tuple[int, str]]:
    """Split on ``\\n`` only, returning ``(offset, line-without-EOL)`` pairs."""
    out: list[tuple[int, str]] = []
    pos = 0
    for line in text.split("\n"):
        out.append((pos, line.removesuffix("\r")))
        pos += len(line) + 1
    return out


def scan_headings(text: str) -> list[ScannedHeading]:
    """ATX and setext headings outside fenced code, in document order."""
    lines = _lines(text)
    headings: list[ScannedHeading] = []
    fence: str | None = None
    prev_blank = True
    underline = -1  # index of the line underlining the last setext heading
    for i, (offset, line) in enumerate(lines):
        if i == underline:
            prev_blank = True  # the heading block ends with its underline
            continue
        if fence is not None:
            stripped = line.strip()
            if stripped.startswith(fence) and set(stripped) == {fence[0]}:
                fence = None
                prev_blank = True  # a closed fence ends the block, like a blank line
            continue
        if opened := _FENCE_OPEN_RE.match(line):
            fence = opened.group(1)
            prev_blank = False
            continue
        if atx := _ATX_RE.match(line):
            headings.append(ScannedHeading(offset, len(atx.group(1)), atx.group(2).strip()))
            prev_blank = True  # Python-Markdown starts a new block after a hash header
            continue
        if (
            prev_blank
            and line.strip()
            and not line.startswith(("    ", "\t"))
            and i + 1 < len(lines)
            and (marker := _SETEXT_UNDERLINE_RE.match(lines[i + 1][1]))
        ):
            headings.append(ScannedHeading(offset, 1 if marker.group(1)[0] == "=" else 2, line.strip()))
            underline = i + 1
        prev_blank = not line.strip()
    return headings


# --------------------------------------------------------------------------- ids via Python-Markdown


@dataclass(frozen=True)
class TocHeading:
    level: int
    id: str
    title: str  # plain text, HTML-unescaped


def toc_headings(md: markdown.Markdown, text: str) -> list[TocHeading]:
    """Render ``text`` and return its toc tokens flattened in document order."""
    md.reset()
    md.convert(text)

    def walk(tokens: list[dict[str, Any]]) -> Iterator[TocHeading]:
        for tok in tokens:
            yield TocHeading(int(tok["level"]), str(tok["id"]), html.unescape(str(tok["name"])))
            yield from walk(tok["children"])

    return list(walk(getattr(md, "toc_tokens", [])))


_ATTR_LIST_RE = re.compile(r"\{:?\s*[#.\w][^{}]*\}\s*$")
#: Inline images (toc names omit them), links (inline or reference; the text is kept) and
#: raw HTML tags.
_IMAGE_RE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])")
_LINK_RE = re.compile(r"\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])")
_TAG_RE = re.compile(r"</?[A-Za-z][^<>]*>")


def _comparable(heading_text: str) -> str:
    """Letters and digits only, case-folded: robust to inline markup and escaping."""
    text = _TAG_RE.sub("", _LINK_RE.sub(r"\1", _IMAGE_RE.sub("", heading_text)))
    return "".join(ch for ch in html.unescape(text).casefold() if ch.isalnum())


def _align(src: str, scanned: list[ScannedHeading], toc: list[TocHeading]) -> list[str]:
    """Return alignment problems (empty when every scanned heading matches its toc token)."""
    if len(scanned) != len(toc):
        return [
            (
                f"{src}: scanner found {len(scanned)} headings but Python-Markdown rendered {len(toc)} "
                "(headings inside indented blocks or raw HTML are unsupported)"
            )
        ]
    problems = []
    for s, t in zip(scanned, toc, strict=True):
        if s.level != t.level or _comparable(_ATTR_LIST_RE.sub("", s.raw)) != _comparable(t.title):
            problems.append(
                f"{src}: heading {s.raw!r} (h{s.level}) does not align with toc {t.title!r} (h{t.level})"
            )
    return problems


# --------------------------------------------------------------------------- pages


def page_url_for(src: str, use_directory_urls: bool) -> str:
    """Zensical's route URL for a source path (``crates/zensical/src/structure/page.rs``)."""
    parent, _, name = src.rpartition("/")
    stem = name.rsplit(".", 1)[0]
    prefix = f"{parent}/" if parent else ""
    if stem in ("index", "README"):
        url = prefix if use_directory_urls else f"{prefix}index.html"
    else:
        url = f"{prefix}{stem}/" if use_directory_urls else f"{prefix}{stem}.html"
    return quote(url, safe="/")


def _build_sections(
    text: str, scanned: list[ScannedHeading], toc: list[TocHeading], title: str
) -> list[Section]:
    """Contiguous sections covering the whole text, mirroring Zensical's search sections.

    The first section is addressed by the bare page URL (``id == ""``): it is the H1
    when the page starts with one, otherwise an implicit preface (as in
    ``plugin/search/parser.rs``) and every heading keeps its own id.
    """
    bounds = [s.offset for s in scanned] + [len(text)]
    sections: list[Section] = [
        Section(id=t.id, level=t.level, title=t.title, start=bounds[i], end=bounds[i + 1])
        for i, t in enumerate(toc)
    ]
    h1_first = bool(sections) and sections[0]["level"] == 1 and not text[: sections[0]["start"]].strip()
    if h1_first:
        sections[0]["id"] = ""
        sections[0]["start"] = 0
    else:
        sections.insert(0, Section(id="", level=1, title=title, start=0, end=bounds[0]))
    return sections


def _location(page_url: str, section_id: str) -> str:
    return f"{page_url}#{section_id}" if section_id else page_url


def _search_index(site_dir: Path) -> tuple[set[str], dict[str, str]]:
    """``search.json`` locations, and the page title per bare page URL."""
    with open(site_dir / "search.json", encoding="utf-8") as fh:
        items = json.load(fh)["items"]
    locations = {item["location"] for item in items}
    titles = {item["location"]: html.unescape(item["title"]) for item in items if "#" not in item["location"]}
    return locations, titles


def _source_files(docs_dir: Path) -> list[str]:
    return sorted(
        p.relative_to(docs_dir).as_posix()
        for p in docs_dir.rglob("*.md")
        if not any(part.startswith(".") for part in p.relative_to(docs_dir).parts)
    )


def build_page(
    src: str,
    raw: bytes,
    config: SiteConfig,
    md: markdown.Markdown,
    titles: Mapping[str, str],
) -> tuple[Page, list[str]]:
    """Build one page entry; returns it with any alignment problems."""
    text = upload_text(raw)
    page_url = page_url_for(src, config.use_directory_urls)
    scanned = scan_headings(text)
    toc = toc_headings(md, text)
    problems = _align(src, scanned, toc)
    title = titles.get(page_url) or (toc[0].title if toc else src)
    sections = [] if problems else _build_sections(text, scanned, toc, title)
    page = Page(
        src=src,
        page_url=page_url,
        title=title,
        upload_name=src,
        text=text,
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        sections=sections,
    )
    return page, problems


def _validate(page: Page, locations: set[str]) -> list[str]:
    url = page["page_url"]
    produced = {_location(url, s["id"]) for s in page["sections"]}
    misses = [f"{page['src']}: {loc!r} not in search.json" for loc in sorted(produced - locations)]
    expected = {loc for loc in locations if loc.split("#", 1)[0] == url}
    misses += [
        f"{page['src']}: search.json has {loc!r} but no heading maps to it"
        for loc in sorted(expected - produced)
    ]
    return misses


def build_anchor_map(
    docs_dir: str | os.PathLike[str],
    site_dir: str | os.PathLike[str],
    site_url: str | None,
    config_path: str | os.PathLike[str],
) -> dict[str, Any]:
    """Build and validate the anchor map (CONTRACT §1). ``site_url=None`` uses the config's."""
    config = load_site_config(config_path)
    resolved_url = site_url or config.site_url
    if not resolved_url:
        raise ConfigError("site_url is required (argument or zensical.toml)")
    docs = Path(docs_dir)
    locations, titles = _search_index(Path(site_dir))
    md = config.new_markdown()

    pages: list[Page] = []
    misses: list[str] = []
    for src in _source_files(docs):
        page, problems = build_page(src, (docs / src).read_bytes(), config, md, titles)
        misses += problems or _validate(page, locations)
        pages.append(page)
    if misses:
        raise AnchorMismatch(misses)
    return {
        "version": SCHEMA_VERSION,
        "site_url": _with_slash(resolved_url),
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "pages": pages,
    }


# --------------------------------------------------------------------------- runtime helpers


def section_for_offset(page: Page, offset: int) -> Section | None:
    """The section containing code-point ``offset`` (end of text maps to the last section)."""
    text_len = len(page["text"])
    if offset == text_len and page["sections"]:
        offset = max(text_len - 1, 0)
    return next((s for s in page["sections"] if s["start"] <= offset < s["end"]), None)


def section_for_span(page: Page, start: int, end: int) -> Section | None:
    """The section with the largest overlap with ``[start, end)``; ties go to the earliest.

    A span with no overlap at all (e.g. empty) falls back to :func:`section_for_offset`.
    """
    best: Section | None = None
    best_overlap = 0
    for section in page["sections"]:
        overlap = min(end, section["end"]) - max(start, section["start"])
        if overlap > best_overlap:
            best, best_overlap = section, overlap
    return best if best is not None else section_for_offset(page, start)


# --------------------------------------------------------------------------- section hierarchy

#: A partially covered first or last section holding less than this share of a span is a
#: ``chunk_overlap`` tail (or a lead-in to the next clause), not what the chunk is about.
EDGE_TAIL_FRACTION = 0.2
#: Index of the section addressed by the bare page URL (``_build_sections`` puts it first).
_ROOT = 0


def section_parents(page: Page) -> list[int | None]:
    """Index of each section's parent in the heading hierarchy (``None`` at the top).

    Derived from heading levels only, so it needs no schema change: a section's parent is
    the nearest preceding section of a lower level. On a page that starts with its H1
    the bare-URL section (index 0) is therefore the parent of every ``##`` clause.
    """
    parents: list[int | None] = []
    stack: list[int] = []
    for index, section in enumerate(page["sections"]):
        while stack and page["sections"][stack[-1]]["level"] >= section["level"]:
            stack.pop()
        parents.append(stack[-1] if stack else None)
        stack.append(index)
    return parents


def section_extent(page: Page, section: Section) -> Span:
    """``[start, end)`` of ``section`` together with all of its subsections."""
    sections = page["sections"]
    last = sections.index(section)
    while last + 1 < len(sections) and sections[last + 1]["level"] > section["level"]:
        last += 1
    return section["start"], sections[last]["end"]


def merge_spans(spans: Iterable[Span]) -> list[Span]:
    """Sorted, non-overlapping union of ``spans``; empty spans are dropped."""
    merged: list[Span] = []
    for start, end in sorted(span for span in spans if span[1] > span[0]):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def section_overlaps(page: Page, spans: Iterable[Span]) -> list[tuple[int, int]]:
    """``(section index, code points of spans inside it)`` for every section touched, in order.

    Overlapping spans are counted once.
    """
    union = merge_spans(spans)
    out = []
    for index, section in enumerate(page["sections"]):
        overlap = sum(max(0, min(end, section["end"]) - max(start, section["start"])) for start, end in union)
        if overlap > 0:
            out.append((index, overlap))
    return out


def section_for_spans(page: Page, spans: Iterable[Span]) -> Section | None:
    """The section a chunk occupying ``spans`` should link to; ``None`` if it touches none.

    1. A first or last touched section that the spans cover only partially and that holds
       less than :data:`EDGE_TAIL_FRACTION` of them is dropped (``chunk_overlap`` tail).
    2. One section left: that section. Several: their lowest common ancestor in the
       heading hierarchy (:func:`section_parents`), so a chunk holding ``## § 3`` with
       § 3.1 and § 3.2 links to § 3, and the ``## § 2`` heading followed by § 2.1 links
       to § 2.
    3. The page root (index 0, the bare page URL) is never reached by climbing: when the
       common ancestor would be the root, only the top-level clause family with the most
       overlap (ties: earliest) is kept and step 2 is applied inside it. A family with a
       single section left is simply the max-overlap section; the root is chosen only
       when its own text dominates.
    """
    sections = page["sections"]
    overlaps = section_overlaps(page, spans)
    if not overlaps:
        return None
    total = sum(overlap for _, overlap in overlaps)
    kept = list(overlaps)
    for edge in (overlaps[0], overlaps[-1]):
        index, overlap = edge
        partial = overlap < sections[index]["end"] - sections[index]["start"]
        if len(kept) > 1 and partial and overlap < EDGE_TAIL_FRACTION * total:
            kept.remove(edge)
    parents = section_parents(page)
    indices = [index for index, _ in kept]
    shared = _shared_ancestry(parents, indices)
    if shared and shared[0] != _ROOT:
        return sections[shared[0]]
    families: dict[int, int] = {}
    for index, overlap in kept:
        top = _top_level(parents, index)
        families[top] = families.get(top, 0) + overlap
    family = max(families, key=lambda top: (families[top], -top))
    members = [index for index in indices if _top_level(parents, index) == family]
    return sections[_shared_ancestry(parents, members)[0]]  # the family's top is shared


def _ancestry(parents: Sequence[int | None], index: int) -> list[int]:
    """``index`` followed by its ancestors, nearest first."""
    chain: list[int] = []
    current: int | None = index
    while current is not None:
        chain.append(current)
        current = parents[current]
    return chain


def _shared_ancestry(parents: Sequence[int | None], indices: Sequence[int]) -> list[int]:
    """Sections that are an ancestor-or-self of every one of ``indices``, deepest first."""
    shared = _ancestry(parents, indices[0])
    for index in indices[1:]:
        chain = set(_ancestry(parents, index))
        shared = [candidate for candidate in shared if candidate in chain]
    return shared


def common_holder(page: Page, sections: Sequence[Section]) -> Section:
    """The deepest section that holds every one of ``sections``; the page root when none does."""
    indices = [page["sections"].index(section) for section in sections]
    shared = _shared_ancestry(section_parents(page), indices)
    return page["sections"][shared[0] if shared else _ROOT]


def _top_level(parents: Sequence[int | None], index: int) -> int:
    """The top-level clause ``index`` belongs to (the page root is its own family)."""
    while (parent := parents[index]) is not None and parent != _ROOT:
        index = parent
    return index


def _collapse_whitespace(text: str) -> tuple[str, list[int]]:
    """Collapse whitespace runs to one space; map each output char to its source offset."""
    chars: list[str] = []
    origin: list[int] = []
    in_space = False
    for i, ch in enumerate(text):
        if ch.isspace():
            if not in_space:
                chars.append(" ")
                origin.append(i)
            in_space = True
        else:
            chars.append(ch)
            origin.append(i)
            in_space = False
    return "".join(chars), origin


def find_text(page: Page, snippet: str) -> int | None:
    """Code-point offset of ``snippet`` in the page text, ignoring whitespace differences."""
    spans = find_text_spans(page, snippet)
    return spans[0][0] if spans else None


def find_text_spans(page: Page, snippet: str) -> list[Span]:
    """Every non-overlapping ``[start, end)`` occurrence of ``snippet`` in the page text.

    Whitespace-insensitive like :func:`find_text`; the span runs from the first to the
    last non-blank character of the match, in code points of the page text.
    """
    needle, _ = _collapse_whitespace(snippet.strip())
    if not needle:
        return []
    haystack, origin = _collapse_whitespace(page["text"])
    spans: list[Span] = []
    found = haystack.find(needle)
    while found >= 0:
        spans.append((origin[found], origin[found + len(needle) - 1] + 1))
        found = haystack.find(needle, found + len(needle))
    return spans


# RFC 3986 fragment = *( pchar / "/" / "?" ); everything else is percent-encoded (UTF-8).
_FRAGMENT_SAFE = "-._~!$&'()*+,;=:@/?"


def deep_link(site_url: str, page_url: str, section_id: str) -> str:
    """Absolute URL of a section; non-ASCII (or unsafe) fragment characters are percent-encoded."""
    url = _with_slash(site_url) + page_url.lstrip("/")
    return f"{url}#{quote(section_id, safe=_FRAGMENT_SAFE)}" if section_id else url


def _with_slash(url: str) -> str:
    return url if url.endswith("/") else url + "/"


# --------------------------------------------------------------------------- anchor store (CONTRACT §2)


class AnchorStore:
    """``build/anchor_store.json``: knowledge ids → pages. Written by ingest, read by the BFF.

    Retired knowledge ids stay resolvable so citations in older conversations keep working.
    """

    def __init__(
        self,
        site_url: str,
        kb_id: str,
        knowledge: Mapping[str, KnowledgeEntry],
        pages: Mapping[str, Page],
    ) -> None:
        self.site_url = _with_slash(site_url)
        self.kb_id = kb_id
        self.knowledge: dict[str, KnowledgeEntry] = dict(knowledge)
        self.pages: dict[str, Page] = dict(pages)
        self._by_url = {page["page_url"]: page for page in self.pages.values()}

    @classmethod
    def load(cls, path: str | os.PathLike[str]) -> AnchorStore:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if data.get("version") != SCHEMA_VERSION:
            raise ValueError(f"{path}: unsupported anchor store version {data.get('version')!r}")
        missing = [k for k, v in data["knowledge"].items() if v["src"] not in data["pages"]]
        if missing:
            raise ValueError(f"{path}: knowledge ids without a page: {missing}")
        return cls(data["site_url"], data["kb_id"], data["knowledge"], data["pages"])

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": SCHEMA_VERSION,
            "site_url": self.site_url,
            "kb_id": self.kb_id,
            "knowledge": self.knowledge,
            "pages": self.pages,
        }

    def save(self, path: str | os.PathLike[str]) -> None:
        """Write atomically so a running BFF never reads a half-written store."""
        write_json_atomic(Path(path), self.to_dict())

    def page_for_knowledge(self, knowledge_id: str) -> Page | None:
        entry = self.knowledge.get(knowledge_id)
        return self.pages.get(entry["src"]) if entry else None

    def page_for_url(self, page_url: str) -> Page | None:
        """Look up a page by its URL, relative to ``site_url`` or absolute under it."""
        relative = page_url.removeprefix(self.site_url) if page_url.startswith(self.site_url) else page_url
        return self._by_url.get(relative.split("#", 1)[0])


def write_json_atomic(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


# --------------------------------------------------------------------------- CLI


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m legalbot.anchors", description=__doc__.splitlines()[0])
    parser.add_argument("--docs", required=True, help="Zensical docs_dir")
    parser.add_argument("--site", required=True, help="built site dir containing search.json")
    parser.add_argument("--config", required=True, help="zensical.toml")
    parser.add_argument("--out", required=True, help="anchor_map.json to write")
    parser.add_argument("--site-url", default=None, help="override site_url from the config")
    args = parser.parse_args(argv)
    try:
        anchor_map = build_anchor_map(args.docs, args.site, args.site_url, args.config)
    except (AnchorMismatch, ConfigError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    write_json_atomic(Path(args.out), anchor_map)
    sections = sum(len(p["sections"]) for p in anchor_map["pages"])
    print(f"wrote {args.out}: {len(anchor_map['pages'])} pages, {sections} sections")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
