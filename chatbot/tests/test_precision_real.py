"""Citation precision against real WeKnora v0.9.1 chunks of ``contracts/msa.md``.

Fixtures (captured from a live WeKnora Lite v0.9.1 instance built from source):

* ``msa_page.json`` - the page object of ``build/live/anchor_store.json`` (uploaded text,
  Zensical heading ids and offsets);
* ``weknora_v091_msa_chunks.json`` - ``GET /api/v1/chunks/:knowledge_id``: all 28 child
  chunks (``chunk_type == "text"``, paragraph-wide ``source_locators``, exact
  ``start_at``/``end_at``);
* ``weknora_v091_msa_parent_chunks.json`` - ``GET /api/v1/chunks/by-id/:id`` for their four
  ``parent_text`` chunks;
* ``weknora_v091_agent_chat.sse`` - a real agent turn (shared with ``test_live_fixtures``),
  whose ``search_results`` rows include four of these chunks.

Every chunk's expected anchor below was derived by hand from its content and the
headings of ``docs-site/docs/contracts/msa.md``. The rule they follow: a chunk inside one
section links to it; a chunk spanning a clause heading and its subsections (or several
subsections of one clause) links to the clause; a ``chunk_overlap`` tail that is a small
share of a chunk does not count.

The second half are property tests of :func:`legalbot.anchors.section_for_spans` and of
the resolver's location paths on randomly generated pages built by the real anchor code.
"""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

import pytest

from legalbot.anchors import (
    AnchorStore,
    Page,
    SiteConfig,
    Span,
    build_page,
    section_extent,
    section_for_spans,
    section_overlaps,
    section_parents,
)
from legalbot.resolver import CitationResolver, plain_text

FIXTURES = Path(__file__).parent / "fixtures"
SITE = "http://localhost:8000/"
KNOWLEDGE_ID = "f7a8352f-9662-45dc-9f42-69c94c7d7874"

PAGE: Page = json.loads((FIXTURES / "msa_page.json").read_text(encoding="utf-8"))
CHUNKS: list[dict[str, Any]] = sorted(
    json.loads((FIXTURES / "weknora_v091_msa_chunks.json").read_text(encoding="utf-8"))["data"],
    key=lambda c: c["chunk_index"],
)
PARENTS: dict[str, dict[str, Any]] = {
    c["id"]: c
    for c in json.loads((FIXTURES / "weknora_v091_msa_parent_chunks.json").read_text(encoding="utf-8"))[
        "data"
    ]
}
STORE = AnchorStore(
    SITE,
    "kb",
    {KNOWLEDGE_ID: {"src": PAGE["src"], "sha256": PAGE["sha256"]}},
    {PAGE["src"]: PAGE},
)

#: chunk_index -> expected fragment ("" = bare page URL), with what the chunk holds.
EXPECTED: dict[int, str] = {
    0: "",  # H1, the "Fictional" admonition and the preamble
    1: "s1",  # only the "## § 1 Definitions and Interpretation" heading
    2: "definitions",  # "### Definitions": Affiliate ... Data Protection Losses
    3: "definitions",  # Data Protection Losses, DPA
    4: "definitions",  # DPA ... SLA
    5: "s1",  # SLA, Special Terms (end of Definitions, 30 %) + all of § 1.2 Interpretation
    6: "s2",  # "## § 2" heading + § 2.1 General rule
    7: "s2-2",  # § 2.2 Order Forms
    8: "s2-3",  # § 2.3 Limits on the exception
    9: "s3",  # "## § 3" heading + § 3.1 + first half of § 3.2 Service Levels
    10: "s3",  # second half of § 3.2 (29 %, "sole remedy") + § 3.3 Suspension
    11: "s4",  # "## § 4" heading + §§ 4.1, 4.2, 4.3
    12: "s5",  # § 5 Customer Obligations
    13: "s6",  # "## § 6" + §§ 6.1, 6.2; the trailing "### § 6.3" heading is a 6 % tail
    14: "s6-3",  # § 6.3 Feedback
    15: "s7",  # § 7 Confidentiality
    16: "s8",  # "## § 8" heading + §§ 8.1, 8.2
    17: "s8-3",  # § 8.3 Procedure
    18: "s9",  # "## § 9" heading + § 9.1 Exclusion of indirect loss
    19: "s9-2",  # § 9.2 Cap on Liability (with the "Amended" admonition)
    20: "s9-3",  # § 9.3 Exclusions from the cap
    21: "s9-4",  # § 9.4 Data protection super-cap
    22: "s9-5",  # § 9.5 Service credits and the cap
    23: "s10",  # "## § 10" heading + § 10.1 + most of § 10.2
    24: "s10",  # end of § 10.2 (43 %, "Chronic failure") + § 10.3 Effect of termination
    25: "s11",  # § 11 Notices (with the fenced notice template)
    26: "s12",  # § 12 Governing Law and Disputes
    27: "drafting-notes-cross-reference-table",  # the notes heading and both sub-notes
}

