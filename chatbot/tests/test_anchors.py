"""Tests for legalbot.anchors against a real Zensical build of the PoC docs site."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from itertools import pairwise
from pathlib import Path
from typing import Any

import pytest

from legalbot import anchors
from legalbot.anchors import (
    AnchorMismatch,
    AnchorStore,
    ConfigError,
    Page,
    Section,
    build_anchor_map,
    deep_link,
    find_text,
    find_text_spans,
    load_site_config,
    merge_spans,
    page_url_for,
    scan_headings,
    section_extent,
    section_for_offset,
    section_for_span,
    section_for_spans,
    section_overlaps,
    section_parents,
    toc_headings,
    upload_text,
)

DOCS_SITE = Path(__file__).resolve().parents[1] / "docs-site"


@pytest.fixture(scope="module")
def site(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A fresh strict Zensical build of a temporary copy of docs-site/."""
    pytest.importorskip("zensical")
    root = tmp_path_factory.mktemp("docs-site")
    shutil.copy(DOCS_SITE / "zensical.toml", root / "zensical.toml")
    shutil.copytree(DOCS_SITE / "docs", root / "docs")
    subprocess.run(
        [sys.executable, "-m", "zensical", "build", "--strict", "--clean"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    return root


@pytest.fixture(scope="module")
def anchor_map(site: Path) -> dict[str, Any]:
    return build_anchor_map(site / "docs", site / "site", None, site / "zensical.toml")


def _page(anchor_map: dict[str, Any], src: str) -> Page:
    page: Page = next(p for p in anchor_map["pages"] if p["src"] == src)
    return page


def sid(section: Section | None) -> str | None:
    return section["id"] if section else None


def src_of(page: Page | None) -> str | None:
    return page["src"] if page else None


def _ids(page: Page) -> list[str]:
    return [s["id"] for s in page["sections"]]


def _location(page: Page, section: Section) -> str:
    return f"{page['page_url']}#{section['id']}" if section["id"] else page["page_url"]


# --------------------------------------------------------------------------- real build


def test_every_heading_maps_to_search_json(site: Path, anchor_map: dict[str, Any]) -> None:
    items = json.loads((site / "site" / "search.json").read_text("utf-8"))["items"]
    produced = [_location(p, s) for p in anchor_map["pages"] for s in p["sections"]]
    assert len(produced) == len(set(produced))
    assert set(produced) == {item["location"] for item in items}
    assert {p["src"] for p in anchor_map["pages"]} == {
        "index.md",
        "contracts/msa.md",
        "contracts/dpa.md",
        "contracts/nda/index.md",
        "policies/sla.md",
        "amendments/amendment-1.md",
        "da/saerlige-vilkaar.md",
    }


def test_map_header(anchor_map: dict[str, Any]) -> None:
    assert anchor_map["version"] == 1
    assert anchor_map["site_url"] == "https://docs.example/"
    assert anchor_map["built_at"]


def test_page_urls_follow_directory_urls(anchor_map: dict[str, Any]) -> None:
    assert _page(anchor_map, "index.md")["page_url"] == ""
    assert _page(anchor_map, "contracts/msa.md")["page_url"] == "contracts/msa/"
    assert _page(anchor_map, "contracts/nda/index.md")["page_url"] == "contracts/nda/"
    assert _page(anchor_map, "contracts/nda/index.md")["upload_name"] == "contracts/nda/index.md"


def test_tricky_generated_ids(anchor_map: dict[str, Any]) -> None:
    msa = _ids(_page(anchor_map, "contracts/msa.md"))
    # duplicate headings get Python-Markdown's _N suffix
    assert msa.count("definitions") == 1 and "definitions_1" in msa
    # "§ 3.2" and "3.2" both slug to 32-...; the second one is deduplicated
    assert msa.index("32-service-levels") < msa.index("32-service-levels_1")
    # em dash dropped by the default slugify
    assert "drafting-notes-cross-reference-table" in msa
    # explicit attr_list ids win
    assert {"s9-2", "s9-3", "s9-4"} <= set(msa)
    da = _ids(_page(anchor_map, "da/saerlige-vilkaar.md"))
    # default slugify is ASCII-only: Ø and æ disappear
    assert "vrige-bestemmelser" in da
    assert "srlige-forhold-for-kommuner" in da


def test_first_section_is_bare_page_url(anchor_map: dict[str, Any]) -> None:
    for page in anchor_map["pages"]:
        first = page["sections"][0]
        assert (first["id"], first["level"], first["start"]) == ("", 1, 0)
        assert first["title"] == page["title"]
    assert _page(anchor_map, "contracts/msa.md")["title"] == "Master Services Agreement"


def test_offsets_slice_back_to_heading_text(anchor_map: dict[str, Any]) -> None:
    for page in anchor_map["pages"]:
        text = page["text"]
        sections = page["sections"]
        assert sections[-1]["end"] == len(text)
        for prev, nxt in pairwise(sections):
            assert prev["end"] == nxt["start"]
        for section in sections:
            heading_line = text[section["start"] :].lstrip("\n").split("\n", 1)[0]
            assert heading_line.startswith("#" * section["level"] + " ")
            assert section["title"] in heading_line


def test_specific_section_span(anchor_map: dict[str, Any]) -> None:
    msa = _page(anchor_map, "contracts/msa.md")
    cap = next(s for s in msa["sections"] if s["id"] == "s9-2")
    body = msa["text"][cap["start"] : cap["end"]]
    assert body.startswith("### § 9.2 Cap on Liability {#s9-2}")
    assert "100 % of the Fees" in body
    assert "§ 9.3" not in body.split("\n", 1)[0]
    assert "### § 9.3" not in body


def test_fenced_code_hash_line_is_not_a_heading(anchor_map: dict[str, Any]) -> None:
    msa = _page(anchor_map, "contracts/msa.md")
    assert all("NOTICE UNDER" not in s["title"] for s in msa["sections"])
    offset = msa["text"].index("# NOTICE UNDER MSA § 11")
    assert sid(section_for_offset(msa, offset)) == "s11"


def test_text_is_exact_upload(site: Path, anchor_map: dict[str, Any]) -> None:
    index = _page(anchor_map, "index.md")
    assert not index["text"].lstrip().startswith("---")
    assert "description:" not in index["text"]
    for page in anchor_map["pages"]:
        assert page["sha256"] == hashlib.sha256(page["text"].encode("utf-8")).hexdigest()
        assert page["text"] == upload_text((site / "docs" / page["src"]).read_bytes())


def test_mismatch_lists_every_miss(site: Path, tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    shutil.copytree(site / "docs", docs)
    sla = docs / "policies" / "sla.md"
    sla.write_text(sla.read_text("utf-8") + "\n## § 6 New clause {#sla-6}\n\nText.\n", "utf-8")
    msa = docs / "contracts" / "msa.md"
    msa.write_text(msa.read_text("utf-8").replace("{#s9-2}", "{#s9-2-renamed}"), "utf-8")
    with pytest.raises(AnchorMismatch) as exc:
        build_anchor_map(docs, site / "site", None, site / "zensical.toml")
    misses = "\n".join(exc.value.misses)
    assert "policies/sla/#sla-6" in misses
    assert "contracts/msa/#s9-2-renamed" in misses
    assert "contracts/msa/#s9-2'" in misses  # search.json section left without a heading


def test_cli_writes_map_and_fails_on_mismatch(
    site: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "build" / "anchor_map.json"
    args = [
        "--docs",
        str(site / "docs"),
        "--site",
        str(site / "site"),
        "--config",
        str(site / "zensical.toml"),
    ]
    assert anchors.main([*args, "--out", str(out), "--site-url", "https://legal.example/kb"]) == 0
    written = json.loads(out.read_text("utf-8"))
    assert written["site_url"] == "https://legal.example/kb/"
    assert len(written["pages"]) == 7

    empty_site = tmp_path / "empty-site"
    empty_site.mkdir()
    (empty_site / "search.json").write_text('{"config": {}, "items": []}', "utf-8")
    args[3] = str(empty_site)
    assert anchors.main([*args, "--out", str(tmp_path / "bad.json")]) == 1
    assert "not in search.json" in capsys.readouterr().err
    assert not (tmp_path / "bad.json").exists()


# --------------------------------------------------------------------------- scanner and config


def test_scanner_skips_fences_and_reads_setext() -> None:
    text = (
        "Title\n=====\n\n"
        "#nospace\n"
        "````md\n# inside\n```\n# still inside\n````\n"
        "~~~\n## tilde inside\n~~~\n\n"
        "Sub\n---\n"
        "    # indented code\n"
        "### Closed ###\n"
    )
    found = [(h.level, h.raw) for h in scan_headings(text)]
    assert found == [(1, "Title"), (1, "nospace"), (2, "Sub"), (3, "Closed")]


def test_scanner_offsets_are_code_points_with_crlf() -> None:
    text = "# Æøå\r\n\r\n## § 2 Næste {#n2}\r\nTekst\r\n"
    headings = scan_headings(text)
    assert [text[h.offset : h.offset + 2] for h in headings] == ["# ", "##"]
    assert headings[1].offset == len("# Æøå\r\n\r\n")


def test_upload_text_strips_bom_and_front_matter() -> None:
    raw = "\ufeff---\ntitle: X\n---\n# Heading\n".encode()
    assert upload_text(raw) == "# Heading\n"
    assert upload_text(b"# No front matter\n---\n") == "# No front matter\n---\n"


def test_upload_text_normalises_line_endings_like_weknora() -> None:
    raw = "\ufeff---\r\ntitle: X\r\n---\r\n# T\r\n\r\n## A\r\nold mac\rline\n".encode()
    assert upload_text(raw) == "# T\n\n## A\nold mac\nline\n"


def test_crlf_source_sections_use_weknora_offsets(tmp_path: Path) -> None:
    """WeKnora chunks the LF-normalised text, so the map must count the same code points."""
    lf = "# T\n\nintro\n\n## A\n\n" + "alpha line.\n" * 80 + "\n## B\n\nbeta text\n"
    config = load_site_config(_write_config(tmp_path, _EXTENSIONS))
    page, problems = anchors.build_page(
        "p.md", lf.replace("\n", "\r\n").encode(), config, config.new_markdown(), {}
    )
    assert not problems and page["text"] == lf
    b_start = lf.index("## B")
    assert sid(section_for_span(page, b_start + 6, b_start + 14)) == "b"


_EXTENSIONS = "[project.markdown_extensions]\nattr_list = {}\ntoc.permalink = true\n"


def test_toc_depth_does_not_hide_deeper_headings(tmp_path: Path) -> None:
    config = load_site_config(_write_config(tmp_path, _EXTENSIONS + "toc.toc_depth = 2\n"))
    page, problems = anchors.build_page(
        "p.md", b"# T\n\n## A\n\n### A1\n\ntext\n", config, config.new_markdown(), {}
    )
    assert not problems and _ids(page) == ["", "a", "a1"]


@pytest.mark.parametrize(
    ("heading", "expected_id"),
    [
        ("## Fees <small>(net)</small>", "fees-net"),
        ("## See [the MSA][msa]", "see-the-msa"),
        ("## See [the MSA](msa.md)", "see-the-msa"),
        ("## Logo ![alt text](x.png) here", "logo-here"),
    ],
)
def test_inline_markup_in_headings_aligns(tmp_path: Path, heading: str, expected_id: str) -> None:
    config = load_site_config(_write_config(tmp_path, _EXTENSIONS))
    text = f"# T\n\n{heading}\n\ntext\n\n[msa]: https://example.com\n"
    page, problems = anchors.build_page("p.md", text.encode(), config, config.new_markdown(), {})
    assert not problems and _ids(page) == ["", expected_id]


def test_scanner_reads_setext_directly_after_setext() -> None:
    text = "Title\n=====\nSub\n---\n\ntext\n"
    assert [(h.level, h.raw) for h in scan_headings(text)] == [(1, "Title"), (2, "Sub")]


def _write_config(tmp_path: Path, body: str) -> Path:
    path = tmp_path / "zensical.toml"
    path.write_text('[project]\nsite_name = "t"\n' + body, "utf-8")
    return path


def test_config_requires_explicit_extensions(tmp_path: Path) -> None:
    with pytest.raises(ConfigError):
        load_site_config(_write_config(tmp_path, ""))


def test_config_normalises_like_zensical(tmp_path: Path) -> None:
    config = load_site_config(
        _write_config(
            tmp_path,
            "use_directory_urls = false\n"
            "[project.markdown_extensions]\nattr_list = {}\n"
            'toc.slugify = { object = "pymdownx.slugs.slugify", kwds = { case = "lower" } }\n'
            "pymdownx.details = {}\n",
        )
    )
    assert config.extensions == [
        "toc",
        "tables",
        "attr_list",
        "pymdownx.details",
        "pymdownx.superfences",
    ]
    assert config.use_directory_urls is False
    assert config.site_url is None
    md = config.new_markdown()
    assert [h.id for h in toc_headings(md, "# Æøå særlige vilkår\n\n## X {#x}\n")] == [
        "æøå-særlige-vilkår",
        "x",
    ]


def test_config_list_form(tmp_path: Path) -> None:
    config = load_site_config(
        _write_config(
            tmp_path,
            'markdown_extensions = ["attr_list", { toc = { permalink = true } }]\n',
        )
    )
    assert config.extensions[:3] == ["toc", "tables", "attr_list"]
    assert config.extension_configs["toc"] == {"permalink": True}


@pytest.mark.parametrize(
    ("src", "directory_urls", "expected"),
    [
        ("index.md", True, ""),
        ("contracts/dpa.md", True, "contracts/dpa/"),
        ("contracts/nda/index.md", True, "contracts/nda/"),
        ("guide/README.md", True, "guide/"),
        ("index.md", False, "index.html"),
        ("contracts/dpa.md", False, "contracts/dpa.html"),
        ("contracts/nda/index.md", False, "contracts/nda/index.html"),
    ],
)
def test_page_url_for(src: str, directory_urls: bool, expected: str) -> None:
    assert page_url_for(src, directory_urls) == expected


# --------------------------------------------------------------------------- runtime helpers


def _synthetic_page() -> Page:
    text = "a" * 10 + "b" * 10 + "c" * 10
    return Page(
        src="x.md",
        page_url="x/",
        title="X",
        upload_name="x.md",
        text=text,
        sha256=hashlib.sha256(text.encode()).hexdigest(),
        sections=[
            Section(id="", level=1, title="X", start=0, end=10),
            Section(id="b", level=2, title="B", start=10, end=20),
            Section(id="c", level=2, title="C", start=20, end=30),
        ],
    )


def test_section_for_span_largest_overlap_and_tie_breaking() -> None:
    page = _synthetic_page()
    assert sid(section_for_span(page, 8, 20)) == "b"  # 2 vs 10 code points
    assert sid(section_for_span(page, 15, 25)) == "b"  # 5 vs 5: tie -> earliest
    assert sid(section_for_span(page, 5, 15)) == ""  # tie with the bare-URL section
    assert sid(section_for_span(page, 0, 30)) == ""  # 10/10/10 -> earliest
    assert sid(section_for_span(page, 21, 21)) == "c"  # empty span -> offset lookup
    assert section_for_span(page, 40, 50) is None


def test_section_for_offset_boundaries() -> None:
    page = _synthetic_page()
    assert sid(section_for_offset(page, 0)) == ""
    assert sid(section_for_offset(page, 9)) == ""
    assert sid(section_for_offset(page, 10)) == "b"
    assert sid(section_for_offset(page, 30)) == "c"
    assert section_for_offset(page, 31) is None
    assert section_for_offset(page, -1) is None


def _clause_page() -> Page:
    """Root intro, ``## 1`` (heading only) with ``### 1.1``/``### 1.2``, ``## 2`` with body.

    Offsets (each section's own text, heading included)::

        root 0-100 | s1 100-110 | s1-1 110-210 | s1-2 210-310 | s2 310-410
    """
    bounds = [("", 1, 0, 100), ("s1", 2, 100, 110), ("s1-1", 3, 110, 210)]
    bounds += [("s1-2", 3, 210, 310), ("s2", 2, 310, 410)]
    text = "x" * 410
    return Page(
        src="c.md",
        page_url="c/",
        title="C",
        upload_name="c.md",
        text=text,
        sha256=hashlib.sha256(text.encode()).hexdigest(),
        sections=[Section(id=i, level=lv, title=i or "C", start=a, end=b) for i, lv, a, b in bounds],
    )


def test_section_parents_and_extent_follow_heading_levels() -> None:
    page = _clause_page()
    assert section_parents(page) == [None, 0, 1, 1, 0]
    by_id = {s["id"]: s for s in page["sections"]}
    assert section_extent(page, by_id["s1"]) == (100, 310)
    assert section_extent(page, by_id["s1-1"]) == (110, 210)
    assert section_extent(page, by_id[""]) == (0, 410)


def test_merge_spans_and_overlaps_count_each_code_point_once() -> None:
    assert merge_spans([(5, 8), (0, 3), (2, 4), (8, 9), (7, 7)]) == [(0, 4), (5, 9)]
    assert section_overlaps(_clause_page(), [(90, 120), (95, 105)]) == [
        (0, 10),
        (1, 10),
        (2, 10),
    ]


@pytest.mark.parametrize(
    ("spans", "expected"),
    [
        ([(120, 200)], "s1-1"),  # inside one section
        ([(100, 310)], "s1"),  # a clause with all its subsections
        (
            [(100, 200)],
            "s1",
        ),  # the heading-only clause plus the start of its first child
        ([(150, 300)], "s1"),  # two siblings: their parent
        (
            [(110, 230)],
            "s1-1",
        ),  # 20 of 120 code points in s1-2 (< 20 %): overlap tail dropped
        ([(190, 310)], "s1-2"),  # the same tail at the start
        (
            [(220, 410)],
            "s2",
        ),  # across clauses: never the root, the larger family wins (100 vs 90)
        ([(250, 370)], "s1-2"),  # 60 vs 60: tie goes to the earlier family
        ([(0, 100)], ""),  # the intro itself
        ([(0, 110)], ""),  # the intro and the ``## 1`` heading: the root dominates
        ([(500, 600)], None),
    ],
)
def test_section_for_spans_picks_the_lowest_common_ancestor(
    spans: list[tuple[int, int]], expected: str | None
) -> None:
    assert sid(section_for_spans(_clause_page(), spans)) == expected


def test_find_text_spans_returns_every_occurrence() -> None:
    page = _synthetic_page()
    page["text"] = "one two\n  three, one two three."
    assert find_text_spans(page, "one two three") == [(0, 15), (17, 30)]
    assert find_text_spans(page, "  ") == []
    assert find_text(page, "two three") == 4


def test_find_text_is_whitespace_insensitive(anchor_map: dict[str, Any]) -> None:
    msa = _page(anchor_map, "contracts/msa.md")
    snippet = "Each party's aggregate liability in each\n Contract Year   is limited"
    offset = find_text(msa, snippet)
    assert offset is not None
    assert msa["text"][offset:].startswith("Each party's aggregate liability")
    assert sid(section_for_offset(msa, offset)) == "s9-2"
    assert find_text(msa, "not in the agreement at all") is None
    assert find_text(msa, "   ") is None


def test_deep_link_percent_encodes_fragment() -> None:
    assert (
        deep_link("https://docs.example/", "contracts/msa/", "s9-2")
        == "https://docs.example/contracts/msa/#s9-2"
    )
    assert deep_link("https://docs.example", "contracts/msa/", "") == "https://docs.example/contracts/msa/"
    assert deep_link("https://docs.example/", "", "how-to-use") == "https://docs.example/#how-to-use"
    assert (
        deep_link("https://docs.example/legal/", "da/saerlige-vilkaar/", "æøå-særlige-vilkår")
        == "https://docs.example/legal/da/saerlige-vilkaar/#%C3%A6%C3%B8%C3%A5-s%C3%A6rlige-vilk%C3%A5r"
    )
    assert deep_link("https://docs.example/", "x/", 'a b"<') == "https://docs.example/x/#a%20b%22%3C"


# --------------------------------------------------------------------------- anchor store


def test_anchor_store_roundtrip_and_lookups(anchor_map: dict[str, Any], tmp_path: Path) -> None:
    pages = {p["src"]: p for p in anchor_map["pages"]}
    msa = pages["contracts/msa.md"]
    store = AnchorStore(
        "https://docs.example",
        "kb-1",
        {
            "k-new": {"src": "contracts/msa.md", "sha256": msa["sha256"]},
            "k-old": {"src": "contracts/msa.md", "sha256": "0" * 64, "retired": True},
        },
        pages,
    )
    path = tmp_path / "anchor_store.json"
    store.save(path)
    loaded = AnchorStore.load(path)
    assert loaded.site_url == "https://docs.example/"
    assert loaded.kb_id == "kb-1"
    assert loaded.page_for_knowledge("k-new") == msa
    assert loaded.page_for_knowledge("k-old") == msa  # retired ids still resolve
    assert loaded.page_for_knowledge("unknown") is None
    assert src_of(loaded.page_for_url("contracts/msa/")) == "contracts/msa.md"
    assert (
        src_of(loaded.page_for_url("https://docs.example/contracts/nda/#nda-5")) == "contracts/nda/index.md"
    )
    assert src_of(loaded.page_for_url("")) == "index.md"
    assert loaded.page_for_url("nope/") is None
    assert list(tmp_path.iterdir()) == [path]  # no temp files left behind


def test_anchor_store_rejects_bad_files(tmp_path: Path) -> None:
    bad_version = tmp_path / "v.json"
    bad_version.write_text(
        json.dumps({"version": 2, "site_url": "x", "kb_id": "k", "knowledge": {}, "pages": {}})
    )
    with pytest.raises(ValueError, match="version"):
        AnchorStore.load(bad_version)
    dangling = tmp_path / "d.json"
    dangling.write_text(
        json.dumps(
            {
                "version": 1,
                "site_url": "x",
                "kb_id": "k",
                "knowledge": {"k1": {"src": "a.md", "sha256": ""}},
                "pages": {},
            }
        )
    )
    with pytest.raises(ValueError, match="k1"):
        AnchorStore.load(dangling)
