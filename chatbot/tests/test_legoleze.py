"""Tests for legalbot.legoleze on texts cut from a real build of the legoleze site."""

from __future__ import annotations

import json
import re
import shutil
from itertools import pairwise
from pathlib import Path

import httpx
import pytest

from legalbot.anchors import AnchorMismatch, AnchorStore, Page, Section, section_for_spans
from legalbot.ingest import Ingestor
from legalbot.legoleze import build_law_page, main
from legalbot.mock.fake_weknora import DEFAULT_API_KEY, create_app
from legalbot.weknora import WeKnoraClient

BUILD = Path(__file__).parent / "fixtures" / "legoleze"
CORPUS = BUILD / "corpus.tsv"
AMENDED = "Teksten er som udstedt og er ændret"


def section(page: Page, id: str) -> Section:
    (found,) = [s for s in page["sections"] if s["id"] == id]
    return found


def text_of(page: Page, id: str) -> str:
    found = section(page, id)
    return page["text"][found["start"] : found["end"]]


@pytest.fixture
def build(tmp_path: Path) -> Path:
    """A copy of the build folder that a test may damage."""
    return shutil.copytree(BUILD, tmp_path / "build")


class TestPage:
    def test_act_is_named_in_title_and_first_line(self) -> None:
        page = build_law_page(BUILD, "lta-2014-433")
        assert page["act"] == {
            "short_title": "Forvaltningsloven",
            "document_type": "Lovbekendtgørelse",
            "number": "LBK nr. 433",
            "date": "2014-04-22",
        }
        assert page["title"] == "Forvaltningsloven (LBK nr. 433 af 22/04/2014)"
        assert page["text"].startswith(f"# {page['title']}\n\nBekendtgørelse af forvaltningsloven\n\n")
        assert page["page_url"] == "dok/lta-2014-433/"

    def test_act_without_a_short_title_drops_the_consolidation_prefix(self) -> None:
        act = build_law_page(BUILD, "lta-2024-1043").get("act")
        assert act and act["short_title"].startswith("Lov om infrastruktur")

    @pytest.mark.parametrize(
        ("boxes", "status"),
        [
            ("", None),
            (
                '!!! warning "Ændret af 1 senere ændringslov. Teksten er som udstedt."',
                f"{AMENDED} af 1 senere ændringslov, som ikke er indarbejdet.",
            ),
            (
                '??? warning "Ændret af 2 senere ændringslove og 1 senere lov. Teksten er som udstedt."',
                f"{AMENDED} af 2 senere ændringslove og 1 senere lov, som ikke er indarbejdet.",
            ),
            (
                '!!! warning "Ændret af 1 senere lov. Teksten er som udstedt."\n\n!!! warning "Ophæves 01-07-2027"',
                f"{AMENDED} af 1 senere lov, som ikke er indarbejdet. Ophæves 01-07-2027.",
            ),
        ],
    )
    def test_warnings_above_the_text_become_the_status(
        self, build: Path, boxes: str, status: str | None
    ) -> None:
        source = build / "docs/dok/lta-2014-433.md"
        content = source.read_text(encoding="utf-8")
        source.write_text(content.replace("## Tekst {", f"{boxes}\n\n## Tekst {{"), encoding="utf-8")
        page = build_law_page(build, "lta-2014-433")
        assert page["act"].get("status") == status
        plain = build_law_page(BUILD, "lta-2014-433")
        assert (page["text"], page["sections"]) == (plain["text"], plain["sections"])

    def test_text_is_plain_and_sections_cover_it(self) -> None:
        for id in ("lta-2011-903", "lta-2014-433", "lta-2017-980", "lta-2024-1043"):
            page = build_law_page(BUILD, id)
            for markup in ("<", "{ #", "[^", "data-search-exclude", "&#"):
                assert markup not in page["text"]
            sections = page["sections"]
            assert sections[0]["id"] == "" and sections[0]["start"] == 0
            assert sections[-1]["end"] == len(page["text"])
            assert all(a["end"] == b["start"] for a, b in pairwise(sections))

    def test_subsections_are_sections_below_their_paragraph(self) -> None:
        page = build_law_page(BUILD, "lta-2014-433")
        assert text_of(page, "p1") == "### § 1.\n\n"
        assert text_of(page, "p1-stk1").startswith("Loven gælder for alle dele af den offentlige")
        assert text_of(page, "p1-stk2").startswith("Stk. 2. Loven gælder desuden")
        assert text_of(page, "p1-stk2-nr1").startswith("1) selvejende institutioner")
        assert section(page, "p1-stk2-nr1")["title"] == "§ 1, stk. 2, nr. 1"
        first, second = section(page, "p1-stk2-nr1"), section(page, "p1-stk2-nr2")
        both = section_for_spans(page, [(first["start"], second["end"])])
        assert both and both["id"] == "p1-stk2"

    def test_text_before_the_first_heading_links_to_the_text_not_the_page_top(self) -> None:
        page = build_law_page(BUILD, "lta-2014-433")
        assert text_of(page, "tekst").startswith("Bekendtgørelse af forvaltningsloven")

    def test_commencement_provisions_name_the_amending_act(self) -> None:
        page = build_law_page(BUILD, "lta-2014-433")
        assert section(page, "ikraft1-p3-stk2")["title"] == "Lov nr. 347 af 6. juni 1991, § 3, stk. 2"

    def test_footnotes_leave_the_sentence_and_get_their_own_section(self) -> None:
        page = build_law_page(BUILD, "lta-2014-433")
        assert "(Aktindsigt i EF-sager) indeholder" in page["text"]
        assert text_of(page, "fn:n1") == "Note 1: Lovændringen vedrører § 14, stk. 1, nr. 3.\n"

    def test_single_subsection_is_cited_as_the_paragraph(self) -> None:
        page = build_law_page(BUILD, "lta-2024-1043")
        assert section(page, "p2-stk1")["title"] == "§ 2"
        nested = section(page, "p2-stk1-nr2-lita-litii")
        assert nested["title"] == "§ 2, nr. 2, litra a, ii"
        assert text_of(page, nested["id"]).startswith("ii) brint og")

    def test_paragraph_range_has_one_section_and_ranges_keep_their_label(self) -> None:
        page = build_law_page(BUILD, "lta-2011-903")
        assert section(page, "p2")["title"] == "§§ 2-6"
        assert "p6" not in {s["id"] for s in page["sections"]}
        assert section(page, "p67-stk1-x2")["title"] == "§ 67, stk. 1-6"
        assert "pr. m² støtteberettiget" in page["text"]

    def test_annex_articles_name_the_annex_and_tables_become_rows(self) -> None:
        page = build_law_page(BUILD, "lta-2017-980")
        assert section(page, "bilag1-artikel-12")["title"] == "Bilag 1, Artikel 12 – Ikrafttræden"
        assert "| Artikel 1 | Artikel 1, litra a) Artikel 1, litra b) |\n" in page["text"]

    def test_clause_after_a_list_belongs_to_the_subsection_not_to_its_last_number(self) -> None:
        page = build_law_page(BUILD, "lta-2024-927")
        clause = page["text"].index("når sådanne naturtyper")
        end = page["text"].index("Stk. 3.")
        found = section_for_spans(page, [(clause, end)])
        assert found and (found["id"], found["title"]) == ("p3-stk2", "§ 3, stk. 2")
        assert text_of(page, "p3-stk2-nr4") == "4) ferske enge og biologiske overdrev,\n\n"
        last_number = section(page, "p3-stk2-nr4")
        both = section_for_spans(page, [(last_number["start"], end)])
        assert both and both["id"] == "p3-stk2"

    def test_list_without_anchors_loses_its_bullets_and_stays_in_the_subsection(self, build: Path) -> None:
        snippet = build / "tekst/dok/lta-2024-927.md"
        source = snippet.read_text(encoding="utf-8")
        snippet.write_text(re.sub(r' id="p3-stk2-nr\d"', "", source), encoding="utf-8")
        text = text_of(build_law_page(build, "lta-2024-927"), "p3-stk2")
        assert "\n\n1) heder,\n\n2) moser" in text and "når sådanne naturtyper" in text