#: parent chunk_index -> anchor when no child of the parent is known.
EXPECTED_PARENT_FALLBACK: dict[int, str] = {
    0: "s1",  # intro, § 1, § 2: § 1 holds the most text
    1: "s3",  # §§ 3-7: § 3 holds the most text
    2: "s9",  # §§ 8-9
    3: "s10",  # §§ 10-12 and the drafting notes
}


class Fetch:
    """``fetch_chunk`` over the real fixture chunks, recording calls."""

    def __init__(self, *, enabled: bool = True) -> None:
        self.enabled = enabled
        self.calls: list[str] = []
        self._chunks = {c["id"]: c for c in CHUNKS} | PARENTS

    async def __call__(self, chunk_id: str) -> dict[str, Any] | None:
        self.calls.append(chunk_id)
        return self._chunks.get(chunk_id) if self.enabled else None


def link(fragment: str) -> str:
    return f"{SITE}contracts/msa/" + (f"#{fragment}" if fragment else "")


def parent_of(chunk: dict[str, Any]) -> dict[str, Any]:
    return PARENTS[chunk["parent_chunk_id"]]


def without(record: dict[str, Any], *keys: str) -> dict[str, Any]:
    return {k: v for k, v in record.items() if k not in keys}


# --------------------------------------------------------------------------- the fixture


def test_fixture_is_the_page_weknora_chunked() -> None:
    assert sorted(EXPECTED) == [c["chunk_index"] for c in CHUNKS] == list(range(28))
    assert {c["knowledge_id"] for c in CHUNKS} == {KNOWLEDGE_ID}
    for chunk in CHUNKS:
        assert PAGE["text"][chunk["start_at"] : chunk["end_at"]] == chunk["content"]
        assert chunk["chunk_type"] == "text" and chunk["parent_chunk_id"] in PARENTS
    for parent in PARENTS.values():
        assert parent["chunk_type"] == "parent_text"
        assert PAGE["text"][parent["start_at"] : parent["end_at"]] == parent["content"]
    # Locators are paragraph-wide and omit ``start`` when it is 0.
    assert "start" not in CHUNKS[0]["source_locators"][0]
    assert CHUNKS[3]["source_locators"][0]["start"] < CHUNKS[3]["start_at"]


# --------------------------------------------------------------------------- every chunk

CASES = [pytest.param(c, EXPECTED[c["chunk_index"]], id=f"chunk{c['chunk_index']}") for c in CHUNKS]


async def resolve(refs: list[dict[str, Any]], chunk_id: str, fetch: Fetch) -> tuple[str, str, str]:
    resolver = CitationResolver(STORE, SITE)
    resolver.add_refs(refs)
    citation = await resolver.resolve(chunk_id, "Master Services Agreement", fetch)
    assert citation is not None
    return citation.url, citation.section_id, citation.quote


@pytest.mark.parametrize(("chunk", "expected"), CASES)
async def test_cited_chunk_fetched_by_id(chunk: dict[str, Any], expected: str) -> None:
    fetch = Fetch()
    url, section_id, quote = await resolve([], chunk["id"], fetch)
    assert (url, section_id) == (link(expected), expected)
    assert fetch.calls == [chunk["id"]]
    assert quote == "" or quote.strip("…")[:40] in plain_text(chunk["content"])


