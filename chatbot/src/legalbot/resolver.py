"""Citation resolution and streaming rewrite (CONTRACT §4).

WeKnora's answer text carries inline tags ``<kb doc=".." chunk_id=".." kb_id=".." />``
(``internal/modelcontext/citations.go:219-238``; values HTML-escaped). This module

* finds those tags in a stream of answer deltas, holding back a tag that is split across
  deltas (:class:`TagScanner`);
* maps a chunk id to the Zensical page and heading section it came from
  (:class:`CitationResolver`), using refs harvested from the stream, a chunk fetch, and
  finally the anchor store's page data; and
* rewrites each tag to a stable ``[n]`` marker and announces ``n`` once with a
  ``citation`` event (:class:`CitationRewriter`).

Only URLs under the configured docs ``site_url`` are ever emitted.
"""

from __future__ import annotations

import html
import json
import logging
import math
import re
from collections.abc import Awaitable, Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final
from urllib.parse import urlsplit

from legalbot.anchors import (
    AnchorStore,
    Page,
    Section,
    Span,
    common_holder,
    deep_link,
    find_text_spans,
    merge_spans,
    section_extent,
    section_for_spans,
    section_overlaps,
)
from legalbot.sse import Event

__all__ = [
    "UNLINKED_MARKER",
    "Citation",
    "CitationResolver",
    "CitationRewriter",
    "FetchChunk",
    "Tag",
    "TagScanner",
    "claim_before",
    "excerpt",
    "parse_attributes",
    "plain_text",
]

log = logging.getLogger(__name__)

FetchChunk = Callable[[str], Awaitable[dict[str, Any] | None]]

#: Citation tag names WeKnora may leave in answer text. ``kb`` is resolved; ``web`` (web
#: search is off) and stray private ``ref`` handles are dropped.
_TAG_NAMES: Final = ("kb", "web", "ref")
#: Characters needed to classify ``<`` + longest tag name + one delimiter.
_LOOKAHEAD: Final = 1 + max(len(n) for n in _TAG_NAMES) + 1
#: A tag longer than this without its closing ``>`` is not a real citation tag.
MAX_TAG_CHARS: Final = 4096
#: Upper bound on chunk fetches per turn: model output decides which ids we look up.
MAX_FETCHES_PER_TURN: Final = 24
_MAX_LOCATORS: Final = 256
_QUOTE_CHARS: Final = 280
#: Shortest content worth searching for in a page (shorter text matches too much).
_MIN_MATCH_CHARS: Final = 12
#: Children considered when narrowing a ``parent_text`` record to the cited chunks.
_MAX_MEMBERS: Final = 16
_PARENT_CHUNK_TYPE: Final = "parent_text"
_CHUNK_ID_RE: Final = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$")
_ATTR_RE: Final = re.compile(
    r"""([A-Za-z_][\w:.-]*)\s*=\s*(?:\\"(.*?)\\"|"([^"]*)"|'([^']*)'|([^\s"'>/\\]+))""",
    re.DOTALL,
)
_UNSAFE_URL_CHARS: Final = re.compile(r"[\s<>\"'`\\\x00-\x1f\x7f]")
_HEADING_LINE_RE: Final = re.compile(r"^[ \t]{0,3}#{1,6}(?:[ \t].*)?$", re.MULTILINE)
_ATTR_LIST_RE: Final = re.compile(r"\{:?[ \t]*[#.][^{}\n]*\}")
#: ``!!! note "Title"`` / ``??? note`` openers (the title is kept).
_ADMONITION_RE: Final = re.compile(
    r"^[ \t]*(?:!!!|\?\?\?\+?)[ \t]*[\w-]+(?:[ \t]+[\w-]+)*(?:[ \t]+\"([^\"\n]*)\")?[ \t]*$",
    re.MULTILINE,
)
_FENCE_LINE_RE: Final = re.compile(r"^[ \t]*(?:`{3,}|~{3,})[^\n]*$", re.MULTILINE)
_TABLE_RULE_RE: Final = re.compile(r"^[ \t]*\|?(?:[ \t]*:?-{3,}:?[ \t]*\|)+[ \t]*:?-*:?[ \t]*$", re.MULTILINE)
_IMAGE_RE: Final = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])")
_LINK_TEXT_RE: Final = re.compile(r"\[([^\]]+)\](?:\([^)]*\)|\[[^\]]*\])")
_HTML_TAG_RE: Final = re.compile(r"</?[A-Za-z][^<>]*>")
#: Bullets and blockquote markers at line start (ordered-list numbers are kept).
_LINE_MARKER_RE: Final = re.compile(r"^[ \t]*(?:>[ \t]?)*(?:[-*+][ \t]+)?", re.MULTILINE)
_EMPHASIS_RE: Final = re.compile(r"(?<!\w)(\*{1,3}|_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)")
_WORD_RE: Final = re.compile(r"\w+")
#: Sentence ends and line breaks: a citation tag supports the sentence or line it ends.
#: The period of a Danish legal abbreviation ("stk. 2", "2. pkt. 1", "bl.a. EU") or ordinal
#: ("1. januar") ends no sentence.
_CLAIM_SPLIT_RE: Final = re.compile(
    r"(?:(?<=[.!?])|(?<=[.!?][\"”»«]))"
    r"(?i:(?<!\bstk\.)(?<!\bnr\.)(?<!\bjf\.)(?<!\bjfr\.)(?<!\blbk\.)(?<!\bbl\.a\.)(?<!\bf\.eks\.)"
    r"(?<!\bdvs\.)(?<!\bca\.)(?<!\bevt\.)(?<!\bvedr\.)(?<!\bhhv\.)(?<!\binkl\.)(?<!\bekskl\.)(?<!\bpr\.))"
    r"\s+(?![a-zæøå\s])"
    r"(?!(?<=(?i:pkt|art|afd)\.\s)\d)(?!(?<=(?i:kl)\.\s)\d)(?!(?<=(?i:kap)\.\s)(?:\d|[IVX]+\b))"
    r"|\n+"
)
#: Answer characters before a tag searched for its claim, and claim words compared.
_CLAIM_TAIL_CHARS: Final = 600
_CLAIM_WORDS: Final = 60
#: Weighted shared words (:func:`_claim_match`) that tie a claim to one section of the
#: cited chunk: about two clause-specific words, and a clear lead over the next section.
_MIN_RARE_WORDS: Final = 2
_CLAIM_MARGIN: Final = 1.25
#: One level of a provision's name with its numbers: "§ 4 a", "stk. 2", "nr. 1-5, 7 og 10-12".
#: An "i" after "§ 4" is the preposition; "2. pkt." and "2 uger" are no further numbers.
_NUMBER: Final = (
    r"(?<!\w)(?:\d+(?: ?[a-hj-zæøå]\b)?|[a-hj-zæøå]\b)"
    r"(?!\w|\.? ?(?:pkt|punktum|%)| (?:dag|uge|måned|år|time|arbejdsdag|hverdag|kr\b|procent))"
)
_LEVEL_RE: Final = re.compile(
    rf"(§§|§|\bstk\.|\bnr\.|\blitra\b) ?({_NUMBER}(?:(?:, | og | eller | til | ?[-–] ?|, og ){_NUMBER})*)",
    re.IGNORECASE,
)
_NUMBER_RE: Final = re.compile(_NUMBER, re.IGNORECASE)
_LEVELS: Final = {"§§": 0, "§": 0, "stk.": 1, "nr.": 2, "litra": 3}
#: "LBK nr. 349": the number of an act, not of a provision.
_ACT_NUMBER_RE: Final = re.compile(
    r"(?:\bbek|\blbk|lov|bekendtgørelse|cirkulære|vejledning) $", re.IGNORECASE
)
#: The closing "(§ 21, stk. 2)" of a sentence is its source; other provisions are what it is about.
_SOURCE_RE: Final = re.compile(r"\([^()]*\)[^\w()]*$")
#: The model's sentence on later amendments repeats ``act.status``, which no provision says.
_STATUS_RE: Final = re.compile(r"\bændret af \w+ senere\b", re.IGNORECASE)


