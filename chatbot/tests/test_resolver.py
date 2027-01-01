"""Tests for legalbot.resolver: tag scanning, citation resolution and streaming rewrite."""

from __future__ import annotations

from typing import Any, cast

import pytest

from legalbot.anchors import Act, AnchorStore, Page, Section, SiteConfig, build_page
from legalbot.resolver import (
    MAX_TAG_CHARS,
    UNLINKED_MARKER,
    CitationResolver,
    CitationRewriter,
    Tag,
    TagScanner,
    claim_before,
    excerpt,
    parse_attributes,
    plain_text,
)
from legalbot.sse import Event

SITE = "https://docs.example/"
KB = "kb-legal"
MSA = """# Master Services Agreement

The parties enter into this agreement for the provision of services.

## § 9.1 Exclusions {#s9-1}

Neither party is liable for indirect or consequential damages, including lost profits.

## § 9.2 Cap on Liability {#s9-2}

The aggregate liability of each party is capped at the fees paid in the twelve months preceding the claim.

The cap does not apply to breaches of confidentiality or to wilful misconduct by either party.

## § 10 Term {#s10}

This agreement runs for three years from the effective date.
"""


def make_page(src: str, markdown_text: str) -> Page:
    """A page built by the real anchors code, as the anchor map would contain it."""
    config = SiteConfig(
        SITE,
        True,
        ["toc", "tables", "attr_list", "pymdownx.superfences"],
        {"toc": {}, "tables": {}, "attr_list": {}, "pymdownx.superfences": {}},
    )
    page, problems = build_page(src, markdown_text.encode(), config, config.new_markdown(), {})
    assert not problems
    return page


PAGE = make_page("contracts/msa.md", MSA)
STORE = AnchorStore(
    SITE,
    KB,
    {"k-msa": {"src": "contracts/msa.md", "sha256": PAGE["sha256"]}},
    {"contracts/msa.md": PAGE},
)


def span_of(snippet: str) -> tuple[int, int]:
    start = PAGE["text"].index(snippet)
    return start, start + len(snippet)


def section(section_id: str) -> Section:
    return next(s for s in PAGE["sections"] if s["id"] == section_id)


def ref(chunk_id: str, snippet: str, **extra: Any) -> dict[str, Any]:
    start, end = span_of(snippet)
    return {
        "id": chunk_id,
        "knowledge_id": "k-msa",
        "content": snippet,
        "source_locators": [{"type": "text", "mapping": "exact", "start": start, "end": end}],
        **extra,
    }


def exact(chunk_id: str, first: str, last: str) -> dict[str, Any]:
    """A chunk record as ``GET /chunks/by-id`` returns it: exact offsets and content."""
    start = PAGE["text"].index(first)
    end = PAGE["text"].index(last, start) + len(last)
    text = PAGE["text"][start:end]
    return {
        "id": chunk_id,
        "knowledge_id": "k-msa",
        "content": text,
        "start_at": start,
        "end_at": end,
    }


def kb(chunk_id: str, doc: str = "Master Services Agreement") -> str:
    return f'<kb doc="{doc}" chunk_id="{chunk_id}" kb_id="{KB}" />'


class FetchRecorder:
    def __init__(
        self,
        chunks: dict[str, dict[str, Any]] | None = None,
        error: Exception | None = None,
    ) -> None:
        self.chunks = chunks or {}
        self.error = error
        self.calls: list[str] = []

    async def __call__(self, chunk_id: str) -> dict[str, Any] | None:
        self.calls.append(chunk_id)
        if self.error:
            raise self.error
        return self.chunks.get(chunk_id)


def texts(events: list[Event]) -> str:
    return "".join(e.data["text"] for e in events if e.type == "delta")


# --------------------------------------------------------------------------- attributes


class TestParseAttributes:
    @pytest.mark.parametrize(
        "tag",
        [
            '<kb doc="MSA" chunk_id="c-1" kb_id="kb" />',
            '<kb kb_id="kb" chunk_id="c-1" doc="MSA"/>',
            "<kb doc='MSA' chunk_id='c-1' kb_id='kb'>",
            "<kb doc=MSA chunk_id=c-1 kb_id=kb />",
            '<kb doc=\\"MSA\\" chunk_id=\\"c-1\\" kb_id=\\"kb\\" />',
            '<KB DOC = "MSA"\n  CHUNK_ID = "c-1" KB_ID="kb" />',
        ],
    )
    def test_quoting_order_and_case(self, tag: str) -> None:
        assert parse_attributes(tag) == {"doc": "MSA", "chunk_id": "c-1", "kb_id": "kb"}

    def test_values_are_html_unescaped(self) -> None:
        attrs = parse_attributes(
            '<kb doc="Terms &amp; &quot;Conditions&quot; &#39;24 &lt;v2&gt;" chunk_id="c" />'
        )
        assert attrs["doc"] == 'Terms & "Conditions" \'24 <v2>'

    def test_json_escaped_value_is_decoded(self) -> None:
        assert parse_attributes(r"<kb doc=\"A\\B \u00e6\" chunk_id=\"c\" />")["doc"] == "A\\B æ"

    def test_first_duplicate_wins(self) -> None:
        assert parse_attributes('<kb chunk_id="first" chunk_id="second" />')["chunk_id"] == "first"


# --------------------------------------------------------------------------- scanner


def scan_all(parts: list[str]) -> list[str | Tag]:
    scanner = TagScanner()
    out: list[str | Tag] = []
    for part in parts:
        out += scanner.feed(part)
    return out + scanner.flush()