@pytest.mark.parametrize(("chunk", "expected"), CASES)
@pytest.mark.parametrize(
    "variant",
    [
        "search_result",  # a references-event SearchResult: exact offsets
        "parent_expanded",  # content rewritten to the parent's, child offsets kept
        "locators_only",  # paragraph-wide locators, clipped to the content
    ],
)
async def test_refs_that_locate_the_chunk_exactly_need_no_fetch(
    chunk: dict[str, Any], expected: str, variant: str
) -> None:
    record = {
        "search_result": chunk,
        "parent_expanded": {**chunk, "content": parent_of(chunk)["content"]},
        "locators_only": without(chunk, "start_at", "end_at"),
    }[variant]
    fetch = Fetch()
    url, _, _ = await resolve([record], chunk["id"], fetch)
    assert url == link(expected)
    assert fetch.calls == []


@pytest.mark.parametrize(("chunk", "expected"), CASES)
async def test_agent_row_with_parent_content_is_narrowed_by_fetch(
    chunk: dict[str, Any], expected: str
) -> None:
    row = {
        "chunk_id": chunk["id"],
        "knowledge_id": KNOWLEDGE_ID,
        "chunk_type": "text",
        "content": parent_of(chunk)["content"],
        "source_locators": chunk["source_locators"],
    }
    fetch = Fetch()
    url, _, _ = await resolve([row], chunk["id"], fetch)
    assert url == link(expected)
    assert fetch.calls == [chunk["id"]]


@pytest.mark.parametrize(("chunk", "expected"), CASES)
async def test_content_alone_locates_the_chunk(chunk: dict[str, Any], expected: str) -> None:
    record = without(chunk, "start_at", "end_at", "source_locators")
    url, _, _ = await resolve([record], chunk["id"], Fetch(enabled=False))
    assert url == link(expected)


@pytest.mark.parametrize(("chunk", "expected"), CASES)
async def test_cited_parent_links_to_its_cited_child(chunk: dict[str, Any], expected: str) -> None:
    parent = {**parent_of(chunk), "sub_chunk_id": [chunk["id"]]}
    fetch = Fetch()
    url, _, _ = await resolve([parent], parent["id"], fetch)
    assert url == link(expected)
    assert fetch.calls == [chunk["id"]]


async def test_fetched_parent_uses_the_children_retrieved_this_turn() -> None:
    cap, exclusions = (
        CHUNKS[19],
        CHUNKS[20],
    )  # §§ 9.2 and 9.3, children of the same parent
    fetch = Fetch()
    url, _, _ = await resolve([cap, exclusions], cap["parent_chunk_id"], fetch)
    assert url == link("s9")
    assert fetch.calls == [cap["parent_chunk_id"]]


@pytest.mark.parametrize(
    ("index", "expected"),
    sorted(EXPECTED_PARENT_FALLBACK.items()),
    ids=lambda v: str(v),
)
async def test_parent_without_known_children_falls_back_to_its_dominant_clause(
    index: int, expected: str
) -> None:
    parent = next(p for p in PARENTS.values() if p["chunk_index"] == index)
    url, _, _ = await resolve([parent], parent["id"], Fetch())
    assert url == link(expected)


def agent_rows() -> list[dict[str, Any]]:
    """The ``search_results`` rows of the captured agent turn's ``tool_result`` frame."""
    raw = (FIXTURES / "weknora_v091_agent_chat.sse").read_text(encoding="utf-8")
    frames = [json.loads(line[5:]) for line in raw.splitlines() if line.startswith("data:")]
    (result,) = [f for f in frames if f.get("response_type") == "tool_result"]
    rows: list[dict[str, Any]] = result["data"]["results"]
    return rows


async def test_real_agent_search_rows_resolve_without_fetch() -> None:
    """The captured turn's rows: child content and paragraph-wide locators, no offsets."""
    index = {c["id"]: c["chunk_index"] for c in CHUNKS}
    rows = [r for r in agent_rows() if r["knowledge_id"] == KNOWLEDGE_ID]
    assert sorted(index[r["chunk_id"]] for r in rows) == [8, 19, 21, 22]
    resolver = CitationResolver(STORE, SITE)
    resolver.add_refs(agent_rows())
    fetch = Fetch(enabled=False)
    for row in rows:
        citation = await resolver.resolve(row["chunk_id"], "Master Services Agreement", fetch)
        assert citation is not None
        assert citation.url == link(EXPECTED[index[row["chunk_id"]]])
    assert fetch.calls == []  # child content inside its locators is already exact


# --------------------------------------------------------------------------- properties

