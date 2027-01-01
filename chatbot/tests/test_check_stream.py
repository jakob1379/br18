"""Tests for scripts/check_stream.py, the assertion step of scripts/demo_offline.sh."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

SITE_URL = "http://localhost:8000/"


def _load_checker() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "scripts" / "check_stream.py"
    spec = importlib.util.spec_from_file_location("check_stream", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses resolve annotations through sys.modules
    spec.loader.exec_module(module)
    return module


cs = _load_checker()


@pytest.fixture
def site(tmp_path: Path) -> Any:
    page = tmp_path / "contracts" / "msa"
    page.mkdir(parents=True)
    (page / "index.html").write_text('<h1 id="msa">MSA</h1><h2 id="s9-2">Cap</h2>')
    (tmp_path / "da").mkdir()
    (tmp_path / "da" / "index.html").write_text('<h2 id="særlige">Særlige</h2>')
    (tmp_path / "index.html").write_text("<h1>Home</h1>")
    return cs.SiteIndex(SITE_URL, tmp_path)


def _frame(kind: str, data: dict[str, Any]) -> str:
    return f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _citation(n: int, url: str) -> dict[str, Any]:
    return {"n": n, "url": url, "page_title": "MSA", "section_title": "Cap", "quote": "q"}


def _stream(answer: str = "Capped at fees [1].", citations: list[dict[str, Any]] | None = None) -> str:
    cites = citations if citations is not None else [_citation(1, SITE_URL + "contracts/msa/#s9-2")]
    frames = [
        _frame("meta", {"conversation": "tok", "disclaimer": "d"}),
        _frame("status", {"stage": "searching"}),
    ]
    frames += [_frame("delta", {"text": answer})]
    frames += [_frame("citation", c) for c in cites]
    frames += [_frame("done", {"answer": answer, "citations": cites})]
    return "".join(frames)


def test_valid_stream_passes(site: Any) -> None:
    assert cs.check_sse(_stream(), site) == {"meta": 1, "status": 1, "delta": 1, "citation": 1, "done": 1}


def test_crlf_and_multiline_data_are_parsed() -> None:
    events = cs.parse_sse('event: delta\r\ndata: {"text":\r\ndata: "a"}\r\n\r\n')
    assert [(e.type, e.data) for e in events] == [("delta", {"text": "a"})]


def test_bare_page_and_non_ascii_fragment_resolve(site: Any) -> None:
    site.check_url(SITE_URL)
    site.check_url(SITE_URL + "contracts/msa/")
    site.check_url(SITE_URL + "da/#s%C3%A6rlige")


@pytest.mark.parametrize(
    "leak",
    ["see <kb doc=", "see &lt;kb doc=", "see \\u003ckb doc=", "see <WEB url="],
)
def test_citation_markup_leaks_fail(site: Any, leak: str) -> None:
    with pytest.raises(cs.CheckFailed, match="leaked"):
        cs.check_sse(_stream(answer=f"{leak} [1]"), site)


@pytest.mark.parametrize(
    ("url", "reason"),
    [
        ("https://evil.example/contracts/msa/#s9-2", "not under"),
        (SITE_URL + "contracts/msa/#nope", "not an id"),
        (SITE_URL + "contracts/missing/#s9-2", "does not exist"),
        (SITE_URL + "../../etc/#x", "escapes"),
        (SITE_URL + "contracts/msa/?next=https://evil.example#s9-2", "query"),
    ],
)
def test_bad_citation_urls_fail(site: Any, url: str, reason: str) -> None:
    with pytest.raises(cs.CheckFailed, match=reason):
        cs.check_sse(_stream(citations=[_citation(1, url)]), site)


def test_structural_problems_fail(site: Any) -> None:
    no_citations = _stream(answer="No sources.", citations=[])
    with pytest.raises(cs.CheckFailed, match="no citation events"):
        cs.check_sse(no_citations, site)
    with pytest.raises(cs.CheckFailed, match="error event"):
        cs.check_sse(_stream() + _frame("error", {"message": "x", "retry_after": None}), site)
    with pytest.raises(cs.CheckFailed, match="first event is not meta"):
        cs.check_sse(_stream().split("\n\n", 1)[1], site)
    with pytest.raises(cs.CheckFailed, match="unknown numbers"):
        cs.check_sse(_stream(answer="See [1] and [2]."), site)


def test_openai_body(site: Any) -> None:
    content = "Capped [1].\n\n**Sources**\n\n1. [MSA - Cap](http://localhost:8000/contracts/msa/#s9-2)"
    body = json.dumps({"choices": [{"message": {"role": "assistant", "content": content}}]})
    assert cs.check_openai(body, site) == {"links": 1}
    with pytest.raises(cs.CheckFailed, match="not an id"):
        cs.check_openai(body.replace("#s9-2", "#gone"), site)
    with pytest.raises(cs.CheckFailed, match="not an OpenAI"):
        cs.check_openai("{}", site)