def normalise(pieces: list[str | Tag]) -> list[str | Tag]:
    merged: list[str | Tag] = []
    for piece in pieces:
        if isinstance(piece, str) and merged and isinstance(merged[-1], str):
            merged[-1] += piece
        else:
            merged.append(piece)
    return merged


class TestTagScanner:
    TEXT = 'Liability is capped<kb doc="MSA &amp; Co" chunk_id="c-9" kb_id="kb" /> at fees.'

    def test_tag_split_at_every_position(self) -> None:
        expected = [
            "Liability is capped",
            Tag("kb", {"doc": "MSA & Co", "chunk_id": "c-9", "kb_id": "kb"}),
            " at fees.",
        ]
        for cut in range(1, len(self.TEXT)):
            head, tail = self.TEXT[:cut], self.TEXT[cut:]
            first = TagScanner()
            out = first.feed(head)
            assert all("<" not in p for p in out if isinstance(p, str)), cut
            out += first.feed(tail) + first.flush()
            assert normalise(out) == expected, cut

    def test_tag_split_into_single_characters(self) -> None:
        pieces = scan_all(list(self.TEXT))
        assert next(p for p in pieces if isinstance(p, Tag)).attrs["chunk_id"] == "c-9"
        assert "".join(p for p in pieces if isinstance(p, str)) == "Liability is capped at fees."

    def test_quoted_gt_does_not_end_tag(self) -> None:
        pieces = scan_all(['a<kb doc="x > y" chunk', '_id="c" />b'])
        assert normalise(pieces) == [
            "a",
            Tag("kb", {"doc": "x > y", "chunk_id": "c"}),
            "b",
        ]

    @pytest.mark.parametrize("text", ["a < b", "use <kbd>Ctrl</kbd>", "<webinar> notes", "x<", "1 <r"])
    def test_non_tags_pass_through(self, text: str) -> None:
        assert "".join(p for p in scan_all([text]) if isinstance(p, str)) == text

    @pytest.mark.parametrize("text", ['x<kb doc="unterminated', "x<kb", "x<web"])
    def test_unfinished_tag_at_end_is_dropped(self, text: str) -> None:
        assert scan_all([text]) == ["x"]

    @pytest.mark.parametrize("cut", [10, 2000, MAX_TAG_CHARS + 100])
    def test_oversized_unterminated_tag_is_dropped_to_end_of_line(self, cut: int) -> None:
        text = (
            'Before <kb doc="d" chunk_id="secret-chunk" kb_id="secret-kb" '
            + "x" * MAX_TAG_CHARS
            + " still the tag\nNext line."
        )
        out = "".join(p for p in scan_all([text[:cut], text[cut:]]) if isinstance(p, str))
        assert out == "Before \nNext line."


# --------------------------------------------------------------------------- resolver