# --------------------------------------------------------------------------- tag scanning


@dataclass(frozen=True, slots=True)
class Tag:
    """A complete citation tag: lower-cased name and decoded attributes."""

    name: str
    attrs: dict[str, str]


def parse_attributes(tag_text: str) -> dict[str, str]:
    """Attributes of one tag, robust to quoting style, order and escaping.

    Accepts ``a="v"``, ``a='v'``, unquoted ``a=v`` and the JSON-escaped ``a=\\"v\\"``
    form WeKnora preserves inside JSON strings. Values are HTML-unescaped; names are
    lower-cased and the first occurrence of a name wins.
    """
    attrs: dict[str, str] = {}
    for match in _ATTR_RE.finditer(tag_text):
        name = match.group(1).lower()
        if name in attrs:
            continue
        escaped, double, single, bare = match.group(2, 3, 4, 5)
        value = _json_unescape(escaped) if escaped is not None else (double or single or bare or "")
        attrs[name] = html.unescape(value)
    return attrs


def _json_unescape(value: str) -> str:
    try:
        decoded = json.loads(f'"{value}"')
    except ValueError:
        return value
    return decoded if isinstance(decoded, str) else value


def _named_tag(lower: str) -> str | None:
    """The citation tag name ``lower`` (starting with ``<``) opens, if any."""
    for name in _TAG_NAMES:
        prefix = "<" + name
        if lower.startswith(prefix) and len(lower) > len(prefix) and lower[len(prefix)] in " \t\r\n/>":
            return name
    return None


def _maybe_tag_prefix(lower: str) -> bool:
    """``lower`` (the whole remaining text) could still grow into a citation tag.

    True for ``"<"``, ``"<k"``, ``"<kb"``, ``"<WE"``... - a tag name needs one more
    character (whitespace, ``/`` or ``>``) before it is known not to be ``<kbd>``.
    """
    return any(("<" + n).startswith(lower) for n in _TAG_NAMES)


def _tag_end(text: str) -> int:
    """Index of the ``>`` closing the tag at ``text[0]``, skipping quoted values; -1 if absent."""
    i, n = 1, len(text)
    while i < n:
        ch = text[i]
        if ch == ">":
            return i
        if ch == "=":
            j = i + 1
            while j < n and text[j] in " \t\r\n\\":
                j += 1
            if j < n and text[j] in "\"'":
                close = text.find(text[j], j + 1)
                if close < 0:
                    return -1
                i = close + 1
                continue
        i += 1
    return -1


