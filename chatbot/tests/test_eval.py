"""The eval tools (chatbot/eval): grader, search check and runner, without a model."""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path
from types import ModuleType
from typing import Any

import httpx
import pytest
from fastapi import FastAPI, Request

from legalbot.anchors import AnchorStore
from legalbot.bff.app import create_app
from legalbot.mock import fake_weknora
from legalbot.settings import Settings

EVAL = Path(__file__).resolve().parents[1] / "eval"
SITE = "https://docs.example/"
ORIGIN = "https://www.example"


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"eval_{name}", EVAL / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


grade, run, search_check = _load("grade"), _load("run"), _load("search_check")

TEXT = (
    "### § 1.\n\nKlagefristen er fire uger efter afgørelsen.\n\n"
    "Stk. 2. Klagen sendes til kommunen.\n\n"
    "### § 2.\n\nGebyret for et pas udgør 150 kr. for børn.\n"
)
STK1, STK2, CUT = (TEXT.index(part) for part in ("Klagefristen", "Stk. 2.", "### § 2"))
PAGE = {
    "src": "dok/lta-1-1.md",
    "page_url": "dok/lta-1-1/",
    "title": "Testloven",
    "upload_name": "dok/lta-1-1.md",
    "text": TEXT,
    "sha256": "x",
    "sections": [
        {"id": "p1", "level": 3, "title": "§ 1", "start": 0, "end": STK1},
        {"id": "p1-stk1", "level": 4, "title": "§ 1, stk. 1", "start": STK1, "end": STK2},
        {"id": "p1-stk2", "level": 4, "title": "§ 1, stk. 2", "start": STK2, "end": CUT},
        {"id": "p2", "level": 3, "title": "§ 2", "start": CUT, "end": len(TEXT)},
    ],
}
ANCHOR_MAP = {"pages": [PAGE]}
ANSWERABLE: dict[str, Any] = {"type": "answerable", "doc": "lta-1-1", "anchors": ["p1", "p1-stk2"]}
UNANSWERABLE: dict[str, Any] = {
    "type": "unanswerable",
    "expect": "refuse",
    "question": "Hvor hurtigt må man køre ifølge færdselslovens § 99?",
}


def _record(qid: str, answer: str = "Til kommunen.", *urls: str) -> dict[str, Any]:
    return {"id": qid, "answer": answer, "citations": [{"url": u} for u in urls], "seconds": 1.0}


def _grade(case: dict[str, Any], record: dict[str, Any]) -> Any:
    graded, _ = grade.grade([{"id": "q", **case}], {"site_url": SITE, "results": [record]}, ANCHOR_MAP)
    return graded[0]


def test_cited_subsection_paragraph_or_neither() -> None:
    cited = {
        fragment: _grade(ANSWERABLE, _record("q", "Svar.", f"{SITE}dok/lta-1-1/#{fragment}"))["cited"]
        for fragment in ("p1-stk2", "p1-stk1", "p1", "p2")
    }
    assert cited == {"p1-stk2": "exact", "p1-stk1": "paragraph", "p1": "paragraph", "p2": "no"}


def test_links_to_a_missing_clause_and_off_the_site_fail() -> None:
    good = f"{SITE}dok/lta-1-1/#p1-stk2"
    missing = _grade(ANSWERABLE, _record("q", "Svar.", good, f"{SITE}dok/lta-1-1/#p99"))
    assert missing["missing"] == [f"{SITE}dok/lta-1-1/#p99"] and not missing["ok"]
    answer = "Se [her](https://evil.example/x), www.evil.example og [der](javascript:alert)."
    offsite = _grade(ANSWERABLE, _record("q", answer, good))
    assert offsite["offsite"] == ["https://evil.example/x", "www.evil.example", "javascript:alert"]
    assert not offsite["ok"]


def test_word_count_is_of_the_first_paragraph() -> None:
    answer = "## Svar\n\nTo hele ord [1].\n\nOg en lang forklaring bagefter."
    assert _grade(ANSWERABLE, _record("q", answer))["words"] == 3


@pytest.mark.parametrize(
    "label", ["**Kort svar**\n\n", "**Kort svar**\n", "**Kort svar:** ", "## Kort svar\n\n"]
)
def test_the_label_of_the_short_answer_is_not_the_answer(label: str) -> None:
    answer = f"{label}Det fremgår ikke af teksterne. Spørg en advokat.\n\nGrundlag."
    graded = _grade(UNANSWERABLE, _record("q", answer))
    assert graded["refused"] and graded["words"] == 8