class TestResolver:
    async def test_resolves_ref_id_to_section_anchor(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([ref("c-1", "Neither party is liable for indirect")])
        citation = await resolver.resolve("c-1", "MSA", FetchRecorder())
        assert citation is not None
        assert citation.url == f"{SITE}contracts/msa/#s9-1"
        assert (citation.n, citation.section_title, citation.page_title) == (
            1,
            "§ 9.1 Exclusions",
            "Master Services Agreement",
        )
        assert citation.quote.startswith("Neither party is liable")

    @pytest.mark.parametrize("sha256", [PAGE["sha256"], "older-version"])
    async def test_citation_carries_the_status_of_the_act(self, sha256: str) -> None:
        act = Act(short_title="MSA", document_type="Lov", number="LOV nr. 1", date="2020-01-01")
        act["status"] = "Teksten er som udstedt."
        page = PAGE.copy()
        page["act"] = act
        store = AnchorStore(SITE, KB, {"k-msa": {"src": page["src"], "sha256": sha256}}, {page["src"]: page})
        resolver = CitationResolver(store, SITE)
        resolver.add_refs([ref("c-1", "Neither party is liable for indirect")])
        citation = await resolver.resolve("c-1", "MSA", FetchRecorder())
        assert citation and citation.public()["status"] == "Teksten er som udstedt."

    async def test_sub_chunk_id_member_is_fetched_for_its_own_span(self) -> None:
        group = exact("lead", "Neither party is liable", "twelve months preceding the claim.")
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([{**group, "sub_chunk_id": ["lead", "member"]}])
        fetch = FetchRecorder({"member": exact("member", "The cap does not apply", "by either party.")})
        citation = await resolver.resolve("member", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s9-2")
        assert citation.quote.startswith("The cap does not apply")
        assert fetch.calls == ["member"]

    async def test_sub_chunk_id_falls_back_to_the_group_when_fetch_fails(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs(
            [
                ref(
                    "parent-1",
                    "The aggregate liability",
                    sub_chunk_id=["child-a", "child-b"],
                )
            ]
        )
        fetch = FetchRecorder()
        citation = await resolver.resolve("child-b", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s9-2")
        assert fetch.calls == ["child-b"]

    async def test_merged_group_led_by_the_cited_chunk_is_narrowed_by_fetch(
        self,
    ) -> None:
        # merge_overlap.go: the leader's content and end_at grow to cover its neighbours.
        group = exact("lead", "Neither party is liable", "twelve months preceding the claim.")
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([{**group, "sub_chunk_id": ["lead", "next"]}])
        fetch = FetchRecorder({"lead": exact("lead", "Neither party is liable", "lost profits.")})
        citation = await resolver.resolve("lead", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s9-1")
        assert fetch.calls == ["lead"]

    async def test_parent_expanded_content_keeps_the_child_offsets(self) -> None:
        # merge.go parent-child resolve: content becomes the parent's, offsets stay the child's.
        child = exact("child", "The cap does not apply", "by either party.")
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([{**child, "content": PAGE["text"], "sub_chunk_id": ["child"]}])
        fetch = FetchRecorder()
        citation = await resolver.resolve("child", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s9-2")
        assert citation.quote.startswith("The cap does not apply") and "aggregate" not in citation.quote
        assert fetch.calls == []

    async def test_agent_row_with_parent_content_fetches_the_chunk(self) -> None:
        # Agent search rows carry no offsets; their content may be the expanded parent.
        row = {
            "chunk_id": "c",
            "knowledge_id": "k-msa",
            "content": PAGE["text"],
            "source_locators": ref("c", "Neither party is liable")["source_locators"],
        }
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([row])
        fetch = FetchRecorder({"c": exact("c", "Neither party is liable", "lost profits.")})
        citation = await resolver.resolve("c", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s9-1")
        assert fetch.calls == ["c"]

    async def test_exactly_located_ref_needs_no_fetch(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([ref("c", "This agreement runs for three years")])
        fetch = FetchRecorder()
        assert await resolver.resolve("c", "MSA", fetch) is not None
        assert fetch.calls == []

    async def test_parent_text_record_is_narrowed_to_its_children(self) -> None:
        parent = {
            **exact("p", "# Master Services Agreement", "from the effective date."),
            "chunk_type": "parent_text",
            "sub_chunk_id": ["p", "c-excl"],
        }
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([parent])
        fetch = FetchRecorder({"c-excl": exact("c-excl", "Neither party is liable", "lost profits.")})
        citation = await resolver.resolve("p", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s9-1")  # the whole page: § 9.2
        assert fetch.calls == ["c-excl"]

    async def test_fetched_parent_is_narrowed_to_children_seen_in_refs(self) -> None:
        parent = {
            **exact("p", "# Master Services Agreement", "from the effective date."),
            "chunk_type": "parent_text",
        }
        child = {
            **exact("c-term", "This agreement runs", "effective date."),
            "parent_chunk_id": "p",
        }
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([child])
        fetch = FetchRecorder({"p": parent})
        citation = await resolver.resolve("p", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s10")
        assert fetch.calls == ["p"]

    async def test_offsets_contradicting_the_content_are_ignored(self) -> None:
        start, end = span_of("This agreement runs for three years")
        record = {"id": "c", "knowledge_id": "k-msa", "start_at": start, "end_at": end}
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([{**record, "content": "The cap does not apply to breaches"}])
        citation = await resolver.resolve("c", "MSA", FetchRecorder())
        assert citation is not None and citation.url.endswith("#s9-2")

    async def test_chunk_fetch_fallback(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        fetch = FetchRecorder({"c-x": ref("c-x", "This agreement runs for three years")})
        citation = await resolver.resolve("c-x", "MSA", fetch)
        assert citation is not None and citation.url.endswith("#s10")
        assert await resolver.resolve("c-x", "MSA", fetch) is citation
        assert fetch.calls == ["c-x"]

    async def test_overlap_into_previous_section_picks_the_larger_overlap(self) -> None:
        # chunk_overlap: the locator starts in the last paragraph of § 9.1 but most of it is § 9.2.
        start = PAGE["text"].index("including lost profits.")
        end = PAGE["text"].index("wilful misconduct by either party.") + len(
            "wilful misconduct by either party."
        )
        assert start < section("s9-2")["start"] < end
        record = {
            "id": "c-ov",
            "knowledge_id": "k-msa",
            "content": "...",
            "source_locators": [
                {"type": "text", "start": start, "end": end},
                {"type": "pdf", "page": 1},
            ],
        }
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([record])
        citation = await resolver.resolve("c-ov", "MSA", FetchRecorder())
        assert citation is not None and citation.url.endswith("#s9-2")
        assert "lost profits" not in citation.quote and citation.quote.startswith("The aggregate liability")

    async def test_multiple_locators_are_summed(self) -> None:
        a = span_of("Neither party is liable for indirect or consequential damages, including lost profits.")
        b = span_of("This agreement runs")
        record = {
            "id": "c",
            "knowledge_id": "k-msa",
            "source_locators": [
                {"type": "text", "start": b[0], "end": b[1]},
                {"type": "text", "start": a[0], "end": a[1]},
            ],
        }
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([record])
        citation = await resolver.resolve("c", "MSA", FetchRecorder())
        assert citation is not None and citation.url.endswith("#s9-1")

    async def test_start_at_end_at_fallback(self) -> None:
        start, end = span_of("This agreement runs for three years")
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([{"id": "c", "knowledge_id": "k-msa", "start_at": start, "end_at": end}])
        citation = await resolver.resolve("c", "MSA", FetchRecorder())
        assert citation is not None and citation.url.endswith("#s10")

    async def test_find_text_fallback_when_positions_are_unusable(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs(
            [
                {
                    "id": "c",
                    "knowledge_id": "k-msa",
                    "start_at": 0,
                    "end_at": 10**6,
                    "content": "The cap does not apply to breaches\n  of confidentiality",
                }
            ]
        )
        citation = await resolver.resolve("c", "MSA", FetchRecorder())
        assert citation is not None and citation.url.endswith("#s9-2")

    async def test_page_url_when_section_unknown(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs(
            [
                {
                    "id": "c",
                    "knowledge_id": "k-msa",
                    "content": "text that is nowhere in the page",
                }
            ]
        )
        citation = await resolver.resolve("c", "MSA", FetchRecorder())
        assert citation is not None
        assert citation.url == f"{SITE}contracts/msa/" and citation.section_id == ""

    async def test_unknown_knowledge_uses_metadata_page_url(self) -> None:
        start, end = span_of("This agreement runs")
        base = {
            "id": "c",
            "knowledge_id": "k-new",
            "source_locators": [{"type": "text", "start": start, "end": end}],
        }
        same_text = {
            **base,
            "metadata": {"page_url": "contracts/msa/", "sha256": PAGE["sha256"]},
        }
        other_text = {
            **base,
            "id": "d",
            "metadata": {"page_url": "contracts/msa/", "sha256": "0" * 64},
        }
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([same_text, other_text])
        first = await resolver.resolve("c", "MSA", FetchRecorder())
        second = await resolver.resolve("d", "MSA", FetchRecorder())
        assert first is not None and first.url.endswith("#s10")
        assert second is not None and second.url == f"{SITE}contracts/msa/"  # offsets untrusted

    async def test_other_version_is_located_by_content_not_offsets(self) -> None:
        """A retired id (or one kept after a failed re-parse) has offsets of old text."""
        old_text = "# T\n\n## A {#a}\n\n" + "old alpha clause text.\n" * 40 + "\n## B {#b}\n\nBravo body\n"
        new_text = "# T\n\n## A {#a}\n\nshort.\n\n## B {#b}\n\nBravo body\n\n## C {#c}\n\n" + (
            "charlie text.\n" * 200
        )
        page = make_page("p.md", new_text)
        store = AnchorStore(
            SITE,
            KB,
            {"old": {"src": "p.md", "sha256": "f" * 64, "retired": True}},
            {"p.md": page},
        )
        b = old_text.index("## B")
        stale = {"type": "text", "start": b, "end": b + 30}
        rows = [
            {
                "id": "found",
                "knowledge_id": "old",
                "content": "## B {#b}\n\nBravo body",
                "source_locators": [stale],
                "start_at": b,
                "end_at": b + 30,
            },
            {
                "id": "gone",
                "knowledge_id": "old",
                "content": "old alpha clause text.",
                "source_locators": [stale],
            },
        ]
        resolver = CitationResolver(store, SITE)
        resolver.add_refs(rows)
        found = await resolver.resolve("found", "T", FetchRecorder())
        gone = await resolver.resolve("gone", "T", FetchRecorder())
        assert found is not None and found.url == f"{SITE}p/#b" and found.quote == "Bravo body"
        assert gone is not None and gone.url == f"{SITE}p/"  # no longer in the page

    async def test_unique_content_beats_locators_that_miss_it(self) -> None:
        start, end = span_of("Neither party is liable")
        drifted = ref("c", "This agreement runs for three years from the effective date.")
        drifted["source_locators"] = [{"type": "text", "start": start, "end": end}]
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([drifted])
        citation = await resolver.resolve("c", "MSA", FetchRecorder())
        assert citation is not None and citation.url.endswith("#s10")

    @pytest.mark.parametrize(
        "page_url",
        [
            "https://evil.example/contracts/msa/",
            "https://docs.example.evil.com/x/",
            "javascript:alert(1)//",
            "//evil.example/x",
            "contracts/<script>/",
            "../outside/",
            "/contracts/msa/",
        ],
    )
    async def test_url_allowlist(self, page_url: str) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs([{"id": "c", "knowledge_id": "k-gone", "metadata": {"page_url": page_url}}])
        assert await resolver.resolve("c", "MSA", FetchRecorder()) is None

    async def test_store_site_url_differing_from_configured_site_is_used_for_links(
        self,
    ) -> None:
        resolver = CitationResolver(STORE, "https://docs.other/")
        resolver.add_refs([ref("c", "This agreement runs")])
        citation = await resolver.resolve("c", "MSA", FetchRecorder())
        assert citation is not None and citation.url == "https://docs.other/contracts/msa/#s10"

    async def test_references_event_replaces_previous_list(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.set_references([ref("old", "This agreement runs")])
        resolver.set_references([ref("new", "This agreement runs")])
        fetch = FetchRecorder()
        assert await resolver.resolve("old", "MSA", fetch) is None
        assert fetch.calls == ["old"]
        assert await resolver.resolve("new", "MSA", fetch) is not None

    async def test_same_section_shares_number(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs(
            [
                ref("a", "The aggregate liability"),
                ref("b", "The cap does not apply"),
                ref("c", "Neither party is liable"),
            ]
        )
        citations = [await resolver.resolve(cid, "MSA", FetchRecorder()) for cid in "abc"]
        assert [c.n if c else None for c in citations] == [1, 1, 2]

    async def test_fetch_errors_and_bad_ids_resolve_to_none(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        failing = FetchRecorder(error=RuntimeError("boom"))
        assert await resolver.resolve("c-1", "MSA", failing) is None
        assert await resolver.resolve("../etc/passwd", "MSA", failing) is None
        assert failing.calls == ["c-1"]

    async def test_fetch_budget_bounds_upstream_calls(self) -> None:
        resolver = CitationResolver(STORE, SITE, max_fetches=2)
        fetch = FetchRecorder()
        for i in range(5):
            await resolver.resolve(f"c-{i}", "MSA", fetch)
        assert len(fetch.calls) == 2


# --------------------------------------------------------------------------- rewriter


class TestRewriter:
    def resolver(self) -> CitationResolver:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs(
            [
                ref("cap-1", "The aggregate liability"),
                ref("cap-2", "The cap does not apply"),
                ref("excl", "Neither party is liable"),
            ]
        )
        return resolver

    async def feed_all(self, rewriter: CitationRewriter, parts: list[str]) -> list[Event]:
        events: list[Event] = []
        for part in parts:
            events += await rewriter.feed(part)
        return events + await rewriter.flush()

    async def test_tag_split_across_deltas(self) -> None:
        rewriter = CitationRewriter(self.resolver(), FetchRecorder())
        text = f"Liability is capped{kb('cap-1')}."
        cut = text.index("chunk_id") + 4
        events = await self.feed_all(rewriter, [text[:12], text[12:cut], text[cut:]])
        assert "<" not in texts(events)
        assert texts(events) == "Liability is capped[1]."
        kinds = [e.type for e in events]
        assert kinds.index("citation") < max(
            i for i, e in enumerate(events) if "[1]" in e.data.get("text", "")
        )
        assert rewriter.answer == "Liability is capped[1]."

    async def test_stable_numbering_and_single_announcement(self) -> None:
        rewriter = CitationRewriter(self.resolver(), FetchRecorder())
        text = f"A{kb('cap-1')} B{kb('excl')} C{kb('cap-2')} D{kb('cap-1')}{kb('cap-2')}"
        events = await self.feed_all(rewriter, [text])
        citations = [e.data for e in events if e.type == "citation"]
        assert [c["n"] for c in citations] == [1, 2]
        assert set(citations[0]) == {"n", "url", "page_title", "section_title", "quote", "status"}
        assert texts(events) == "A[1] B[2] C[1] D[1]"
        assert rewriter.answer == "A[1] B[2] C[1] D[1]"
        assert [c["n"] for c in rewriter.citations()] == [1, 2]

    async def test_web_and_unknown_tags_are_stripped(self) -> None:
        rewriter = CitationRewriter(self.resolver(), FetchRecorder())
        text = 'See<web url="https://x.example" title="X" /> this<ref id="chunk://1"/>' + kb("nope") + "."
        events = await self.feed_all(rewriter, [text])
        assert texts(events) == "See this."
        assert not [e for e in events if e.type == "citation"]
        assert rewriter.unresolved == ["nope"]

    async def test_shared_number_keeps_the_announced_citation(self) -> None:
        rewriter = CitationRewriter(self.resolver(), FetchRecorder())
        events = await self.feed_all(rewriter, [f"Capped{kb('cap-1')}. Except{kb('cap-2')}."])
        live = [e.data for e in events if e.type == "citation"]
        assert len(live) == 1 and live == rewriter.citations()
        assert live[0]["quote"].startswith("The aggregate liability")

    async def test_unresolved_tag_is_marked_in_the_final_answer(self) -> None:
        rewriter = CitationRewriter(self.resolver(), FetchRecorder())
        events = await self.feed_all(rewriter, [f"Claim{kb('nope')}{kb('nope2')} and cap{kb('cap-1')}."])
        assert texts(events) == "Claim and cap[1]."
        assert rewriter.answer == f"Claim{UNLINKED_MARKER} and cap[1]."

    async def test_each_tag_is_resolved_for_the_claim_it_follows(self) -> None:
        resolver = CitationResolver(STORE, SITE)
        resolver.add_refs(
            [
                exact(
                    "wide",
                    "Neither party is liable",
                    "wilful misconduct by either party.",
                )
            ]
        )
        rewriter = CitationRewriter(resolver, FetchRecorder())
        events = await self.feed_all(
            rewriter,
            [
                (
                    "Lost profits and consequential damages are excluded"
                    f"{kb('wide')}. Liability is capped at the fees paid in the twelve months"
                    f" preceding the claim{kb('wide')}."
                ),
            ],
        )
        urls = [e.data["url"] for e in events if e.type == "citation"]
        assert urls == [f"{SITE}contracts/msa/#s9-1", f"{SITE}contracts/msa/#s9-2"]
        assert rewriter.answer.endswith(
            "excluded[1]. Liability is capped at the fees paid in the twelve months preceding the claim[2]."
        )

    async def test_resolve_pending_after_late_refs(self) -> None:
        resolver = self.resolver()
        rewriter = CitationRewriter(resolver, FetchRecorder())
        events = await self.feed_all(rewriter, [f"Term{kb('late')} and cap{kb('cap-1')}."])
        assert texts(events) == "Term and cap[1]."
        resolver.add_refs([ref("late", "This agreement runs")])
        late = await rewriter.resolve_pending()
        assert [(e.type, e.data["n"]) for e in late] == [("citation", 2)]
        assert rewriter.answer == "Term[2] and cap[1]."
        assert rewriter.unresolved == []


# --------------------------------------------------------------------------- quotes and claims


@pytest.mark.parametrize(
    ("markdown_text", "expected"),
    [
        (
            '!!! warning "Fictional"\n    Not legal advice.',
            "Fictional: Not legal advice.",
        ),
        (
            "See [the Master Services\nAgreement](../contracts/msa.md#s2).",
            "See the Master Services Agreement.",
        ),
        ("Capped at **100 % of the\nFees** paid.", "Capped at 100 % of the Fees paid."),
        ("```text\nTo: Supplier\n```", "To: Supplier"),
        ("- item one\n- item `two`\n> quoted", "item one item two quoted"),
        ("| A | B |\n|---|---|\n| 1 | 2 |", "A B 1 2"),
        (
            "## § 9 Heading {#s9}\n\nBody <small>text</small> ![logo](x.png).",
            "Body text .",
        ),
        ("snake_case_name stays", "snake_case_name stays"),
    ],
)
def test_plain_text_strips_markdown(markdown_text: str, expected: str) -> None:
    assert plain_text(markdown_text) == expected


def test_excerpt_cuts_at_words_and_centres_on_the_claim() -> None:
    text = " ".join(f"Word{i}" for i in range(200)) + " the cap is EUR 500,000 here " + "tail " * 100
    short = excerpt(text, ("eur", "500", "000"), limit=80)
    assert short.startswith("…") and short.endswith("…") and "EUR 500,000" in short
    assert len(short) <= 82 and all(
        w.startswith(("Word", "the", "cap", "is", "EUR", "500", "here", "tail", "…")) for w in short.split()
    )
    assert excerpt("lower-case start of a sentence.") == "…lower-case start of a sentence."
    assert excerpt("Short.") == "Short."
    tail_focus = excerpt("Intro sentence here. " * 30 + "The cap is EUR 500,000.", ("eur", "500"), 80)
    assert tail_focus.startswith("…") and tail_focus.endswith("The cap is EUR 500,000.")
    assert excerpt("First. Then the claim words here and more text.", ("claim", "words"), 30) == (
        "…Then the claim words here and…"
    )
    assert excerpt(text, limit=40).startswith("Word0 ")


@pytest.mark.parametrize(
    ("text", "claim"),
    [
        ("Intro. The cap is EUR 500,000.", "The cap is EUR 500,000."),
        ("Intro.\n- **Cap:** EUR 500,000 ", "- **Cap:** EUR 500,000"),
        ("First sentence. Second one ", "Second one"),
        ("", ""),
        ("...  ", ""),
    ],
)
def test_claim_before(text: str, claim: str) -> None:
    assert claim_before(text) == claim


@pytest.mark.parametrize(
    "sentence",
    [
        (
            "I medfør af § 56, stk. 1, jf. § 48, stk. 2, i lov om arbejdsskadesikring, jf. lovbekendtgørelse"
            " nr. 154 af 7. marts 2006 som ændret bl.a. ved lov nr. 1538 af 20. december 2006, fastsættes:"
        ),
        "Bekendtgørelsen træder i kraft den 1. januar 2008.",
        (
            "Ved fravigelser i henhold til § 65d, stk. 3, i lov om arbejdsskadesikring finder kravet om"
            " noteoplysning i denne lovs § 65b, stk. 3, 2. pkt., anvendelse."
        ),
        (
            "Opfyldning på søterritoriet kræver Kystdirektoratets tilladelse efter kystbeskyttelsesloven"
            " (lbk. nr. 78 af 19/01/2017 af lov om kystbeskyttelse)."
        ),
        "Dette direktiv respekterer de principper, som anerkendes i bl.a. Den Europæiske Unions charter.",
        "Det er ikke muligt; sådan at forstå at f.eks. UN 2810 ikke kun er kræftfremkaldende.",
        "Formanden kan dog bestemme, at mundtlig forhandling skal finde sted, jf. kap. 5.",
        "Jf. § 2, stk. 1, i lov om landbrugsejendomme.",
        "Ordningen gælder pr. 1. januar 2027 fra kl. 12.",
        "Se art. 3 og pkt. 1 i bilaget, dvs. Kommissionens liste i kap. IV.",
    ],
)
def test_claim_is_the_whole_danish_sentence(sentence: str) -> None:
    assert claim_before(f"Reglen gælder. {sentence} ") == sentence


@pytest.mark.parametrize(
    "previous",
    [
        "Stk. 1-4 gælder tilsvarende for skattepligtige omfattet af § 2, stk. 1, litra a.",
        "Afgørelsen træffes efter § 6, stk. 5, nr. 1.",
        "Der gælder en undtagelse, jf. § 65b, stk. 3, 2. pkt.",
        "Beløbet er højst 500 kr.",
        "Loven gælder for anlæg m.v.",
        "Fristen løber fra den 1. januar 2009.",
    ],
)
def test_claim_ends_at_a_danish_sentence_end(previous: str) -> None:
    assert claim_before(f"{previous} Administrator kan indhente oplysninger.") == (
        "Administrator kan indhente oplysninger."
    )


def test_excerpt_does_not_start_inside_a_danish_abbreviation() -> None:
    text = "Indledning om noget andet. " * 5 + "Efter § 8, stk. 3, nr. 1, gælder kravet om sikkerhed."
    text += " Mere tekst følger her." * 5
    assert excerpt(text, ("kravet", "om"), 80).startswith("…Efter § 8, stk. 3, nr. 1, gælder kravet")


ANKE = """# Bekendtgørelse om ankenævnet

## § 11 {#p11}

Sagsforberedelse og votering ved ankenævnet er skriftlig.

## § 12 {#p12}

Et medlem, der har været fraværende fra nævnets møder i over 6 måneder, skal udtræde af nævnet.

## § 13 {#p13}

Formanden kan undtagelsesvist bestemme, at mundtlig forhandling skal finde sted, jf. kap. 5.
"""


async def test_danish_answer_cites_the_provision_its_sentence_rests_on() -> None:
    page = make_page("anke.md", ANKE)
    store = AnchorStore(SITE, KB, {"k": {"src": "anke.md", "sha256": page["sha256"]}}, {"anke.md": page})
    resolver = CitationResolver(store, SITE)
    start, end = page["text"].index("Sagsforberedelse"), len(page["text"].rstrip())
    resolver.add_refs(
        [
            {
                "id": "anke",
                "knowledge_id": "k",
                "start_at": start,
                "end_at": end,
                "content": page["text"][start:end],
            }
        ]
    )
    rewriter = CitationRewriter(resolver, FetchRecorder())
    answer = f"Formanden kan bestemme mundtlig forhandling, jf. § 13 og kap. 5{kb('anke')}."
    events = await rewriter.feed(answer) + await rewriter.flush()
    assert [e.data["url"] for e in events if e.type == "citation"] == [f"{SITE}anke/#p13"]


# as legalbot.legoleze writes it: the titles are not in the text
OMBUD_PARTS = {
    "kap4": ("Kapitel 4", 2, "## Kapitel 4\n\n"),
    "p12": ("§ 12", 3, "Enhver kan klage.\n\n"),
    "p13": ("§ 13", 3, "Klagen skal være skriftlig og så vidt muligt begrundet.\n\n"),
    "p13-stk3": ("§ 13, stk. 3", 4, "Klage skal være indgivet, inden et år er gået.\n\n"),
    "p14": ("§ 14", 3, "Sagen kan afvises uden nærmere undersøgelse.\n"),
}


def _ombud_page() -> Page:
    text, sections = "", []
    for section_id, (title, level, part) in OMBUD_PARTS.items():
        bounds = {"start": len(text), "end": len(text) + len(part)}
        sections.append({"id": section_id, "level": level, "title": title, **bounds})
        text += part
    page = {"src": "o.md", "page_url": "o/", "title": "O", "upload_name": "o.md", "text": text}
    return cast(Page, page | {"sha256": "x", "sections": sections})


@pytest.mark.parametrize(
    ("claim", "section_id"),
    [
        ("Fristen på 1 år står i § 13, stk. 3 i loven (LBK nr. 349 af 22/03/2013).", "p13-stk3"),
        ("Det står i § 12 i loven.", "p12"),
        ("Det står i § 12 a.", "p13"),
        ("Det står i § 12, stk. 2.", "p13"),
        ("Det følger af § 12, jf. § 14.", "p13"),
    ],
)
async def test_a_sentence_that_names_its_provision_links_to_it(claim: str, section_id: str) -> None:
    page = _ombud_page()
    store = AnchorStore(SITE, KB, {"k": {"src": "o.md", "sha256": "x"}}, {"o.md": page})
    resolver = CitationResolver(store, SITE)
    text = page["text"]
    resolver.add_refs([{"id": "o", "knowledge_id": "k", "start_at": 0, "end_at": len(text), "content": text}])
    citation = await resolver.resolve("o", "", FetchRecorder(), claim)
    assert citation is not None and citation.section_id == section_id


LAW_TITLES = {
    "kap3": ("Kapitel 3 – Fælles bestemmelser", 2),
    "p3": ("§ 3", 3),
    "p3-stk1": ("§ 3, stk. 1", 4),
    "p3-stk2": ("§ 3, stk. 2", 4),
    "p3-stk2-nr10": ("§ 3, stk. 2, nr. 10", 5),
    "p3-stk2-nr11": ("§ 3, stk. 2, nr. 11", 5),
    "p3-stk3": ("§ 3, stk. 3", 4),
    "p4c": ("§ 4 c", 3),
    "p4c-stk1": ("§ 4 c, stk. 1", 4),
    "p4c-stk4": ("§ 4 c, stk. 4", 4),
    "kap4": ("Kapitel 4 – Andre bestemmelser", 2),
    "p21": ("§ 21", 3),
    "p21-stk1": ("§ 21, stk. 1", 4),
    "p21-stk2": ("§ 21, stk. 2", 4),
    "p64": ("§ 64", 3),
    "p64-stk1": ("§ 64", 4),
    "p64-stk1-nr6": ("§ 64, nr. 6", 5),
}
STATUS = "Teksten er som udstedt og er ændret af 2 senere ændringslove, som ikke er indarbejdet."


def _law() -> tuple[AnchorStore, dict[str, tuple[int, int]]]:
    """An act as legalbot.legoleze maps it, and the span of each section."""
    text, sections = "", []
    for section_id, (title, level) in LAW_TITLES.items():
        part = f"Ord{section_id.replace('-', '')} i teksten.\n\n"
        bounds = {"start": len(text), "end": len(text) + len(part)}
        sections.append({"id": section_id, "level": level, "title": title, **bounds})
        text += part
    act = {"short_title": "L", "document_type": "Lov", "number": "LOV nr. 1", "date": "", "status": STATUS}
    head = {"src": "l.md", "page_url": "l/", "title": "L", "upload_name": "l.md", "text": text}
    page = cast(Page, head | {"sha256": "x", "sections": sections, "act": act})
    store = AnchorStore(SITE, KB, {"k": {"src": "l.md", "sha256": "x"}}, {"l.md": page})
    return store, {s["id"]: (s["start"], s["end"]) for s in page["sections"]}


def _law_resolver(**chunks: tuple[str, str]) -> CitationResolver:
    """Refs by chunk id, each holding the text from its first to its last section."""
    store, spans = _law()
    resolver = CitationResolver(store, SITE)
    for chunk_id, (first, last) in chunks.items():
        start, end = spans[first][0], spans[last][1]
        content = store.pages["l.md"]["text"][start:end]
        resolver.add_refs(
            [{"id": chunk_id, "knowledge_id": "k", "start_at": start, "end_at": end, "content": content}]
        )
    return resolver


WHOLE = ("kap3", "p64-stk1-nr6")


@pytest.mark.parametrize(
    ("chunk", "claim", "section_id"),
    [
        # one name, a wider source: the exact provision
        (("p4c", "p4c-stk4"), "Det står i § 4 c, stk. 4 i tv-overvågningsloven.", "p4c-stk4"),
        (
            ("kap3", "p3-stk3"),
            "Det står i § 3, stk. 1 i bekendtgørelsen (BEK nr. 11 af 16/12/2026).",
            "p3-stk1",
        ),
        (WHOLE, "**Undtagelserne, § 21, stk. 2:** Retten til udsættelse gælder ikke, hvis", "p21-stk2"),
        (WHOLE, "Det omfatter også regnskaber (§ 64, stk. 1, nr. 6).", "p64-stk1-nr6"),
        # one name, a narrower source: the provision named, not the part of it that was found
        (("p21-stk2", "p21-stk2"), "En ægtefælle har ret til separation (§ 21 i ægteskabsloven).", "p21"),
        (("p3-stk2-nr11", "p3-stk2-nr11"), "Er varen delt, tæller den sidste (§ 3, stk. 2).", "p3-stk2"),
        (("p64-stk1", "p64-stk1"), "Reglerne kan ikke fraviges til skade for lejeren (§ 64).", "p64-stk1"),
        # several names: the smallest provision that holds them all
        (("p3-stk1", "p3-stk1"), "Udbetaling sker den sidste bankdag, jf. § 3, stk. 1 og 2.", "p3"),
        (("p3-stk2-nr10", "p3-stk2-nr10"), "Det samme gælder løn (§ 3, stk. 2, nr. 10 og 11).", "p3-stk2"),
        (
            ("p3-stk1", "p3-stk1"),
            (
                "Efter § 3, stk. 1 i ansættelsesbevisloven skal oplysningerne i stk. 2, nr. 1-5, 7 og 10-12"
                " gives senest 7 kalenderdage efter ansættelsens begyndelse."
            ),
            "p3",
        ),
        # the closing parenthesis is the source, the other provisions are what it is about
        (WHOLE, "Kommunen kan give dispensationer efter § 3, stk. 1 (§ 21).", "p21"),
        (WHOLE, "Det gælder, medmindre undtagelsen i stk. 4 gælder (§ 3, stk. 3).", "p3-stk3"),
        (("p21-stk1", "p21-stk1"), "Klageinstans er nævnet (§ 4 c, stk. 1 og § 21, stk. 1).", "p21-stk1"),
        # the source does not belong to what is named, or the page does not have it: as before
        (("p21-stk2", "p21-stk2"), "Det står i § 3, stk. 1.", "p21-stk2"),
        (("p21-stk2", "p21-stk2"), "Det står i § 21, stk. 9.", "p21-stk2"),
        (("p21-stk2", "p21-stk2"), "Det følger af § 21 a.", "p21-stk2"),
        (("p21-stk2", "p21-stk2"), "Fristen er 2 uger efter § 21, stk. 2, og 3 uger ellers.", "p21-stk2"),
    ],
)
async def test_the_link_follows_the_names_in_the_sentence(
    chunk: tuple[str, str], claim: str, section_id: str
) -> None:
    citation = await _law_resolver(c=chunk).resolve("c", "", FetchRecorder(), claim)
    assert citation is not None and citation.section_id == section_id


@pytest.mark.parametrize(
    "sentence",
    [
        f'**Om teksten (LBK nr. 433 af 22/04/2014):** "{STATUS}"',
        f'Status for byggeloven (LBK nr. 1178 af 23/09/2016): "{STATUS.replace("2", "11")}"',
        "Loven er ændret af 2 senere ændringslove.",
    ],
)
async def test_a_status_sentence_gets_no_marker(sentence: str) -> None:
    rewriter = CitationRewriter(_law_resolver(c=("p21-stk1", "p21-stk1")), FetchRecorder())
    events = await rewriter.feed(f"{sentence} {kb('c')}{kb('nope')}") + await rewriter.flush()
    assert [e.type for e in events] == ["delta"] and rewriter.answer == f"{sentence} "
    assert rewriter.citations() == [] and rewriter.unresolved == []


async def test_an_acts_own_warning_gets_no_marker() -> None:
    store, _ = _law()
    store.pages["l.md"]["act"]["status"] = "Ophæves 01-07-2027"
    rewriter = CitationRewriter(CitationResolver(store, SITE), FetchRecorder())
    await rewriter.feed(f'Om loven: "Ophæves 01-07-2027". {kb("c")}')
    assert rewriter.unresolved == []


async def test_a_sentence_after_the_status_keeps_its_marker() -> None:
    rewriter = CitationRewriter(_law_resolver(c=WHOLE), FetchRecorder())
    await rewriter.feed(f'Om teksten: "{STATUS}" Klagefristen står i § 21, stk. 1. {kb("c")}')
    assert rewriter.answer.endswith("§ 21, stk. 1. [1]")
    assert [c["section_title"] for c in rewriter.citations()] == ["§ 21, stk. 1"]


async def test_a_marker_is_not_printed_twice_in_a_row() -> None:
    resolver = _law_resolver(a=("p21-stk1", "p21-stk1"), b=("p21-stk2", "p21-stk2"))
    rewriter = CitationRewriter(resolver, FetchRecorder())
    sentence = "- Der gælder en forudgående orientering med 2 ugers frist (§ 21)."
    events = await rewriter.feed(f"{sentence} {kb('a')} {kb('b')}\n\nNæste. {kb('a')}")
    assert rewriter.answer.count("[1]") == 1 and "[1]" in rewriter.answer
    assert texts(events) == rewriter.answer