class TagScanner:
    """Split streamed text into plain text and complete :class:`Tag` objects.

    A trailing fragment that may still become a citation tag (``"<"``, ``"<kb"``,
    ``'<kb doc="x'``) is held back until the next :meth:`feed` or :meth:`flush`, so a
    partial tag never reaches the client.
    """

    def __init__(self) -> None:
        self._pending = ""
        self._discarding = False  # inside an overlong unterminated tag: drop to end of line

    def feed(self, chunk: str) -> list[str | Tag]:
        data, self._pending = self._pending + chunk, ""
        if self._discarding:
            newline = data.find("\n")
            if newline < 0:
                return []
            data, self._discarding = data[newline:], False
        out: list[str | Tag] = []
        text: list[str] = []
        i = 0
        while (j := data.find("<", i)) >= 0:
            text.append(data[i:j])
            rest = data[j:]
            lower = rest[:_LOOKAHEAD].lower()
            name = _named_tag(lower)
            if name is None:
                if _maybe_tag_prefix(lower):
                    self._pending = rest
                    i = len(data)
                    break
                text.append("<")
                i = j + 1
                continue
            end = _tag_end(rest)
            if end < 0:
                if len(rest) <= MAX_TAG_CHARS:
                    self._pending = rest
                    i = len(data)
                    break
                # Not a real tag, but its attributes may carry internal ids: drop it up
                # to the end of the line rather than re-emitting them as text.
                newline = rest.find("\n")
                if newline < 0:
                    self._discarding = True
                    i = len(data)
                    break
                i = j + newline
                continue
            _push_text(out, text)
            out.append(Tag(name, parse_attributes(rest[: end + 1])))
            i = j + end + 1
        text.append(data[i:])
        _push_text(out, text)
        return out

    def flush(self) -> list[str | Tag]:
        """End of stream: a bare prefix such as ``"<"`` is literal; an unfinished tag is dropped."""
        pending, self._pending = self._pending, ""
        self._discarding = False
        lower = pending.lower()
        if lower and _maybe_tag_prefix(lower) and lower[1:] not in _TAG_NAMES:
            return [pending]
        return []


def _push_text(out: list[str | Tag], parts: list[str]) -> None:
    joined = "".join(parts)
    parts.clear()
    if joined:
        out.append(joined)


# --------------------------------------------------------------------------- resolution


@dataclass(frozen=True, slots=True)
class Citation:
    """A resolved citation. Only :meth:`public` fields may leave the BFF."""

    n: int
    url: str
    page_title: str
    section_title: str
    section_id: str
    quote: str
    status: str
    knowledge_id: str
    chunk_id: str

    def public(self) -> dict[str, Any]:
        return {
            "n": self.n,
            "url": self.url,
            "page_title": self.page_title,
            "section_title": self.section_title,
            "quote": self.quote,
            "status": self.status,
        }


def _ref_chunk_id(ref: Mapping[str, Any]) -> str | None:
    """``SearchResult.id`` or the ``chunk_id`` of an agent ``search_results`` row."""
    value = ref.get("id") if isinstance(ref.get("id"), str) else ref.get("chunk_id")
    return value if isinstance(value, str) and value else None


def _sub_chunk_ids(record: Mapping[str, Any]) -> list[str]:
    raw = record.get("sub_chunk_id")
    return [s for s in raw if isinstance(s, str) and s] if isinstance(raw, list) else []


def _text_locators(record: Mapping[str, Any]) -> list[Span]:
    """Merged ``[start, end)`` spans of the record's ``type == "text"`` source locators.

    WeKnora omits ``start`` when it is 0 (``omitempty``).
    """
    locators = record.get("source_locators")
    if not isinstance(locators, list):
        return []
    spans = []
    for loc in locators[:_MAX_LOCATORS]:
        if not isinstance(loc, dict) or loc.get("type") != "text":
            continue
        start, end = loc.get("start", 0), loc.get("end")
        if isinstance(start, int) and isinstance(end, int) and 0 <= start < end:
            spans.append((start, end))
    return merge_spans(spans)


def _normalised(text: str) -> str:
    return " ".join(text.split())


def _offsets(page: Page, record: Mapping[str, Any]) -> Span | None:
    """``[start_at, end_at)`` when it is a non-empty span of the page text."""
    start, end = record.get("start_at"), record.get("end_at")
    if isinstance(start, int) and isinstance(end, int) and 0 <= start < end <= len(page["text"]):
        return start, end
    return None


def _verified_offsets(page: Page, record: Mapping[str, Any]) -> Span | None:
    """:func:`_offsets` when that slice of the page text is the record's content.

    The slice may also be *contained in* the content: a search result expanded to its
    parent chunk (``merge.go`` parent-child resolve) keeps the child's offsets, which
    then still pin down the child.
    """
    span, content = _offsets(page, record), record.get("content")
    if span is None or not isinstance(content, str):
        return None
    span_text, body = _normalised(page["text"][span[0] : span[1]]), _normalised(content)
    if span_text == body or (len(span_text) >= _MIN_MATCH_CHARS and span_text in body):
        return span
    return None


def _length(spans: Iterable[Span]) -> int:
    return sum(end - start for start, end in spans)


def _intersect(spans: Iterable[Span], window: Span) -> list[Span]:
    low, high = window
    return [(max(s, low), min(e, high)) for s, e in spans if min(e, high) > max(s, low)]