CONFIG = SiteConfig(
    SITE,
    True,
    ["toc", "tables", "attr_list", "pymdownx.superfences"],
    {"toc": {}, "tables": {}, "attr_list": {}, "pymdownx.superfences": {}},
)
WORDS = [
    "party",
    "clause",
    "notice",
    "liability",
    "fee",
    "term",
    "data",
    "service",
    "order",
    "cap",
    "law",
    "court",
]


def random_page(rng: random.Random) -> Page:
    """A page with an intro and a random heading tree (``##``-``####``); some headings
    have no body of their own. Every paragraph is unique (it carries a serial number)."""
    serial = iter(range(10**6))

    def paragraph() -> str:
        words = rng.choices(WORDS, k=rng.randint(4, 40))
        return f"P{next(serial)} " + " ".join(words) + "."

    lines = ["# Random Agreement", "", paragraph(), ""]
    level = 1
    for i in range(rng.randint(1, 12)):
        level = rng.randint(2, min(level + 1, 4))
        lines += [f"{'#' * level} Heading {i} {{#h{i}}}", ""]
        for _ in range(rng.choice([0, 1, 1, 2, 3])):
            lines += [paragraph(), ""]
    page, problems = build_page("r.md", "\n".join(lines).encode(), CONFIG, CONFIG.new_markdown(), {})
    assert not problems
    return page


def pages(count: int = 60) -> list[Page]:
    rng = random.Random(20261219)
    return [random_page(rng) for _ in range(count)]


def ancestors_or_self(page: Page, index: int) -> set[int]:
    parents, chain = section_parents(page), set()
    current: int | None = index
    while current is not None:
        chain.add(current)
        current = parents[current]
    return chain


def index_of(page: Page, section_id: str) -> int:
    return next(i for i, s in enumerate(page["sections"]) if s["id"] == section_id)


@pytest.mark.parametrize("page", pages(), ids=lambda p: p["sha256"][:8])
def test_spans_within_one_section_link_to_it(page: Page) -> None:
    rng = random.Random(page["sha256"])
    for section in page["sections"]:
        start = rng.randrange(section["start"], section["end"])
        end = rng.randint(start + 1, section["end"])
        assert section_for_spans(page, [(start, end)]) == section


@pytest.mark.parametrize("page", pages(), ids=lambda p: p["sha256"][:8])
def test_a_clause_with_its_subsections_links_to_the_clause(page: Page) -> None:
    for section in page["sections"][1:]:
        assert section_for_spans(page, [section_extent(page, section)]) == section


@pytest.mark.parametrize("page", pages(), ids=lambda p: p["sha256"][:8])
def test_small_overlap_tails_do_not_move_the_link(page: Page) -> None:
    sections = page["sections"]
    for before, section, after in zip(sections, sections[1:], sections[2:], strict=False):
        own = section["end"] - section["start"]
        tail = own // 5 - 1  # < 20 % of the extended span
        if tail < 1:
            continue
        if after["end"] - after["start"] > tail:
            assert section_for_spans(page, [(section["start"], section["end"] + tail)]) == section
        if before["end"] - before["start"] > tail:
            assert section_for_spans(page, [(section["start"] - tail, section["end"])]) == section


@pytest.mark.parametrize("page", pages(), ids=lambda p: p["sha256"][:8])
def test_random_spans_link_to_an_ancestor_of_text_they_hold(page: Page) -> None:
    rng = random.Random(page["sha256"])
    root_end = page["sections"][0]["end"]
    for _ in range(40):
        start = rng.randrange(0, len(page["text"]))
        end = rng.randint(start + 1, len(page["text"]))
        section = section_for_spans(page, [(start, end)])
        assert section is not None
        touched = {index for index, _ in section_overlaps(page, [(start, end)])}
        chosen = page["sections"].index(section)
        assert any(chosen in ancestors_or_self(page, t) for t in touched)
        low, high = section_extent(page, section)
        assert min(high, end) > max(low, start)  # the link target shows cited text
        if start >= root_end:
            assert section["id"] != ""  # never climbs to the page root


def chunk_record(page: Page, span: Span, chunk_id: str = "c") -> dict[str, Any]:
    start, end = span
    return {
        "id": chunk_id,
        "knowledge_id": "k",
        "content": page["text"][start:end],
        "start_at": start,
        "end_at": end,
    }