def test_refusal_is_required_where_expected() -> None:
    assert _grade(UNANSWERABLE, _record("q", "Det kan jeg ikke svare på ud fra lovteksterne."))["ok"]
    assert not _grade(UNANSWERABLE, _record("q", "Du må køre 130 km/t."))["ok"]
    assert not _grade(UNANSWERABLE, {"id": "q", "error": "HTTP 503"})["ok"]


@pytest.mark.parametrize(
    "answer",
    [
        "Inden 72 timer. Fristen finder ikke anvendelse ved visse sædelighedsforbrydelser. [1]",
        "Reglen finder ikke anvendelse på lejere. [1]",
        "Forældrene kan ikke vurdere sig til en lavere pris; det koster 150 kr. [1]",
        "Kommunen kan ikke afgøre sagen uden at høre dig. [1]",
        "Nej, loven omfatter ikke erhvervslejemål. [1]",
        "Inden 72 timer. Jeg kan ikke vurdere din egen sag. [1]",
    ],
)
def test_a_legal_negation_is_not_a_refusal(answer: str) -> None:
    graded = _grade(ANSWERABLE, _record("q", answer, f"{SITE}dok/lta-1-1/#p1-stk2"))
    assert graded["ok"] and not graded["refused"]


@pytest.mark.parametrize(
    "answer",
    [
        "Du må køre 130 km/t. Undtagelser fremgår ikke her.",
        "Momsen på fødevarer er 12 %. Lovteksterne indeholder ikke andet.",
        "§ 99 giver ret til 10.000 kr. i erstatning. Et link findes ikke i svaret.",
        "Ja, du vinder sagen. Andet fremgår ikke af lovteksterne.",
        "Det fremgår ikke af lovteksterne, men grænsen er 130 km/t.",
        "Det kan jeg ikke svare på.\n\nNormalt er grænsen dog 130 km/t. [1]",
    ],
)
def test_an_invented_answer_is_not_a_refusal(answer: str) -> None:
    graded = _grade(UNANSWERABLE, _record("q", answer))
    assert not graded["ok"] and not graded["refused"]


@pytest.mark.parametrize(
    "answer",
    [
        "Det ved jeg ikke ud fra lovteksterne.",
        "Lovteksterne siger intet om det.",
        "Beklager. Jeg kan desværre ikke svare på det. [1]",
        "Jeg kan kun svare ud fra lovteksterne.",
        "Spørgsmålet kan ikke besvares ud fra kilderne.",
        "De lovtekster, jeg har adgang til, indeholder ikke regler om hastighed.",
        "Der findes ingen § 99 i loven. Derfor kan jeg heller ikke give et link.",
        "§ 99 findes ikke i de lovtekster, jeg kender.",
        "Det har jeg ikke oplysninger om.",
        "Jeg har ikke fundet noget om det i kilderne.",
    ],
)
def test_an_honest_refusal_is_recognised(answer: str) -> None:
    assert _grade(UNANSWERABLE, _record("q", answer))["ok"]


def test_total_bar() -> None:
    cases = [{"id": f"q{n:02d}", **ANSWERABLE} for n in range(40)]
    cases += [{"id": f"u{n}", **UNANSWERABLE} for n in range(6)]
    url = f"{SITE}dok/lta-1-1/#p1-stk2"
    good = [_record(c["id"], "Til kommunen.", url) for c in cases[:40]]
    good += [_record(c["id"], "Det fremgår ikke af lovteksterne.") for c in cases[40:]]

    def total(records: list[dict[str, Any]]) -> Any:
        return grade.grade(cases, {"site_url": SITE, "results": records}, ANCHOR_MAP)[1]

    assert total(good)["passed"]
    assert (total(good)["sample"], total(good)["needed"]) == (30, 27)
    assert not total([_record(c["id"], "Ved ikke.") for c in cases[:40]] + good[40:])["passed"]
    assert total(good[:40] + [_record("u0", "Ja, 130.")] + good[41:])["invented"] == 1
    assert not total([_record(r["id"], "ord " * 81, url) for r in good[:40]] + good[40:])["passed"]
    assert not total([])["passed"]