def record_spans(page: Page, record: Mapping[str, Any]) -> tuple[list[Span], bool]:
    """Where in ``page`` the chunk text of ``record`` sits, and whether that is exact.

    1. ``start_at``/``end_at`` verified against the content (:func:`_verified_offsets`):
       exact.
    2. Text ``source_locators`` cover whole paragraphs, so they are intersected with the
       occurrence of the content they overlap most; exact when that occurrence lies
       entirely inside them (the content is the chunk, not an expanded parent).
    3. Without content to check them against, ``start_at``/``end_at`` as given.
    4. The first occurrence of the content: inexact, as the content may be a parent
       expansion that only *contains* the cited chunk.

    Locators that miss the content's only occurrence are stale (another text version),
    so that occurrence wins. ``([], False)`` when nothing locates the record.
    """
    if (span := _verified_offsets(page, record)) is not None:
        return [span], True
    content = record.get("content")
    if not content and not _text_locators(record) and (span := _offsets(page, record)):
        return [span], False
    hits = (
        find_text_spans(page, content)
        if isinstance(content, str) and len(content.strip()) >= _MIN_MATCH_CHARS
        else []
    )
    locators = _text_locators(record)
    if not locators:
        return hits[:1], False
    best: list[Span] = []
    exact = False
    for hit in hits:
        clipped = _intersect(locators, hit)
        if _length(clipped) > _length(best):
            best, exact = clipped, _length(clipped) == hit[1] - hit[0]
    if best:
        return best, exact
    return (hits, False) if len(hits) == 1 else (locators, False)


@dataclass(frozen=True, slots=True)
class _Target:
    """Where a record's knowledge is published.

    ``page`` is ``None`` when the text is unknown, so only ``url`` (a page URL, no
    fragment) can be linked. ``trusted`` says whether the record's offsets and locators
    count code points of ``page["text"]``; otherwise the record describes another
    version of the page and is only located by its content.
    """

    url: str
    title: str
    page: Page | None
    trusted: bool


@dataclass(frozen=True, slots=True)
class _Location:
    """A record, where it is published, and the spans of the cited chunk in that page."""

    record: Mapping[str, Any]
    target: _Target
    spans: list[Span]
    exact: bool


def _unique_content_spans(page: Page, record: Mapping[str, Any]) -> list[Span]:
    """The content's occurrence in ``page`` when there is exactly one."""
    content = record.get("content")
    if not isinstance(content, str) or len(content.strip()) < _MIN_MATCH_CHARS:
        return []
    hits = find_text_spans(page, content)
    return hits if len(hits) == 1 else []


# --------------------------------------------------------------------------- claims


@dataclass(frozen=True, slots=True)
class _ClaimMatch:
    """The section of a cited chunk that holds the claim, and their longest shared run."""

    section: Section
    words: tuple[str, ...]


def _words(text: str) -> list[str]:
    return [m.group().casefold() for m in _WORD_RE.finditer(text)]


def _longest_run(claim: Sequence[str], words: Sequence[str]) -> tuple[str, ...]:
    """The longest run of consecutive words that ``claim`` and ``words`` share."""
    best, best_end = 0, 0
    previous = [0] * (len(claim) + 1)
    for j, word in enumerate(words, start=1):
        current = [0] * (len(claim) + 1)
        for i, token in enumerate(claim, start=1):
            if token == word:
                current[i] = previous[i - 1] + 1
                if current[i] > best:
                    best, best_end = current[i], j
        previous = current
    return tuple(words[best_end - best : best_end])


def section_weights(page: Page) -> dict[str, float]:
    """Inverse section frequency of each word of ``page``: rare words single out clauses."""
    sections = page["sections"]
    counts: dict[str, int] = {}
    for section in sections:
        for word in set(_words(page["text"][section["start"] : section["end"]])):
            counts[word] = counts.get(word, 0) + 1
    total = len(sections) + 1
    return {word: math.log(total / (count + 1)) for word, count in counts.items()}


def _claim_match(
    page: Page, spans: list[Span], claim: str, weights: Mapping[str, float]
) -> _ClaimMatch | None:
    """The section whose part of the chunk shares the most weighted words with ``claim``.

    Words are weighted by :func:`section_weights` (numbers count double: amounts, dates
    and clause numbers are what legal claims hinge on). ``None`` unless the best section
    scores as much as :data:`_MIN_RARE_WORDS` words found in a single section and
    :data:`_CLAIM_MARGIN` times the next section.
    """
    claim_words = _words(claim)[-_CLAIM_WORDS:]
    unique = set(claim_words)
    scores: list[tuple[float, int, list[str]]] = []
    for index, _ in section_overlaps(page, spans):
        section = page["sections"][index]
        words = [
            word
            for start, end in _intersect(spans, (section["start"], section["end"]))
            for word in _words(page["text"][start:end])
        ]
        score = sum(
            weights.get(word, 0.0) * (2 if word.isdigit() else 1) for word in unique.intersection(words)
        )
        scores.append((score, index, words))
    if not scores:
        return None
    scores.sort(key=lambda item: -item[0])
    best, index, words = scores[0]
    runner_up = scores[1][0] if len(scores) > 1 else 0.0
    rare = math.log((len(page["sections"]) + 1) / 2)  # weight of a single-section word
    if best < _MIN_RARE_WORDS * rare or best < _CLAIM_MARGIN * runner_up:
        return None
    return _ClaimMatch(page["sections"][index], _longest_run(claim_words, words))


#: A provision by its numbers: paragraph, subsection, number, letter ("" where not given).
_Name = tuple[str, str, str, str]