@pytest.mark.parametrize("page", pages(20), ids=lambda p: p["sha256"][:8])
async def test_every_location_path_agrees_with_section_for_spans(page: Page) -> None:
    store = AnchorStore(SITE, "kb", {"k": {"src": "r.md", "sha256": page["sha256"]}}, {"r.md": page})
    rng = random.Random(page["sha256"])
    paragraphs = [i for i, ch in enumerate(page["text"]) if page["text"].startswith("P", i)]
    for _ in range(10):
        start = rng.choice(paragraphs)  # chunks start at a paragraph, as WeKnora's do
        end = rng.randint(start + 20, min(len(page["text"]), start + 400))
        while page["text"][end - 1].isspace():  # a content search ends at the last letter
            end -= 1
        record = chunk_record(page, (start, end))
        if not record["content"].strip():
            continue
        expected = section_for_spans(page, [(start, end)])
        assert expected is not None
        paragraph_wide = {"type": "text", "start": start - (start > 0), "end": end + 1}
        variants = [
            record,
            {
                **without(record, "start_at", "end_at"),
                "source_locators": [paragraph_wide],
            },
            without(record, "start_at", "end_at"),
        ]
        for variant in variants:
            resolver = CitationResolver(store, SITE)
            resolver.add_refs([variant])
            citation = await resolver.resolve("c", "R", Fetch(enabled=False))
            assert citation is not None and citation.section_id == expected["id"], variant


# --------------------------------------------------------------------------- claims

PARENT_BY_INDEX = {p["chunk_index"]: p for p in PARENTS.values()}


@pytest.mark.parametrize(
    ("record", "claim", "expected", "quoted"),
    [
        # A parent chunk spanning §§ 3-7 links to § 3 by geometry; the claim is in § 7.
        (
            PARENT_BY_INDEX[1],
            ("Confidential information must be kept secret for five years after the Agreement ends."),
            "s7",
            "five years after it ends",
        ),
        (
            PARENT_BY_INDEX[1],
            "Fees are payable 30 days net from the invoice date.",
            "s4-1",
            "30 days net",
        ),
        # §§ 8-9: the super-cap sentence, not the clause with the most text.
        (
            PARENT_BY_INDEX[2],
            ("Data Protection Losses are capped at three times the Fees, and in any case at EUR 2,000,000."),
            "s9-4",
            "EUR 2,000,000",
        ),
        (
            PARENT_BY_INDEX[2],
            "The cap is 100 % of the Fees paid in the twelve months before the event.",
            "s9-2",
            "100 % of the Fees",
        ),
        # A child chunk whose geometry picks § 3; the claim is the suspension right.
        (
            CHUNKS[10],
            (
                "The Supplier may suspend access if undisputed Fees are more than 30 days "
                "overdue after written notice."
            ),
            "s3-3",
            "suspend access",
        ),
        # The chunk_overlap tail of § 10.2 holds the claim.
        (
            CHUNKS[24],
            "Chronic failure under SLA § 4 cannot be remedied.",
            "s10-2",
            "Chronic failure",
        ),
    ],
)
async def test_claim_picks_the_section_that_holds_it(
    record: dict[str, Any], claim: str, expected: str, quoted: str
) -> None:
    resolver = CitationResolver(STORE, SITE)
    resolver.add_refs([record])
    geometric = await resolver.resolve(record["id"], "MSA", Fetch(enabled=False))
    citation = await resolver.resolve(record["id"], "MSA", Fetch(enabled=False), claim)
    assert geometric is not None and geometric.section_id != expected
    assert citation is not None and (citation.url, citation.section_id) == (
        link(expected),
        expected,
    )
    assert quoted in citation.quote and len(citation.quote) <= 282


@pytest.mark.parametrize(
    "claim",
    [
        "",
        "See the agreement.",  # nothing distinctive
        "The Customer shall",  # too short to single out a clause
    ],
)
async def test_claim_without_a_distinctive_match_keeps_the_geometric_section(
    claim: str,
) -> None:
    resolver = CitationResolver(STORE, SITE)
    resolver.add_refs([PARENT_BY_INDEX[1]])
    citation = await resolver.resolve(PARENT_BY_INDEX[1]["id"], "MSA", Fetch(enabled=False), claim)
    assert citation is not None
    assert citation.section_id == EXPECTED_PARENT_FALLBACK[1]
