"""Tests for the golden question set (tests/golden.json) and its runner, scripts/eval_golden.py."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = "http://localhost:8000/"


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # eval_golden imports check_stream by name
    spec.loader.exec_module(module)
    return module


cs = _load("check_stream")
eg = _load("eval_golden")


def _corpus_anchors() -> set[str]:
    ids: set[str] = set()
    for page in (ROOT / "docs-site" / "docs").rglob("*.md"):
        ids.update(re.findall(r"\{#([\w-]+)\}", page.read_text(encoding="utf-8")))
    return ids


def test_golden_anchors_exist_in_the_corpus() -> None:
    golden = eg.load_golden(eg.DEFAULT_GOLDEN)
    assert len(golden) >= 4
    anchors = _corpus_anchors()
    for item in golden:
        assert item.anchors, item.question
        assert set(item.anchors) <= anchors, (
            item.question,
            set(item.anchors) - anchors,
        )


@pytest.fixture
def site(tmp_path: Path) -> Any:
    page = tmp_path / "contracts" / "msa"
    page.mkdir(parents=True)
    (page / "index.html").write_text('<h2 id="s9-2">Cap</h2><h2 id="s9-4">Super-cap</h2>')
    return cs.SiteIndex(SITE_URL, tmp_path)


def _stream(fragments: list[str]) -> str:
    cites = [
        {
            "n": n,
            "url": f"{SITE_URL}contracts/msa/#{f}",
            "page_title": "MSA",
            "section_title": f,
            "quote": "q",
        }
        for n, f in enumerate(fragments, start=1)
    ]
    answer = " ".join(f"Claim [{c['n']}]." for c in cites)
    frames: list[tuple[str, object]] = [("meta", {"conversation": "tok"}), ("delta", {"text": answer})]
    frames += [("citation", c) for c in cites]
    frames += [("done", {"answer": answer, "citations": cites})]
    return "".join(f"event: {k}\ndata: {json.dumps(d)}\n\n" for k, d in frames)


def test_expected_sections_must_all_be_cited(site: Any) -> None:
    cs.check_sse(_stream(["s9-2", "s9-4"]), site, ["s9-4", "s9-2"])
    with pytest.raises(cs.CheckFailed, match=r"expected sections \['s9-4'\]"):
        cs.check_sse(_stream(["s9-2"]), site, ["s9-2", "s9-4"])


def test_runner_reports_each_question(site: Any) -> None:
    golden = [
        eg.GoldenQuestion("cap?", ("s9-2",)),
        eg.GoldenQuestion("super-cap?", ("s9-4",)),
    ]
    asked: list[str] = []

    def ask(question: str) -> str:
        asked.append(question)
        return _stream(["s9-2"])

    results = eg.evaluate(golden, ask, site)
    assert asked == ["cap?", "super-cap?"]
    assert results[0] == (golden[0], None)
    assert results[1][1] is not None and "s9-4" in results[1][1]