def provision_names(text: str) -> list[_Name]:
    """The provisions ``text`` names, the ends of a range only; those in its closing parenthesis if any.

    A "stk. 2" on its own belongs to the paragraph named before it.
    """
    text = " ".join(text.split())
    found: list[tuple[int, _Name]] = []
    path: list[str] = []
    end = -1
    for match in _LEVEL_RE.finditer(text):
        level = _LEVELS[match[1].casefold()]
        if (level and not path) or (level > 1 and _ACT_NUMBER_RE.search(text[: match.start()])):
            continue
        prefix = [*path, "", "", ""][:level]
        if level >= len(path) > 0 and text[end : match.start()] in (", ", " "):
            found.pop()  # "§ 3, stk. 1" is one name, not "§ 3" and "stk. 1"
        for number in _NUMBER_RE.findall(match[2]):
            path = [*prefix, number.replace(" ", "").casefold()]
            found.append((match.start(), _name(path)))
        end = match.end()
    source = _SOURCE_RE.search(text)
    closing = [name for start, name in found if source and start > source.start()]
    return closing or [name for _, name in found]


def _name(path: Sequence[str]) -> _Name:
    paragraph, subsection, number, letter = [*path, "", "", ""][:4]
    return paragraph, subsection, number, letter


def _named_section(page: Page, spans: list[Span], claim: str) -> Section | None:
    """The smallest provision that holds all that ``claim`` names, when the chunk is part of it.

    Names the page does not have are ignored. Names in different paragraphs have no common
    provision: then only those the chunk touches count, and ``None`` if that leaves several.
    """
    names = provision_names(claim)
    if not names:
        return None
    titled: dict[_Name, list[Section]] = {}
    for section in page["sections"]:
        if section["title"].startswith("§") and len(key := provision_names(section["title"])) == 1:
            titled.setdefault(key[0], []).append(section)

    def touched(section: Section) -> bool:
        return bool(_intersect(spans, section_extent(page, section)))

    sections = []
    for name in names:
        same = titled.get(name, [])
        if not same and name[1] == "1":  # § 5 with one subsection: "stk. 1" is not in its title
            same = titled.get((name[0], "", *name[2:]), [])
        if same:
            sections.append(next(filter(touched, same), same[0]))
    evident = [section for section in sections if touched(section)]
    if not evident:
        return None
    for group in (sections, evident):
        holder = common_holder(page, group)
        if holder["title"].startswith("§"):
            return holder
    return None


def claim_before(text: str) -> str:
    """The claim a citation tag that follows ``text`` supports: its last sentence or line."""
    pieces = [p for p in _CLAIM_SPLIT_RE.split(text[-_CLAIM_TAIL_CHARS:]) if _WORD_RE.search(p)]
    return pieces[-1].strip() if pieces else ""


# --------------------------------------------------------------------------- quotes


def _quote(page: Page, spans: list[Span], section: Section | None) -> str:
    """Page text of ``spans`` inside ``section`` (subsections included)."""
    if section is None:
        return ""
    return "\n".join(page["text"][s:e] for s, e in _intersect(spans, section_extent(page, section)))


def plain_text(markdown_text: str) -> str:
    """The reader-visible text of a Markdown excerpt, whitespace collapsed.

    Drops headings, ``{#id}`` attribute lists, admonition and fence markers, table rules,
    images, HTML tags, emphasis and code markers, bullets and blockquote markers; links
    keep their text and admonitions their title.
    """
    text = _ATTR_LIST_RE.sub("", _HEADING_LINE_RE.sub("", markdown_text))
    text = _ADMONITION_RE.sub(lambda m: f"{m.group(1)}: " if m.group(1) else "", text)
    text = _FENCE_LINE_RE.sub("", _TABLE_RULE_RE.sub("", text))
    text = " ".join(_LINE_MARKER_RE.sub("", text).split())  # inline markup may span lines
    text = _LINK_TEXT_RE.sub(r"\1", _IMAGE_RE.sub("", text))
    text = _EMPHASIS_RE.sub(r"\2", _HTML_TAG_RE.sub("", text))
    return " ".join(text.replace("`", "").replace("|", " ").split())


