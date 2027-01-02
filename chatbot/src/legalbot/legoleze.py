"""Anchor map (CONTRACT §1) for a list of law texts from a built legoleze site.

Usage::

    python -m legalbot.legoleze --build <legoleze/web/build> \\
        --corpus corpus/legoleze-200.tsv --out build/anchor_map.json

A law text lives in the snippet ``tekst/dok/<id>.md``, which the page ``docs/dok/<id>.md``
includes. Uploaded is an H1 with the act's short title, number and date, followed by the
snippet as plain text: headings keep their hashes, every other markup is removed. The ids
come from the snippet: headings (``{ #p1 }``), ``<span id="p1-stk2">`` for subsections,
numbers and letters, and footnotes (``fn:n1``).

Every section is checked against the built ``site/dok/<id>/index.html``: its id must exist
there, and the page text that follows the id must equal the section's text (letters and
digits compared). A text that fails is left out of the map and reported with its reason.

Text that follows a list of numbers without being part of it belongs to the provision that holds
the list. It is a second section with that provision's id.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import re
import sys
import tomllib
import unicodedata
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from legalbot.anchors import (
    SCHEMA_VERSION,
    Act,
    AnchorMismatch,
    ConfigError,
    Page,
    Section,
    page_url_for,
    write_json_atomic,
)
from legalbot.ingest import read_front_matter

#: Share of the corpus that may fail before the command exits non-zero.
MAX_FAILED = 0.02

# Private-use markers that carry an anchor through the cleaning, so its offset in the
# cleaned text is exact by construction.
_OPEN, _CLOSE = "\ue000", "\ue001"
_MARK_RE = re.compile(f"{_OPEN}(\\d+){_CLOSE}")

_HEADING_RE = re.compile(r"^(#{1,6}) (.*?)[ \t]*\{([^{}]*)\}[ \t]*$", re.MULTILINE)
_HEADING_ID_RE = re.compile(r"(?:^|\s)#([^\s}]+)")
_SPAN_RE = re.compile(r'<span\b[^>]*?\bid="([^"]+)"[^>]*>(.*?)</span>')
_BULLET_RE = re.compile(f"^[ \\t]*- (?={_OPEN}|<span\\b)")
_NOTE_RE = re.compile(r"^\[\^([^\]]+)\]:[ \t]*", re.MULTILINE)
_NOTE_REF_RE = re.compile(r"\[\^[^\]]+\]")
_NOTE_PLACE_RE = re.compile(r"^///Footnotes Go Here///$", re.MULTILINE)
_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)\s]*\)")
_TABLE_RE = re.compile(r"<table\b.*?</table>", re.DOTALL)
_SUP_RE = re.compile(r"<sup>([\d+\-−]+)</sup>")
_SUPERSCRIPT = str.maketrans("0123456789+-−", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻")
_TAG_RE = re.compile(r"</?[A-Za-z][^<>]*>")

_ACT_LINE_RE = re.compile(r"^(\S+ nr\. \S+) af (\d\d)/(\d\d)/(\d{4}) · ([^·\n]+?)(?: ·.*)?$", re.MULTILINE)
_WARNING_RE = re.compile(r'^(?:!!!|\?\?\?\+?) warning "(.+?)\.?"$', re.MULTILINE)
_AMENDED_RE = re.compile(r"Ændret af (.+)\. Teksten er som udstedt")
_AMENDING_ACT_RE = re.compile(r"\b(?:lov|bekendtgørelse) nr\. \d+ af \d+\.? \w+ \d{4}", re.IGNORECASE)
_PART_RE = re.compile(r"(stk|nr|lit)(\w+)")
_PART_WORD = {"stk": "stk. ", "nr": "nr. ", "lit": "litra "}
_STK_LABEL_RE = re.compile(r"»?Stk\.? (\d.*?)\.?")


@dataclass(frozen=True)
class _Anchor:
    id: str
    label: str
    level: int | None = None  # heading level; None for a span


# --------------------------------------------------------------------------- snippet -> text


def _table_text(match: re.Match[str]) -> str:
    table = re.sub(r"<br\s*/?>", " ", match[0])
    table = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", " | ", table)
    table = re.sub(r"<tr[^>]*>\s*<t[dh][^>]*>", "| ", table)
    return re.sub(r"</t[dh]>\s*</tr>", " |\n", table).replace("</caption>", "\n")


def _inline_text(source: str) -> str:
    """Snippet markup as plain text; the markers are left in place."""
    text = _NOTE_REF_RE.sub("", source)
    text = _LINK_RE.sub(r"\1", text)
    text = _TABLE_RE.sub(_table_text, text)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = _SUP_RE.sub(lambda m: m[1].translate(_SUPERSCRIPT), text)
    return html.unescape(_TAG_RE.sub("", text))


def _mark_anchors(snippet: str) -> tuple[str, list[_Anchor]]:
    """Replace every anchor in ``snippet`` by a marker; the anchors are numbered by marker."""
    if _OPEN in snippet or _CLOSE in snippet:
        raise AnchorMismatch(["the text holds a private-use character reserved for markers"])
    anchors: list[_Anchor] = []

    def mark(anchor: _Anchor) -> str:
        anchors.append(anchor)
        return f"{_OPEN}{len(anchors) - 1}{_CLOSE}"

    def heading(match: re.Match[str]) -> str:
        hashes, title, attributes = match.groups()
        line = f"{hashes} {title}"
        if not (found := _HEADING_ID_RE.search(attributes)):
            return line
        return mark(_Anchor(found[1], _inline_text(title).strip(), len(hashes))) + line

    def span(match: re.Match[str]) -> str:
        id, label = match.groups()
        if not label and re.fullmatch(r"(?:.+-)?p\w+", id):
            return ""  # "§§ 2-6." also carries the id p6: a second name for the same heading
        return mark(_Anchor(id, _inline_text(label).strip())) + label

    def note(match: re.Match[str]) -> str:
        label = f"Note {match[1].removeprefix('n')}"
        return mark(_Anchor(f"fn:{match[1]}", label, 2)) + f"{label}: "

    text = _NOTE_PLACE_RE.sub("", snippet)
    text = _HEADING_RE.sub(heading, text)
    text = _SPAN_RE.sub(span, text)
    return _mark_list_ends(_NOTE_RE.sub(note, text)), anchors


def _mark_list_ends(marked: str) -> str:
    """Drop the bullets, and repeat the marker of the provision that holds a list after the list."""
    # shortcut: text after an inner list stays in its last item; no such text in the corpus yet
    lines: list[str] = []
    holder = ""
    in_list = False
    for line in marked.split("\n"):
        if (item := _BULLET_RE.sub("", line)) != line:
            in_list = in_list or item.startswith(_OPEN)
        elif found := _MARK_RE.match(line):
            holder, in_list = found[0], False
        elif in_list and line[:1].strip() and not lines[-1].strip():
            item, in_list = holder + line, False
        lines.append(item)
    return "\n".join(lines)


def _clean(marked: str) -> str:
    text = _inline_text(marked)
    text = re.sub(rf"({_CLOSE})[ \t]+", r"\1", text)
    text = re.sub(r"^[ \t]+|[ \t]+$", "", text, flags=re.MULTILINE)
    return re.sub(r"\n{3,}", "\n\n", text).strip() + "\n"


def _split_marks(marked: str) -> tuple[str, list[tuple[int, int]]]:
    """The text without markers, and ``(anchor number, offset in that text)`` in order."""
    pieces: list[str] = []
    found: list[tuple[int, int]] = []
    length = position = 0
    for match in _MARK_RE.finditer(marked):
        pieces.append(marked[position : match.start()])
        length += len(pieces[-1])
        found.append((int(match[1]), length))
        position = match.end()
    pieces.append(marked[position:])
    return "".join(pieces), found


# --------------------------------------------------------------------------- locators


def _number(raw: str) -> str:
    return re.sub(r"(?<=\d)(?=[a-zæøå])", " ", raw)


class _Locators:
    """Readable names: ``§ 5, stk. 2, nr. 1``; ``Lov nr. 617 af 17. december 1976, § 2``.

    A paragraph with one subsection is cited without it ("§ 5", "§ 5, nr. 1").
    """

    def __init__(self, anchors: Sequence[_Anchor], amending_acts: Mapping[str, str]) -> None:
        self._headings = {a.id: a for a in anchors if a.level is not None}
        self._labels = {a.id: a.label for a in anchors if a.level is None}
        self._acts = amending_acts
        self._subsections = Counter(
            match[1] for a in anchors if (match := re.fullmatch(r"(.+)-stk\w+(?:-x\d+)?", a.id))
        )

    def heading_of(self, id: str) -> str:
        """The nearest heading id that ``id`` extends, or ``""``."""
        while id and id not in self._headings:
            id = id.rpartition("-")[0]
        return id

    def heading(self, id: str) -> str:
        label = self._headings[id].label
        if label.startswith("§"):
            label = label.rstrip(" .")
        group = id.split("-", 1)[0]
        if group in self._acts:
            return f"{self._acts[group]}, {label}"
        if group != id and group in self._headings:
            return f"{self._headings[group].label.split(' – ')[0]}, {label}"
        return label

    def span(self, id: str) -> str:
        base = self.heading_of(id)
        parts = id.removeprefix(base).strip("-").split("-")
        names = [self.heading(base)] if base else []
        prefix = base
        lettered = False
        for part in parts:
            prefix = f"{prefix}-{part}" if prefix else part
            match = _PART_RE.fullmatch(part)
            if not match:
                if names and (label := _STK_LABEL_RE.fullmatch(self._labels.get(prefix, ""))):
                    names[-1] = f"stk. {label[1]}"
                elif not part.startswith("x"):
                    names.append("§ " + _number(part.removeprefix("p")) if part[:1] == "p" else part)
                continue
            kind, value = match.groups()
            if kind == "stk":
                if value == "1" and self._subsections[prefix.removesuffix("-stk1")] == 1:
                    continue
                label = _STK_LABEL_RE.fullmatch(self._labels.get(prefix, ""))
                names.append(f"stk. {label[1] if label else _number(value)}")
            elif kind == "lit" and lettered:
                names.append(value)
            else:
                names.append(_PART_WORD[kind] + _number(value))
            lettered = kind == "lit"
        return ", ".join(names)


def _amending_acts(text: str, found: Sequence[tuple[int, int]], anchors: Sequence[_Anchor]) -> dict[str, str]:
    """``ikraft1`` -> ``Lov nr. 617 af 17. december 1976``, from the line before its first §."""
    acts: dict[str, str] = {}
    previous = 0
    for number, offset in found:
        group = anchors[number].id.split("-", 1)[0]
        if re.fullmatch(r"ikraft\d+", group) and group not in acts:
            introduction = text[previous:offset].rstrip().rpartition("\n\n")[2]
            act = _AMENDING_ACT_RE.search(introduction)
            name = act[0] if act else "Ikrafttrædelsesbestemmelse"
            acts[group] = name[0].upper() + name[1:]
        previous = offset
    return acts


def _sections(
    text: str, found: Sequence[tuple[int, int]], anchors: Sequence[_Anchor], title: str
) -> list[Section]:
    """Contiguous sections: the H1, the text before the first anchor (``#tekst``), the anchors.

    A repeated anchor (:func:`_mark_list_ends`) is one level below its first section, so the list
    and the text after it have that section as their common parent.
    """
    locators = _Locators(anchors, _amending_acts(text, found, anchors))
    body = text.index("\n\n") + 2
    sections = [Section(id="", level=1, title=title, start=0, end=body)]
    if not found or found[0][1] > body:
        sections.append(Section(id="tekst", level=2, title="Indledning", start=body, end=len(text)))
    heading_level = 1
    seen: set[int] = set()
    for number, offset in found:
        anchor = anchors[number]
        if anchor.level is not None:
            level = heading_level = anchor.level
            locator = locators.heading(anchor.id)
        else:
            steps = anchor.id.removeprefix(locators.heading_of(anchor.id)).strip("-").split("-")
            level = heading_level + sum(1 for step in steps if not re.fullmatch(r"x\d+", step))
            locator = locators.span(anchor.id)
        level += number in seen
        seen.add(number)
        sections[-1]["end"] = offset
        sections.append(Section(id=anchor.id, level=level, title=locator, start=offset, end=len(text)))
    return sections


# --------------------------------------------------------------------------- built page


def _letters(text: str) -> str:
    return "".join(ch for ch in unicodedata.normalize("NFKC", text).casefold() if ch.isalnum())


class _BuiltPage(HTMLParser):
    """Letters and digits of a built page, and where in them each element id starts."""

    _SKIPPED_CLASSES = ("headerlink", "footnote-ref", "footnote-backref")

    def __init__(self, source: str) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: dict[str, int] = {}
        self._pieces: list[str] = []
        self._length = 0
        self._skip: str | None = None
        self.feed(source)
        self.close()
        self.letters = "".join(self._pieces)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if (id := values.get("id")) is not None:
            self.ids.setdefault(id, self._length)
        if tag in ("script", "style") or (values.get("class") or "") in self._SKIPPED_CLASSES:
            self._skip = tag

    def handle_endtag(self, tag: str) -> None:
        if tag == self._skip:
            self._skip = None

    def handle_data(self, data: str) -> None:
        if self._skip is None:
            self._pieces.append(_letters(data))
            self._length += len(self._pieces[-1])


def _validate(page: Page, source: str) -> list[str]:
    """Sections whose id is missing in the built page, or is followed by another text there."""
    built = _BuiltPage(source)
    misses = []
    starts: dict[str, int] = {}
    for section in page["sections"][1:]:
        id = section["id"]
        if id not in built.ids:
            misses.append(f"#{id} is not in the built page")
            continue
        text = page["text"][starts.setdefault(id, section["start"]) : section["end"]]
        if id == "tekst":
            text = f"Tekst {text}"
        elif id.startswith("fn:"):
            text = text.removeprefix(f"{section['title']}: ")
        if not built.letters.startswith(_letters(text), built.ids[id]):
            misses.append(f"#{id} is followed by another text in the built page")
    return misses


# --------------------------------------------------------------------------- pages


def _act(page_source: Path) -> Act:
    """Short title, type, number, date and warnings as the page's head shows them."""
    title = str(read_front_matter(page_source).get("title") or "")
    source = page_source.read_text(encoding="utf-8")
    found = _ACT_LINE_RE.search(source)
    if not title or not found:
        raise AnchorMismatch(["the page lacks a title or a line with number, date and type"])
    number, day, month, year, document_type = found.groups()
    short_title, dash, _ = title.partition(" – ")
    if not dash and document_type == "Lovbekendtgørelse":
        short_title = short_title.removeprefix("Bekendtgørelse af ")
        short_title = short_title[:1].upper() + short_title[1:]
    act = Act(
        short_title=short_title, document_type=document_type, number=number, date=f"{year}-{month}-{day}"
    )
    if warnings := _WARNING_RE.findall(source):
        act["status"] = " ".join(
            _AMENDED_RE.sub(r"Teksten er som udstedt og er ændret af \1, som ikke er indarbejdet", warning)
            + "."
            for warning in warnings
        )
    return act


def build_law_page(build_dir: Path, id: str) -> Page:
    """One validated page entry; raises :class:`AnchorMismatch` with the reasons."""
    src = f"dok/{id}.md"
    page_source, snippet = build_dir / "docs" / src, build_dir / "tekst" / src
    built = build_dir / "site" / "dok" / id / "index.html"
    if missing := [
        p.relative_to(build_dir).as_posix() for p in (page_source, snippet, built) if not p.is_file()
    ]:
        raise AnchorMismatch([f"{name} is missing" for name in missing])
    if f'--8<-- "{src}"' not in page_source.read_text(encoding="utf-8"):
        raise AnchorMismatch([f"the page does not include {src}"])
    act = _act(page_source)
    year, month, day = act["date"].split("-")
    title = f"{act['short_title']} ({act['number']} af {day}/{month}/{year})"
    marked, anchors = _mark_anchors(snippet.read_text(encoding="utf-8"))
    text, found = _split_marks(f"# {title}\n\n{_clean(marked)}")
    if (kept := len({number for number, _ in found})) != len(anchors):
        raise AnchorMismatch([f"{len(anchors)} anchors in the snippet, {kept} in the text"])
    page = Page(
        src=src,
        page_url=page_url_for(src, use_directory_urls=True),
        title=title,
        upload_name=src,
        text=text,
        sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(),
        sections=_sections(text, found, anchors, title),
        act=act,
    )
    if misses := _validate(page, built.read_text(encoding="utf-8")):
        raise AnchorMismatch(misses)
    return page


def read_corpus(path: Path) -> list[str]:
    """The ``id`` column of a corpus list."""
    with path.open(encoding="utf-8", newline="") as fh:
        ids = [row["id"] for row in csv.DictReader(fh, delimiter="\t")]
    if bad := [id for id in ids if not re.fullmatch(r"[\w-]+", id)]:
        raise ConfigError(f"{path}: not a document id: {bad}")
    if not ids:
        raise ConfigError(f"{path}: no texts")
    return list(dict.fromkeys(ids))


def build_anchor_map(build_dir: Path, ids: Sequence[str], site_url: str | None = None) -> dict[str, Any]:
    """The anchor map of ``ids``; ``failed`` maps each text left out to its reasons."""
    if not site_url:
        with (build_dir / "zensical.toml").open("rb") as fh:
            site_url = tomllib.load(fh)["project"].get("site_url")
    if not site_url:
        raise ConfigError("site_url is required (argument or zensical.toml)")
    pages: list[Page] = []
    failed: dict[str, list[str]] = {}
    for id in ids:
        try:
            pages.append(build_law_page(build_dir, id))
        except AnchorMismatch as exc:
            failed[id] = exc.misses
    return {
        "version": SCHEMA_VERSION,
        "site_url": site_url.rstrip("/") + "/",
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "pages": pages,
        "failed": failed,
    }


# --------------------------------------------------------------------------- CLI


def _summary(anchor_map: Mapping[str, Any]) -> Iterator[str]:
    pages: list[Page] = anchor_map["pages"]
    sections = [section for page in pages for section in page["sections"]]
    subsections = sum(1 for s in sections if re.search(r"-(?:stk|nr|lit)\w+(?:-x\d+)?$", s["id"]))
    yield f"texts ok: {len(pages)}, failed: {len(anchor_map['failed'])}"
    yield f"texts with a status: {sum(1 for page in pages if 'status' in page.get('act', {}))}"
    yield f"sections: {len(sections)}, of these sub-sections: {subsections}"
    yield f"ids validated against the built HTML: {sum(1 for s in sections if s['id'])}"
    yield f"characters: {sum(len(page['text']) for page in pages)}"


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m legalbot.legoleze", description=__doc__.splitlines()[0])
    parser.add_argument("--build", type=Path, required=True, help="build folder of the legoleze site")
    parser.add_argument("--corpus", type=Path, required=True, help="tab-separated list with an id column")
    parser.add_argument("--out", type=Path, required=True, help="anchor_map.json to write")
    parser.add_argument("--site-url", default=None, help="override site_url from the build's zensical.toml")
    parser.add_argument(
        "--max-failed",
        type=float,
        default=MAX_FAILED,
        help="share of texts that may fail (default %(default)s)",
    )
    args = parser.parse_args(argv)
    try:
        ids = read_corpus(args.corpus)
        anchor_map = build_anchor_map(args.build, ids, args.site_url)
    except (ConfigError, OSError, KeyError) as exc:
        print(f"error: {exc!r}", file=sys.stderr)
        return 2
    write_json_atomic(args.out, anchor_map)
    for id, reasons in anchor_map["failed"].items():
        print(f"failed: {id}: {len(reasons)} problem(s): {'; '.join(reasons[:3])}", file=sys.stderr)
    for line in _summary(anchor_map):
        print(line)
    return 1 if len(anchor_map["failed"]) > args.max_failed * len(ids) else 0


if __name__ == "__main__":
    raise SystemExit(main())