class TestValidation:
    def damage(self, build: Path, old: str, new: str) -> list[str]:
        built = build / "site/dok/lta-2014-433/index.html"
        source = built.read_text(encoding="utf-8")
        assert old in source
        built.write_text(source.replace(old, new), encoding="utf-8")
        with pytest.raises(AnchorMismatch) as caught:
            build_law_page(build, "lta-2014-433")
        return caught.value.misses

    def test_id_missing_in_the_built_page(self, build: Path) -> None:
        misses = self.damage(build, 'id="p1-stk2"', 'id="other"')
        assert misses == ["#p1-stk2 is not in the built page"]

    def test_id_in_front_of_another_text(self, build: Path) -> None:
        misses = self.damage(build, "Loven gælder for alle dele", "Loven gælder ikke for alle dele")
        assert misses == ["#p1-stk1 is followed by another text in the built page"]

    def test_clause_after_a_list_differs_in_the_built_page(self, build: Path) -> None:
        built = build / "site/dok/lta-2024-927/index.html"
        source = built.read_text(encoding="utf-8")
        built.write_text(source.replace("når sådanne", "hvis sådanne"), encoding="utf-8")
        with pytest.raises(AnchorMismatch) as caught:
            build_law_page(build, "lta-2024-927")
        assert caught.value.misses == ["#p3-stk2 is followed by another text in the built page"]

    def test_page_that_does_not_show_the_text(self, build: Path) -> None:
        source = build / "docs/dok/lta-2014-433.md"
        source.write_text(source.read_text(encoding="utf-8").replace("--8<--", ""), encoding="utf-8")
        with pytest.raises(AnchorMismatch, match="does not include"):
            build_law_page(build, "lta-2014-433")