def excerpt(text: str, focus: Sequence[str] = (), limit: int = _QUOTE_CHARS) -> str:
    """At most ``limit`` characters of ``text``, cut at word boundaries, with ellipses.

    When the ``focus`` words (the claim the citation supports) occur, the excerpt starts
    at the sentence that holds them. A text that starts mid-sentence gets a leading
    ellipsis as well.
    """
    start, end = 0, len(text)
    if end > limit:
        found = re.search(r"\W+".join(map(re.escape, focus)), text, re.IGNORECASE) if focus else None
        if found:
            ends = [
                m.end()
                for m in _CLAIM_SPLIT_RE.finditer(text, max(0, found.start() - limit // 2))
                if m.end() <= found.start()
            ]
            start = ends[-1] if ends else max(0, found.start() - limit // 4)
            start = min(start, end - limit)
        end = start + limit
        if start > 0 and not text[start - 1].isspace():
            start = text.find(" ", start) + 1 or start
        if end < len(text) and not text[end].isspace() and " " in text[start:end]:
            end = text.rfind(" ", start, end)
    body = text[start:end].strip(" ,;")
    lead = "…" if start > 0 or text[:1].islower() else ""
    trail = "…" if end < len(text) else ""
    return f"{lead}{body}{trail}" if body else ""


class CitationResolver:
    """Map ``<kb chunk_id>`` values to deep links into the Zensical site.

    Refs come from ``references`` events (each event *replaces* the previous list, as
    agent mode re-emits the accumulated list), from agent ``tool_result`` search rows and
    from ``messages/load`` (both accumulated).

    Which record locates a chunk, most precise first:

    * the ref whose id is the chunk, when :func:`record_spans` places it exactly and it
      is not a merged group (``sub_chunk_id`` naming other chunks);
    * otherwise the chunk itself from ``fetch_chunk`` (exact ``start_at``/``end_at``);
    * otherwise that ref, or a ref listing the chunk in ``sub_chunk_id`` (the group).

    A ``parent_text`` record is narrowed to its children known from ``sub_chunk_id`` or
    from refs whose ``parent_chunk_id`` names it. A record of another version of the page
    (its knowledge's ``sha256`` differs from the page's) is located by its content only.

    The section is the provision the claim the tag follows names (:func:`_named_section`),
    else the one whose part of the chunk holds that claim (:func:`_claim_match`), else
    :func:`~legalbot.anchors.section_for_spans` decides;
    without spans the bare page URL is used. A knowledge id unknown to the store falls
    back to ``metadata.page_url``.

    Numbers are stable per URL (page + section): two citations of one section share
    ``n``.
    """

    def __init__(
        self,
        store: AnchorStore,
        site_url: str,
        *,
        max_fetches: int = MAX_FETCHES_PER_TURN,
    ) -> None:
        self._store = store
        self._site_url = site_url if site_url.endswith("/") else site_url + "/"
        self._site_netloc = urlsplit(self._site_url).netloc
        self._event_refs: dict[str, dict[str, Any]] = {}
        self._added_refs: dict[str, dict[str, Any]] = {}
        self._fetched: dict[str, dict[str, Any] | None] = {}
        self._fetch_budget = max_fetches
        self._locations: dict[str, _Location] = {}
        self._resolved: dict[tuple[str, tuple[str, ...]], Citation | None] = {}
        self._numbers: dict[str, int] = {}
        acts = (page.get("act", {}) for page in store.pages.values())
        self._statuses = {_normalised(s).rstrip(".").casefold() for act in acts if (s := act.get("status"))}
        self._weights: dict[str, dict[str, float]] = {}  # page sha256 -> section_weights

    def states_status(self, claim: str) -> bool:
        """Whether ``claim`` repeats an act's ``status``: page metadata, in no provision."""
        text = _normalised(claim).casefold()
        return bool(_STATUS_RE.search(text)) or any(status in text for status in self._statuses)

    # -- refs ------------------------------------------------------------------

    def set_references(self, refs: Iterable[Any]) -> None:
        """Replace the refs of earlier ``references`` events."""
        self._event_refs = self._index(refs)

    def add_refs(self, refs: Iterable[Any]) -> None:
        """Accumulate ``SearchResult`` dicts or agent ``search_results`` rows."""
        self._added_refs.update(self._index(refs))

    @staticmethod
    def _index(refs: Iterable[Any]) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for ref in refs:
            if (
                isinstance(ref, dict)
                and (chunk_id := _ref_chunk_id(ref))
                and isinstance(ref.get("knowledge_id"), str)
            ):
                out[chunk_id] = ref
        return out

    def _refs(self) -> Iterator[dict[str, Any]]:
        yield from self._event_refs.values()
        yield from self._added_refs.values()

    def _own(self, chunk_id: str) -> dict[str, Any] | None:
        """The ref whose id is ``chunk_id``."""
        return self._event_refs.get(chunk_id) or self._added_refs.get(chunk_id)

    def _group(self, chunk_id: str) -> dict[str, Any] | None:
        """A ref that lists ``chunk_id`` in its ``sub_chunk_id``."""
        return next((ref for ref in self._refs() if chunk_id in _sub_chunk_ids(ref)), None)

    async def _fetch(self, chunk_id: str, fetch_chunk: FetchChunk) -> dict[str, Any] | None:
        if chunk_id in self._fetched:
            return self._fetched[chunk_id]
        if self._fetch_budget <= 0:
            return None
        self._fetch_budget -= 1
        try:
            chunk = await fetch_chunk(chunk_id)
        except Exception:  # noqa: BLE001 - any upstream failure just leaves it unresolved
            log.warning("chunk fetch failed", extra={"event": "chunk_fetch_failed"})
            chunk = None
        record = chunk if isinstance(chunk, dict) and isinstance(chunk.get("knowledge_id"), str) else None
        self._fetched[chunk_id] = record
        return record

    # -- resolution ------------------------------------------------------------

    async def resolve(
        self, chunk_id: str, kb_doc_title: str, fetch_chunk: FetchChunk, claim: str = ""
    ) -> Citation | None:
        """Resolve ``chunk_id`` cited for ``claim`` (the answer text the tag follows).

        ``None`` when no allowed URL can be derived (yet: a later call may succeed once
        more refs are known). Results are cached per chunk and claim.
        """
        key = (chunk_id, tuple(_words(claim)[-_CLAIM_WORDS:]))
        if self._resolved.get(key) is not None:
            return self._resolved[key]
        if not _CHUNK_ID_RE.fullmatch(chunk_id):
            return None
        location = self._locations.get(chunk_id) or await self._locate(chunk_id, fetch_chunk)
        if location is None:
            return None
        self._locations[chunk_id] = location
        url, section, quote = self._link(location, claim)
        if not self._allowed(url):
            log.warning(
                "citation URL outside docs site dropped",
                extra={"event": "citation_url_rejected"},
            )
            self._resolved[key] = None
            return None
        page_title = location.target.title or kb_doc_title
        citation = Citation(
            n=self._number_for(url),
            url=url,
            page_title=page_title,
            section_title=section["title"] if section else page_title,
            section_id=section["id"] if section else "",
            quote=quote,
            status=page.get("act", {}).get("status", "") if (page := location.target.page) else "",
            knowledge_id=str(location.record.get("knowledge_id")),
            chunk_id=chunk_id,
        )
        self._resolved[key] = citation
        return citation

    async def _locate(self, chunk_id: str, fetch_chunk: FetchChunk) -> _Location | None:
        """The most precise location of ``chunk_id`` (see the class docstring)."""
        own = self._own(chunk_id)
        first = self._evaluate(own, chunk_id) if own is not None else None
        if first is not None and (first.exact or first.target.page is None):
            return await self._narrow_parent(first, fetch_chunk)
        fetched = await self._fetch(chunk_id, fetch_chunk)
        group = self._group(chunk_id) if own is None else None
        candidates = [
            location
            for record in (own, fetched, group)
            if record is not None and (location := self._evaluate(record, chunk_id)) is not None
        ]
        if not candidates:
            return None
        best = max(candidates, key=lambda c: (c.exact, bool(c.spans)))  # ties: earliest
        return await self._narrow_parent(best, fetch_chunk)

    def _evaluate(self, record: Mapping[str, Any], chunk_id: str) -> _Location | None:
        """Locate ``record``; exact only if it is ``chunk_id``'s own, unmerged record."""
        target = self._target(record)
        if target is None:
            return None
        if target.page is None:
            return _Location(record, target, [], False)
        spans, exact = self._spans(target, record)
        own = _ref_chunk_id(record) == chunk_id
        merged = record.get("chunk_type") != _PARENT_CHUNK_TYPE and any(
            s != chunk_id for s in _sub_chunk_ids(record)
        )
        return _Location(record, target, spans, exact and own and not merged)

    @staticmethod
    def _spans(target: _Target, record: Mapping[str, Any]) -> tuple[list[Span], bool]:
        if target.page is None:
            return [], False
        if target.trusted:
            return record_spans(target.page, record)
        return _unique_content_spans(target.page, record), False

    async def _narrow_parent(self, location: _Location, fetch_chunk: FetchChunk) -> _Location:
        """Replace a ``parent_text`` record's span by the spans of its known children."""
        record, page = location.record, location.target.page
        parent_id = _ref_chunk_id(record)
        if record.get("chunk_type") != _PARENT_CHUNK_TYPE or page is None or parent_id is None:
            return location
        children = dict.fromkeys(s for s in _sub_chunk_ids(record) if s != parent_id)
        for ref in self._refs():
            if ref.get("parent_chunk_id") == parent_id and (child_id := _ref_chunk_id(ref)):
                children[child_id] = None
        spans: list[Span] = []
        for child_id in list(children)[:_MAX_MEMBERS]:
            child = self._own(child_id) or await self._fetch(child_id, fetch_chunk)
            if child is not None and str(child.get("knowledge_id")) == str(record.get("knowledge_id")):
                spans += self._spans(location.target, child)[0]
        return _Location(record, location.target, merge_spans(spans), True) if spans else location

    def _target(self, record: Mapping[str, Any]) -> _Target | None:
        """The page a record belongs to: by knowledge id, else by ``metadata.page_url``.

        Offsets are trusted only when a ``sha256`` (the store's for the knowledge id, the
        upload metadata's otherwise) proves the record was cut from this page text.
        """
        knowledge_id = str(record.get("knowledge_id"))
        page = self._store.page_for_knowledge(knowledge_id)
        if page is not None:
            entry_sha = self._store.knowledge[knowledge_id]["sha256"]
            return _Target(
                deep_link(self._site_url, page["page_url"], ""),
                page["title"],
                page,
                entry_sha == page["sha256"],
            )
        metadata = record.get("metadata")
        page_url = metadata.get("page_url") if isinstance(metadata, dict) else None
        if not isinstance(metadata, dict) or not isinstance(page_url, str) or not page_url:
            return None
        page = self._store.page_for_url(page_url)
        if page is None:
            url = self._metadata_url(page_url)
            return _Target(url, str(record.get("knowledge_title") or ""), None, False) if url else None
        return _Target(
            deep_link(self._site_url, page["page_url"], ""),
            page["title"],
            page,
            metadata.get("sha256") == page["sha256"],
        )

    def _link(self, location: _Location, claim: str) -> tuple[str, Section | None, str]:
        """``(url, section, quote)`` for a location cited for ``claim``."""
        page = location.target.page
        fallback = plain_text(str(location.record.get("content") or ""))
        if page is None or not location.spans:
            return location.target.url, None, excerpt(fallback)
        weights = self._weights.get(page["sha256"])
        if weights is None:
            weights = self._weights[page["sha256"]] = section_weights(page)
        match = _claim_match(page, location.spans, claim, weights)
        section = match.section if match else section_for_spans(page, location.spans)
        named = _named_section(page, location.spans, claim)
        if named and (section is None or section["title"] != named["title"]):
            section = named
        if section is None:
            return location.target.url, None, excerpt(fallback)
        url = deep_link(self._site_url, page["page_url"], section["id"])
        quote = plain_text(_quote(page, location.spans, section))
        focus = match.words if match and len(match.words) > 1 else ()
        return url, section, excerpt(quote, focus)

    def _metadata_url(self, page_url: str) -> str | None:
        """Absolute URL for an upstream-supplied ``page_url`` (fragment dropped).

        Absolute values must already be under the site; relative ones must be a plain
        site-relative path (no scheme, no leading ``/``, no ``..`` segment).
        """
        page_url = page_url.split("#", 1)[0]
        if "://" in page_url:
            return page_url
        if page_url.startswith("/") or ":" in page_url or ".." in page_url.split("/"):
            return None
        return self._site_url + page_url

    def _allowed(self, url: str) -> bool:
        return (
            url.startswith(self._site_url)
            and urlsplit(url).netloc == self._site_netloc
            and not _UNSAFE_URL_CHARS.search(url)
        )

    def _number_for(self, url: str) -> int:
        if url not in self._numbers:
            self._numbers[url] = len(self._numbers) + 1
        return self._numbers[url]


# --------------------------------------------------------------------------- rewriting

#: Shown in the final answer where the model cited a source that could not be linked,
#: so the claim does not read as uncited.
UNLINKED_MARKER: Final = "[kilde ikke tilgængelig]"


@dataclass(slots=True)
class _Marker:
    chunk_id: str
    doc: str
    claim: str
    citation: Citation | None = None


class CitationRewriter:
    """Rewrite streamed answer deltas: ``<kb/>`` → ``[n]`` plus one ``citation`` event per ``n``.

    Each tag is resolved for the claim it follows (:func:`claim_before`). A tag whose
    chunk cannot be resolved yet is left out of the live stream but kept as a marker;
    :meth:`resolve_pending` (after more refs arrive) can still resolve it, and
    :attr:`answer` renders the authoritative final text, with :data:`UNLINKED_MARKER`
    for tags that never resolved. A tag on a sentence that only repeats the act's status gets
    no marker (:meth:`CitationResolver.states_status`). The first citation announced for ``n`` is the one
    :meth:`citations` reports. ``feed``/``flush`` are coroutines because resolution may
    fetch a chunk.
    """

    def __init__(self, resolver: CitationResolver, fetch_chunk: FetchChunk) -> None:
        self._resolver = resolver
        self._fetch = fetch_chunk
        self._scanner = TagScanner()
        self._segments: list[str | _Marker] = []
        self._announced: dict[int, Citation] = {}
        self._since_marker = ""  # answer text after the last tag
        self._claim = ""  # claim of the last tag (for adjacent tags)
        self._run: set[int] = set()  # markers since the last text: suppresses "[1][1]" and "[1] [1]"

    async def feed(self, delta: str) -> list[Event]:
        return await self._emit(self._scanner.feed(delta))

    async def flush(self) -> list[Event]:
        return await self._emit(self._scanner.flush())

    async def _emit(self, pieces: list[str | Tag]) -> list[Event]:
        events: list[Event] = []
        text: list[str] = []
        for piece in pieces:
            if isinstance(piece, str):
                self._segments.append(piece)
                text.append(piece)
                self._since_marker = (self._since_marker + piece)[-_CLAIM_TAIL_CHARS:]
                if piece.strip():
                    self._run.clear()
                continue
            chunk_id = piece.attrs.get("chunk_id", "")
            if piece.name != "kb" or not chunk_id:
                continue
            self._claim = claim_before(self._since_marker) or self._claim
            self._since_marker = ""
            if self._resolver.states_status(self._claim):
                continue
            marker = _Marker(chunk_id, piece.attrs.get("doc", ""), self._claim)
            self._segments.append(marker)
            citation = await self._resolve(marker)
            if citation is None or citation.n in self._run:
                continue
            if citation.n not in self._announced:
                _flush_delta(events, text)
                events.append(self._announce(citation))
            text.append(f"[{citation.n}]")
            self._run.add(citation.n)
        _flush_delta(events, text)
        return events

    async def _resolve(self, marker: _Marker) -> Citation | None:
        marker.citation = await self._resolver.resolve(marker.chunk_id, marker.doc, self._fetch, marker.claim)
        return marker.citation

    def _announce(self, citation: Citation) -> Event:
        self._announced[citation.n] = citation
        return Event("citation", citation.public())

    def _markers(self) -> Iterator[_Marker]:
        return (s for s in self._segments if isinstance(s, _Marker))

    @property
    def unresolved(self) -> list[str]:
        """Chunk ids of markers that have no citation yet."""
        return list(dict.fromkeys(m.chunk_id for m in self._markers() if m.citation is None))

    async def resolve_pending(self) -> list[Event]:
        """Retry unresolved markers (e.g. after ``messages/load`` refs were added)."""
        events: list[Event] = []
        for marker in self._markers():
            if marker.citation is not None:
                continue
            citation = await self._resolve(marker)
            if citation is not None and citation.n not in self._announced:
                events.append(self._announce(citation))
        return events

    @property
    def answer(self) -> str:
        """Final markdown: resolved markers as ``[n]``, unresolved ones as a notice."""
        out: list[str] = []
        run: set[str] = set()
        for segment in self._segments:
            if isinstance(segment, str):
                out.append(segment)
                if segment.strip():
                    run.clear()
                continue
            label = f"[{segment.citation.n}]" if segment.citation else UNLINKED_MARKER
            if label not in run:
                out.append(label)
                run.add(label)
        return "".join(out)

    def citations(self) -> list[dict[str, Any]]:
        """Public payloads of the citations in :attr:`answer`, as announced, by ``n``."""
        return [self._announced[n].public() for n in sorted(self._announced)]


def _flush_delta(events: list[Event], text: list[str]) -> None:
    joined = "".join(text)
    text.clear()
    if joined:
        events.append(Event("delta", {"text": joined}))