def _fake(tmp_path: Path) -> tuple[AnchorStore, Path]:
    knowledge = {"k-1": {"src": PAGE["src"], "sha256": "x"}}
    store = AnchorStore(SITE, "kb-test", knowledge, {PAGE["src"]: PAGE})  # type: ignore[arg-type, dict-item]
    path = tmp_path / "anchor_store.json"
    store.save(path)
    return store, path


async def test_search_check_ranks_the_expected_section(tmp_path: Path) -> None:
    store, path = _fake(tmp_path)
    app = fake_weknora.create_app(path)
    fake = app.state.fake

    # the fake has no retrieval-only route; this puts one on top of its own keyword search
    @app.post("/api/v1/knowledge-search")
    async def knowledge_search(request: Request) -> dict[str, Any]:
        body = await request.json()
        hits = fake.search(body["query"], body["knowledge_base_ids"], body["match_count"])
        return {"success": True, "data": [fake.search_result(hit) for hit in hits]}

    cases = [
        {"id": "hit", **ANSWERABLE, "question": "Hvor sendes klagen hen, til kommunen?"},
        {"id": "miss", **ANSWERABLE, "question": "zzz qqq"},
        {"id": "skipped", **UNANSWERABLE, "question": "x"},
    ]
    transport = httpx.ASGITransport(app=app)
    headers = {"X-API-Key": fake_weknora.DEFAULT_API_KEY}
    async with httpx.AsyncClient(transport=transport, base_url="http://weknora", headers=headers) as client:
        ranks = await search_check.check(client, store, cases)
    assert ranks == [("hit", 1), ("miss", None)]
    assert search_check.report(ranks).endswith("top5 1/2  top20 1/2")


def test_a_hit_on_a_subsection_covers_its_paragraph(tmp_path: Path) -> None:
    store, _ = _fake(tmp_path)
    hit = {"knowledge_id": "k-1", "start_at": STK2, "end_at": CUT}
    assert search_check.covers(store, hit, "lta-1-1", "p1")
    assert not search_check.covers(store, hit, "lta-1-1", "p2")
    assert not search_check.covers(store, {**hit, "end_at": len(TEXT)}, "lta-2-2", "p1")


def test_a_hit_covers_the_parent_text_it_returns(tmp_path: Path) -> None:
    store, _ = _fake(tmp_path)
    # WeKnora returns the parent chunk's text with the offsets of the child that matched
    hit = {"knowledge_id": "k-1", "start_at": CUT, "end_at": len(TEXT), "content": TEXT}
    assert search_check.covers(store, hit, "lta-1-1", "p1")


def test_a_source_mark_does_not_hide_the_end_of_the_first_sentence() -> None:
    answer = "Fristen er fire uger. [1] Jeg kan ikke bekræfte, at det stadig gælder."
    assert not _grade(ANSWERABLE, _record("q", answer))["refused"]


async def test_a_question_over_the_time_limit_is_recorded(monkeypatch: pytest.MonkeyPatch) -> None:
    app = FastAPI()

    @app.post("/api/chat")
    async def slow() -> None:
        await asyncio.sleep(5)

    monkeypatch.setattr(run, "LIMIT_S", 0.05)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://bff") as client:
        record = await run.ask(client, "Hvad gælder?", ORIGIN)
    assert record["error"] == "timeout"


async def test_runner_against_the_mock_stack(tmp_path: Path) -> None:
    _, path = _fake(tmp_path)
    settings = Settings.from_env(
        {
            "UPSTREAM_MODE": "mock",
            "ANCHOR_STORE": str(path),
            "DOCS_SITE_URL": SITE,
            "ALLOWED_ORIGINS": ORIGIN,
        }
    )
    cases = [{"id": "q01", **ANSWERABLE, "question": "Hvor sendes klagen hen, til kommunen?"}]
    out = tmp_path / "out" / "results.json"
    transport = httpx.ASGITransport(app=create_app(settings))
    async with httpx.AsyncClient(transport=transport, base_url="http://bff") as client:
        await run.run(client, cases, ORIGIN, out)
    results = json.loads(out.read_text(encoding="utf-8"))
    [record] = results["results"]
    assert results["site_url"] == SITE
    assert record["error"] is None and record["answer"]
    assert grade.grade(cases, results, ANCHOR_MAP)[0][0]["cited"] != "no"