class TestCommand:
    def run(self, build: Path, out: Path, *more: str) -> int:
        return main(["--build", str(build), "--corpus", str(CORPUS), "--out", str(out), *more])

    def test_writes_the_map_of_the_listed_texts(
        self, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        out = tmp_path / "map.json"
        assert self.run(BUILD, out, "--site-url", "https://lov.example") == 0
        written = json.loads(out.read_text(encoding="utf-8"))
        assert written["site_url"] == "https://lov.example/" and written["failed"] == {}
        assert len(written["pages"]) == 4
        assert "texts ok: 4, failed: 0" in capsys.readouterr().out

    def test_failed_text_is_named_and_the_others_are_kept(
        self, build: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        (build / "tekst/dok/lta-2011-903.md").unlink()
        out = tmp_path / "map.json"
        assert self.run(build, out, "--max-failed", "0.25") == 0
        assert self.run(build, out, "--max-failed", "0.2") == 1
        written = json.loads(out.read_text(encoding="utf-8"))
        assert written["failed"] == {"lta-2011-903": ["tekst/dok/lta-2011-903.md is missing"]}
        assert len(written["pages"]) == 3
        assert "failed: lta-2011-903" in capsys.readouterr().err

    async def test_ingested_chunks_resolve_to_the_subsection(self, tmp_path: Path) -> None:
        self.run(BUILD, tmp_path / "map.json")
        app = create_app()
        async with WeKnoraClient(
            "http://weknora.test", DEFAULT_API_KEY, transport=httpx.ASGITransport(app=app)
        ) as client:
            kb = await client.create_kb({"name": "lov", "type": "document"})
            anchor_map = json.loads((tmp_path / "map.json").read_text(encoding="utf-8"))
            store, report = await Ingestor(client, kb["id"], batch_size=3).run(anchor_map, None)
            assert report.ok and len(report.uploaded) == 4 and not report.missing_locators
            by_src = {entry["src"]: kid for kid, entry in store["knowledge"].items()}
            knowledge = await client.get_knowledge(by_src["dok/lta-2014-433.md"])
            amended = await client.get_knowledge(by_src["dok/lta-2011-903.md"])
            chunks = await client.list_chunks(by_src["dok/lta-2014-433.md"], page_size=100)
        assert knowledge and knowledge["custom_metadata"]["number"] == "LBK nr. 433"
        assert "status" not in knowledge["custom_metadata"]
        assert amended and amended["custom_metadata"]["status"] == (
            "Teksten er som udstedt og er ændret af 3 senere ændringslove, som ikke er indarbejdet."
        )
        loaded = AnchorStore(store["site_url"], store["kb_id"], store["knowledge"], store["pages"])
        page = loaded.page_for_knowledge(by_src["dok/lta-2014-433.md"])
        assert page
        assert all(page["text"][c["start_at"] : c["end_at"]] == c["content"] for c in chunks)
        (chunk,) = [c for c in chunks if "2) selvejende institutioner" in c["content"]]
        found = section_for_spans(page, [(chunk["start_at"], chunk["end_at"])])
        assert found and found["title"] == "§ 1, stk. 2"
