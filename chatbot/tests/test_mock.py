"""Tests for the fake WeKnora and fake LLM (legalbot.mock), driven through the real clients."""

from __future__ import annotations

import base64
import hashlib
import itertools
import json
import math
import re
import struct
from pathlib import Path
from typing import Any

import httpx
import pytest

from legalbot.anchors import section_for_span
from legalbot.bootstrap import BootstrapConfig, Bootstrapper, ModelSpec
from legalbot.ingest import Ingestor
from legalbot.mock import fake_llm
from legalbot.mock.fake_weknora import (
    DEFAULT_API_KEY,
    DEFAULT_CHANNEL_ID,
    DEFAULT_ORIGIN,
    DEFAULT_PUBLISH_TOKEN,
    THINKING_MARKER,
    ChannelSeed,
    ChunkingConfig,
    FakeConfig,
    chunk_spans,
    create_app,
    go_json,
    locators_for,
    parse_multipart,
    text_blocks,
)
from legalbot.weknora import EmbedClient, UpstreamConv, UpstreamError, WeKnoraClient

KB = "kb-test"
SITE = "https://docs.example/"
KB_TAG = re.compile(r'<kb doc="([^"]*)" chunk_id="([^"]+)" kb_id="([^"]+)" />')

MSA = """# Master Services Agreement

This Agreement is entered into between Example Supplier A/S and Example Customer ApS.

## § 9 Liability {#s9}

### § 9.1 Exclusions {#s9-1}

Neither party is liable for indirect loss, loss of profit or loss of data, except in \
cases of gross negligence or wilful misconduct by that party or its subcontractors.

### § 9.2 Cap on Liability {#s9-2}

Each party's total liability in any Contract Year is capped at the Fees paid in the twelve \
months before the event giving rise to the claim. The cap on liability does not apply to \
Data Protection Losses, which are capped at three times that amount.

## § 10 Term {#s10}

This Agreement runs for an initial term of three years and renews for successive periods \
of one year unless a party gives six months' written notice before the end of a term.
"""

NDA = """# Non-Disclosure Agreement

## § 3 Confidentiality Term {#s3}

The confidentiality obligations survive termination for five years. Trade secrets stay \
confidential for as long as they remain trade secrets under applicable law.
"""


def _page(src: str, page_url: str, title: str, text: str) -> dict[str, Any]:
    """Anchor-map page with sections from ATX headings (first section has id "")."""
    heads = [
        (m.start(), len(m.group(1)), m.group(2).strip(), m.group(3) or "")
        for m in re.finditer(r"^(#{1,6}) (.*?)(?: \{#([\w-]+)\})?$", text, re.MULTILINE)
    ]
    sections = [
        {
            "id": "" if i == 0 else hid,
            "level": level,
            "title": title_,
            "start": start,
            "end": heads[i + 1][0] if i + 1 < len(heads) else len(text),
        }
        for i, (start, level, title_, hid) in enumerate(heads)
    ]
    return {
        "src": src,
        "page_url": page_url,
        "title": title,
        "upload_name": src,
        "text": text,
        "sha256": hashlib.sha256(text.encode()).hexdigest(),
        "sections": sections,
    }


PAGES = [
    _page("contracts/msa.md", "contracts/msa/", "Master Services Agreement", MSA),
    _page("contracts/nda/index.md", "contracts/nda/", "Non-Disclosure Agreement", NDA),
]


@pytest.fixture
def store_path(tmp_path: Path) -> Path:
    store = {
        "version": 1,
        "site_url": SITE,
        "kb_id": KB,
        "knowledge": {f"kn-{i}": {"src": p["src"], "sha256": p["sha256"]} for i, p in enumerate(PAGES)},
        "pages": {p["src"]: p for p in PAGES},
    }
    path = tmp_path / "anchor_store.json"
    path.write_text(json.dumps(store), encoding="utf-8")
    return path


class Clock:
    def __init__(self) -> None:
        self.now = 1_800_000_000.0

    def __call__(self) -> float:
        return self.now


def _client(app: Any, **kwargs: Any) -> WeKnoraClient:
    return WeKnoraClient(
        "http://weknora.test", DEFAULT_API_KEY, transport=httpx.ASGITransport(app=app), **kwargs
    )


def _chat_client(app: Any) -> WeKnoraClient:
    return _client(app, agent_id="agent-legal-docs", knowledge_base_ids=[KB])


def _embed_client(app: Any, origin: str = DEFAULT_ORIGIN, token: str = DEFAULT_PUBLISH_TOKEN) -> EmbedClient:
    return EmbedClient(
        "http://weknora.test",
        DEFAULT_CHANNEL_ID,
        token,
        origin,
        transport=httpx.ASGITransport(app=app),
    )


async def _turn(
    upstream: Any, query: str, ip: str = "203.0.113.7"
) -> tuple[UpstreamConv, list[dict[str, Any]]]:
    conv = await upstream.new_conversation(ip)
    return conv, [frame async for frame in upstream.stream(conv, query, ip)]


def _answer(frames: list[dict[str, Any]]) -> str:
    return "".join(f["content"] for f in frames if f["response_type"] == "answer")


def _rows(frames: list[dict[str, Any]]) -> list[dict[str, Any]]:
    (result,) = [f for f in frames if f["response_type"] == "tool_result"]
    rows: list[dict[str, Any]] = result["data"]["results"]
    return rows


# --------------------------------------------------------------------------- sourceloc port


def test_text_blocks_and_folded_locators_match_weknora_semantics() -> None:
    text = "abc\n\ndef\n\n\nghi jkl"
    assert text_blocks(text) == [(0, 4), (5, 9), (11, 18)]
    locs = locators_for(text, text_blocks(text), 0, len(text))
    # gaps of <= 2 runes fold; start 0 is omitted on the wire (Go omitempty)
    assert locs == [{"type": "text", "mapping": "exact", "end": 18, "quote": "abc def ghi jkl"}]


def test_locator_spans_whole_paragraph_but_quote_is_clipped() -> None:
    text = "intro\n\n" + "word " * 40
    blocks = text_blocks(text)
    (loc,) = locators_for(text, blocks, 20, 40)
    assert (loc["start"], loc["end"]) == blocks[1]
    assert loc["quote"] == _collapse(text[20:40])
    assert "partial" not in loc


def _collapse(text: str) -> str:
    return " ".join(text.split())


def test_chunk_spans_cover_text_respect_size_and_overlap() -> None:
    blocks = text_blocks(MSA)
    plain = chunk_spans(MSA, blocks, 200)
    assert plain[0][0] == 0 and plain[-1][1] == len(MSA)
    assert all(end - start <= 200 for start, end in plain)
    covered = " ".join(MSA[s:e] for s, e in plain)
    assert _collapse(covered) == _collapse(MSA)
    overlapped = chunk_spans(MSA, blocks, 200, overlap=60)
    assert any(b[0] < a[1] for a, b in itertools.pairwise(overlapped))


def test_go_json_escapes_like_encoding_json() -> None:
    assert go_json({"c": '<kb doc="a&b" />'}) == '{"c":"\\u003ckb doc=\\"a\\u0026b\\" /\\u003e"}'


def test_parse_multipart_round_trips_bytes() -> None:
    raw = "§ 1 Ærø\r\nline two\n".encode()
    request = httpx.Request("POST", "http://x", files={"file": ("a.md", raw)}, data={"fileName": "x/a.md"})
    form = parse_multipart(request.headers["content-type"], request.read())
    assert form["file"] == ("a.md", raw)
    assert form["fileName"] == (None, b"x/a.md")
    with pytest.raises(ValueError):
        parse_multipart("application/json", b"{}")


# --------------------------------------------------------------------------- API-key chat


async def test_agent_chat_frames_have_weknora_shapes(store_path: Path) -> None:
    app = create_app(store_path)
    async with _chat_client(app) as client:
        conv, frames = await _turn(client, "What is the cap on liability for Data Protection Losses?")
        kinds = [f["response_type"] for f in frames]
        assert kinds[0] == "agent_query" and kinds[-1] == "complete"
        assert "heartbeat" not in kinds  # dropped by the client, but present on the wire
        assert kinds.index("thinking") < kinds.index("tool_call") < kinds.index("tool_result")
        assert kinds.index("tool_result") < kinds.index("answer")
        query_frame = frames[0]
        assert query_frame["session_id"] == conv.session_id
        assert query_frame["assistant_message_id"] == query_frame["data"]["assistant_message_id"]
        assert all(f["id"] == query_frame["id"] for f in frames)
        assert any(THINKING_MARKER in f["content"] for f in frames if f["response_type"] == "thinking")
        call = next(f for f in frames if f["response_type"] == "tool_call")
        assert call["content"] == "Calling tool: search_knowledge"
        assert call["data"]["arguments"]["query"].startswith("What is the cap")

        result = next(f for f in frames if f["response_type"] == "tool_result")
        assert result["data"]["display_type"] == "search_results"
        assert result["data"]["tool_call_id"] == call["data"]["tool_call_id"]
        rows = result["data"]["results"]
        assert rows and rows[0]["knowledge_id"] == "kn-0" and rows[0]["result_index"] == 1
        assert {
            "chunk_id",
            "chunk_index",
            "knowledge_title",
            "source_locators",
            "match_type",
        } <= rows[0].keys()
        assert "metadata" not in rows[0]  # tool rows carry no metadata map (RESEARCH §0.3)

        answer = _answer(frames)
        complete = frames[-1]
        assert complete["done"] is True and complete["data"]["final_content"] == answer
        tags = KB_TAG.findall(answer)
        assert 2 <= len(tags) <= 3
        assert {t[1] for t in tags} <= {r["chunk_id"] for r in rows}
        assert all(
            doc in {"Master Services Agreement", "Non-Disclosure Agreement"} and kb == KB
            for doc, _, kb in tags
        )
        deltas = [f["content"] for f in frames if f["response_type"] == "answer"]
        assert not any(KB_TAG.search(d) for d in deltas), "every tag must be split across frames"
        assert frames[-2]["response_type"] == "answer" and frames[-2]["done"] is True


async def test_top_citation_locator_lands_in_the_cap_section(store_path: Path) -> None:
    app = create_app(store_path)
    async with _chat_client(app) as client:
        _, frames = await _turn(client, "cap on liability Data Protection Losses")
    first_chunk = KB_TAG.findall(_answer(frames))[0][1]
    row = next(r for r in _rows(frames) if r["chunk_id"] == first_chunk)
    text_locs = [loc for loc in row["source_locators"] if loc["type"] == "text"]
    page = PAGES[0]
    best = max(text_locs, key=lambda loc: loc["end"] - loc.get("start", 0))
    section = section_for_span(page, best.get("start", 0), best["end"])  # type: ignore[arg-type]
    assert section is not None and section["id"] in {"s9-2", "s9"}


async def test_raw_wire_is_gin_sse_with_go_json(store_path: Path) -> None:
    app = create_app(store_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://w") as http:
        headers = {"X-API-Key": DEFAULT_API_KEY}
        sid = (await http.post("/api/v1/sessions", json={"title": "t"}, headers=headers)).json()["data"]["id"]
        response = await http.post(
            f"/api/v1/agent-chat/{sid}",
            headers=headers,
            json={"query": "liability cap", "agent_id": "a", "agent_enabled": True},
        )
    assert response.headers["content-type"].startswith("text/event-stream")
    assert response.headers["x-accel-buffering"] == "no"
    frames = response.text.split("\n\n")
    assert frames[0].startswith("event:message\ndata:{")
    assert 'event:message\ndata:{"response_type":"heartbeat"}' in frames
    assert "\\u003ckb doc=" in response.text and "<kb" not in response.text


async def test_chunk_lookup_and_message_history(store_path: Path) -> None:
    app = create_app(store_path)
    async with _chat_client(app) as client:
        conv, frames = await _turn(client, "How long does the confidentiality term survive?")
        chunk_id = KB_TAG.findall(_answer(frames))[0][1]
        chunk = await client.get_chunk(conv, chunk_id)
        assert chunk is not None and chunk["id"] == chunk_id and chunk["knowledge_id"] == "kn-1"
        assert chunk["source_locators"][0]["type"] == "text"
        assert await client.get_chunk(conv, "missing-chunk") is None

        messages = await client.load_messages(conv)
        assert [m["role"] for m in messages] == ["user", "assistant"]
        assistant = messages[1]
        assert assistant["content"] == frames[-1]["data"]["final_content"]
        ref = assistant["knowledge_references"][0]
        assert ref["metadata"]["page_url"] == "contracts/nda/"
        assert ref["metadata"]["url"] == SITE + "contracts/nda/"
        assert {
            "id",
            "knowledge_id",
            "knowledge_title",
            "chunk_index",
            "start_at",
            "end_at",
            "sub_chunk_id",
            "source_locators",
        } <= ref.keys()


async def test_parent_child_cites_sub_chunks_that_need_fallback(store_path: Path) -> None:
    config = FakeConfig(kb_id=KB, chunking=ChunkingConfig(parent_child=True, parent_size=400, child_size=150))
    app = create_app(store_path, config)
    async with _chat_client(app) as client:
        conv, frames = await _turn(client, "cap on liability Data Protection Losses")
        cited = [t[1] for t in KB_TAG.findall(_answer(frames))]
        row_ids = {r["chunk_id"] for r in _rows(frames)}
        assert cited and not set(cited) & row_ids
        assert all(r["chunk_type"] == "parent_text" for r in _rows(frames))

        refs = (await client.load_messages(conv))[1]["knowledge_references"]
        assert set(cited) <= {sub for ref in refs for sub in ref["sub_chunk_id"]}
        child = await client.get_chunk(conv, cited[0])
        assert child is not None and child["parent_chunk_id"] in row_ids
        assert child["chunk_type"] == "text" and child["source_locators"]


async def test_no_hits_gives_answer_without_citations(store_path: Path) -> None:
    async with _chat_client(create_app(store_path)) as client:
        _, frames = await _turn(client, "zebra xylophone")
    assert _rows(frames) == [] and "<kb" not in _answer(frames)
    assert frames[-1]["data"]["final_content"] == _answer(frames)


async def test_api_key_required_and_errors_use_app_envelope(store_path: Path) -> None:
    app = create_app(store_path)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://w") as http:
        assert (await http.get("/api/v1/knowledge-bases")).status_code == 401
        missing = await http.get("/api/v1/knowledge/nope", headers={"X-API-Key": DEFAULT_API_KEY})
        assert missing.status_code == 404 and missing.json()["success"] is False
        assert (await http.get("/health")).json() == {"status": "ok"}


# --------------------------------------------------------------------------- ingest / bootstrap


def _anchor_map() -> dict[str, Any]:
    return {"version": 1, "site_url": SITE, "built_at": "test", "pages": PAGES}


async def test_ingest_cli_logic_runs_against_the_fake() -> None:
    app = create_app(config=FakeConfig(kb_id=KB))
    async with _client(app) as client:
        store, report = await Ingestor(client, KB, poll_timeout=1).run(_anchor_map(), None)
        assert report.ok and sorted(report.uploaded) == sorted(p["src"] for p in PAGES)
        assert not report.missing_locators
        knowledge = await client.get_knowledge(next(iter(store["knowledge"])))
        assert knowledge is not None and knowledge["title"] in {p["title"] for p in PAGES}
        assert knowledge["folder_path"] in {"contracts", "contracts/nda"}

        # identical bytes again → 409 duplicate_file → adopted, not re-uploaded
        _, again = await Ingestor(client, KB, poll_timeout=1).run(_anchor_map(), None)
        assert sorted(again.adopted) == sorted(p["src"] for p in PAGES) and not again.uploaded

    async with _client(app, agent_id="agent-legal-docs", knowledge_base_ids=[KB]) as chat:
        _, frames = await _turn(chat, "initial term renewal notice")
    assert _rows(frames)[0]["knowledge_id"] in store["knowledge"]


async def test_upload_rejects_bad_names_and_metadata() -> None:
    app = create_app(config=FakeConfig(kb_id=KB))
    url = f"/api/v1/knowledge-bases/{KB}/knowledge/file"
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://w",
        headers={"X-API-Key": DEFAULT_API_KEY},
    ) as http:
        for name, metadata in (("../etc/x.md", "{}"), ("a.md", "[1]"), ("a.exe", "{}")):
            response = await http.post(
                url, files={"file": ("a.md", b"x")}, data={"fileName": name, "metadata": metadata}
            )
            assert response.status_code == 400, name


async def test_bootstrap_provisions_an_embed_channel_that_works(store_path: Path) -> None:
    app = create_app(store_path, FakeConfig(kb_id=KB, channels=()))
    spec = ModelSpec("KnowledgeQA", "fake-llm", "http://llm/v1", "k")
    cfg = BootstrapConfig(
        chat=spec,
        embedding=ModelSpec("Embedding", "fake-embedding", "http://llm/v1", "k", dimension=256),
        rerank=ModelSpec("Rerank", "fake-rerank", "http://llm/v1", "k"),
        allowed_origins=("https://chat.example",),
        kb_name="legal-docs",
    )
    async with _client(app) as client:
        result = await Bootstrapper(client, cfg).run()
        again = await Bootstrapper(client, cfg).run()
    assert result.publish_token and result.publish_token.startswith("em_")
    assert again.ids == result.ids and again.publish_token is None
    embed = EmbedClient(
        "http://weknora.test",
        result.ids["channel"],
        result.publish_token,
        "https://chat.example",
        transport=httpx.ASGITransport(app=app),
    )
    async with embed:
        _, frames = await _turn(embed, "liability cap")
    assert frames[-1]["response_type"] == "complete"


# --------------------------------------------------------------------------- embed channel


async def test_embed_flow_exchange_session_chat_chunk_history(store_path: Path) -> None:
    app = create_app(store_path, FakeConfig(kb_id=KB))
    async with _embed_client(app) as embed:
        token = await embed.exchange()
        assert token.startswith("ems_")
        conv, frames = await _turn(embed, "cap on liability")
        assert conv.sig and frames[-1]["response_type"] == "complete"
        chunk_id = KB_TAG.findall(_answer(frames))[0][1]
        assert (await embed.get_chunk(conv, chunk_id))["id"] == chunk_id  # type: ignore[index]
        assert len(await embed.load_messages(conv)) == 2
        forged = UpstreamConv(conv.session_id, "forged-signature")
        with pytest.raises(UpstreamError) as err:
            await embed.load_messages(forged)
        assert err.value.status == 403


async def test_embed_patches_client_fields(store_path: Path) -> None:
    app = create_app(store_path, FakeConfig(kb_id=KB))
    async with _embed_client(app) as embed:
        conv = await embed.new_conversation()
        body = {
            "query": "cap",
            "agent_id": "other",
            "knowledge_base_ids": ["x"],
            "web_search_enabled": True,
            "summary_model_id": "m",
        }
        _ = [f async for f in embed.agent_chat(conv.session_id, conv.sig or "", body)]
    patched = app.state.fake.chat_requests[-1]
    assert patched["agent_id"] == "agent-legal-docs" and patched["knowledge_base_ids"] == []
    assert patched["web_search_enabled"] is False and "summary_model_id" not in patched


async def test_embed_auth_failures(store_path: Path) -> None:
    app = create_app(store_path, FakeConfig(kb_id=KB))
    async with _embed_client(app, origin="https://evil.example") as embed:
        with pytest.raises(UpstreamError) as err:
            await embed.exchange()
        assert err.value.status == 403
    async with _embed_client(app, token="em_wrong") as embed:
        with pytest.raises(UpstreamError) as err:
            await embed.exchange()
        assert err.value.status == 401
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://w") as http:
        headers = {"Origin": DEFAULT_ORIGIN, "Authorization": f"Embed {DEFAULT_PUBLISH_TOKEN}"}
        ems = (await http.post(f"/api/v1/embed/{DEFAULT_CHANNEL_ID}/exchange", headers=headers)).json()
        headers["Authorization"] = f"Embed {ems['data']['session_token']}"
        renew = await http.post(f"/api/v1/embed/{DEFAULT_CHANNEL_ID}/exchange", headers=headers)
        assert renew.status_code == 403 and renew.json() == {"error": "publish token required"}


async def test_embed_rate_limit_is_per_forwarded_ip_and_window(store_path: Path) -> None:
    clock = Clock()
    seed = ChannelSeed(rate_limit_per_minute=2)
    app = create_app(store_path, FakeConfig(kb_id=KB, channels=(seed,), clock=clock))
    url = f"/api/v1/embed/{DEFAULT_CHANNEL_ID}/exchange"
    base = {"Origin": DEFAULT_ORIGIN, "Authorization": f"Embed {DEFAULT_PUBLISH_TOKEN}"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://w") as http:
        visitor = {**base, "X-Forwarded-For": "198.51.100.1"}
        assert [(await http.post(url, headers=visitor)).status_code for _ in range(3)] == [
            200,
            200,
            429,
        ]
        limited = await http.post(url, headers=visitor)
        assert limited.json() == {"error": "rate limit exceeded"}
        other = {**base, "X-Forwarded-For": "198.51.100.2"}
        assert (await http.post(url, headers=other)).status_code == 200
        clock.now += 61
        assert (await http.post(url, headers=visitor)).status_code == 200


def test_untrusted_peer_cannot_spoof_forwarded_ip() -> None:
    fake = create_app(config=FakeConfig(trusted_proxies=("10.0.0.0/8",))).state.fake
    assert fake.client_ip("203.0.113.9", "1.2.3.4") == "203.0.113.9"
    assert fake.client_ip("10.0.0.5", "1.2.3.4, 10.0.0.6") == "1.2.3.4"
    assert fake.client_ip("10.0.0.5", "garbage") == "10.0.0.5"


# --------------------------------------------------------------------------- fake LLM

RETRIEVAL = """<retrieval type="knowledge" mode="search">
  <document id="doc://1" kb="kb://1" title="Master Services Agreement">
    <chunk id="chunk://1" index="3" view="full">
      <content>### § 9.2 Cap on Liability {#s9-2}

Each party&#39;s liability is capped at the Fees. More text here.</content>
    </chunk>
    <chunk id="chunk://2" index="4" view="full">
      <content>The cap does not apply to [Data Protection Losses](dpa.md#dpa-10).</content>
    </chunk>
    <chunk id="chunk://3" index="5" view="full"><content>Third.</content></chunk>
  </document>
</retrieval>"""

TOOLS = [
    {"type": "function", "function": {"name": "search_knowledge", "parameters": {}}},
    {"type": "function", "function": {"name": "thinking", "parameters": {}}},
]
USER_TURN = (
    '<runtime_context scope="this_turn">\n<kb id="kb://1" recent="chunk://9"/>\n'
    "</runtime_context>\n\nWhat is the liability cap?"
)


@pytest.fixture
def llm() -> httpx.AsyncClient:
    app = fake_llm.create_app(dim=64)
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://llm")


async def _complete(http: httpx.AsyncClient, **body: Any) -> dict[str, Any]:
    response = await http.post("/v1/chat/completions", json={"model": "fake-llm", **body})
    assert response.status_code == 200, response.text
    data: dict[str, Any] = response.json()
    return data


async def _stream(http: httpx.AsyncClient, **body: Any) -> list[dict[str, Any]]:
    response = await http.post("/v1/chat/completions", json={"model": "fake-llm", "stream": True, **body})
    events = [line.removeprefix("data: ") for line in response.text.split("\n\n") if line]
    assert events[-1] == "[DONE]"
    return [json.loads(e) for e in events[:-1]]


async def test_llm_first_agent_round_calls_search_tool(llm: httpx.AsyncClient) -> None:
    messages = [{"role": "system", "content": "agent"}, {"role": "user", "content": USER_TURN}]
    body = await _complete(llm, messages=messages, tools=TOOLS)
    choice = body["choices"][0]
    assert choice["finish_reason"] == "tool_calls"
    (call,) = choice["message"]["tool_calls"]
    assert call["function"]["name"] == "search_knowledge"
    assert json.loads(call["function"]["arguments"]) == {"query": "What is the liability cap?"}

    chunks = await _stream(llm, messages=messages, tools=TOOLS)
    arguments = "".join(
        tc["function"].get("arguments", "")
        for c in chunks
        for tc in c["choices"][0]["delta"].get("tool_calls", [])
    )
    assert json.loads(arguments)["query"] == "What is the liability cap?"
    assert chunks[-1]["choices"][0]["finish_reason"] == "tool_calls"
    head = chunks[1]["choices"][0]["delta"]["tool_calls"][0]
    assert head["id"].startswith("call_") and head["function"]["name"] == "search_knowledge"


async def test_llm_final_round_cites_first_two_chunks_in_weknora_syntax(
    llm: httpx.AsyncClient,
) -> None:
    messages = [
        {"role": "system", "content": "agent"},
        {"role": "user", "content": USER_TURN},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "search_knowledge", "arguments": "{}"},
                }
            ],
        },
        {"role": "tool", "tool_call_id": "c1", "content": RETRIEVAL},
    ]
    choice = (await _complete(llm, messages=messages, tools=TOOLS))["choices"][0]
    content = choice["message"]["content"]
    assert choice["finish_reason"] == "stop" and "tool_calls" not in choice["message"]
    # WeKnora's refTagRE (modelcontext/citations.go) must find exactly the first two handles
    handles = re.findall(r'(?i)<ref\s+id\s*=\s*"([^"]+)"\s*/?>', content)
    assert handles == ["chunk://1", "chunk://2"]
    assert "chunk://9" not in content and "<kb" not in content
    assert "Each party's liability is capped at the Fees." in content
    # the documents' relative markdown links keep only their text
    assert "The cap does not apply to Data Protection Losses." in content
    assert "dpa.md" not in content and "](" not in content

    streamed = await _stream(llm, messages=messages, tools=TOOLS, stream_options={"include_usage": True})
    text = "".join(c["choices"][0]["delta"].get("content") or "" for c in streamed if c["choices"])
    assert text == content and streamed[-1]["choices"] == [] and streamed[-1]["usage"]["total_tokens"] > 0


def test_llm_answer_sentence_reads_like_prose_for_real_chunk_shapes() -> None:
    """Shapes seen in live WeKnora chunks: a definition list under a heading, and a clause
    followed by an admonition."""
    definitions = "### Definitions\n\n- **Affiliate**: an entity that controls a party.\n- **Fees**: x."
    clause = '## § 9.2 Cap {#s9-2}\n\nThe cap is 100 %.\n\n!!! info "Amended"\n    Replaced.'
    answer = fake_llm.cited_answer([("chunk://1", definitions), ("chunk://2", clause)])
    assert "- Affiliate: an entity that controls a party. <ref" in answer
    assert "- The cap is 100 %. <ref" in answer
    assert "!!!" not in answer and "{#" not in answer and "- -" not in answer


async def test_llm_auxiliary_prompts(llm: httpx.AsyncClient) -> None:
    async def ask(system: str, user: str) -> str:
        body = await _complete(
            llm, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}]
        )
        content: str = body["choices"][0]["message"]["content"]
        return content

    rewrite = json.loads(
        await ask(
            'JSON schema:\n{"rewrite_query":"string","intent":"string"}',
            "## User Question\nIs the cap mutual?\n\n## JSON Output\n",
        )
    )
    assert rewrite == {
        "rewrite_query": "Is the cap mutual?",
        "intent": "kb_search",
        "image_description": "",
    }
    assert (
        await ask(
            "Summarize the user's first message into a very short sidebar session title.",
            "What is the liability cap in the agreement today",
        )
        == "What is the liability cap"
    )
    profile = json.loads(await ask('{"summary": "...", "typical_question": "..."}', "Liability text"))
    assert set(profile) == {"summary", "gist", "topics", "doc_type", "typical_question"}
    assert await ask("output only the JSON array", "x") == "[]"
    assert await ask("anything", "ping") == "OK"


async def test_llm_answers_quick_answer_context_without_tools(llm: httpx.AsyncClient) -> None:
    body = await _complete(
        llm,
        messages=[
            {"role": "system", "content": "sources:\n" + RETRIEVAL},
            {"role": "user", "content": "cap?"},
        ],
    )
    assert '<ref id="chunk://1"/>' in body["choices"][0]["message"]["content"]


async def test_llm_embeddings_are_normalised_deterministic_and_similar(
    llm: httpx.AsyncClient,
) -> None:
    texts = ["cap on liability", "liability cap amount", "confidentiality term"]
    body = (await llm.post("/v1/embeddings", json={"model": "e", "input": texts})).json()
    vectors = [row["embedding"] for row in body["data"]]
    assert [row["index"] for row in body["data"]] == [0, 1, 2] and len(vectors[0]) == 64
    assert all(math.isclose(sum(x * x for x in v), 1.0) for v in vectors)
    cos = [sum(a * b for a, b in zip(vectors[0], v, strict=True)) for v in vectors[1:]]
    assert cos[0] > cos[1]
    assert vectors[0] == fake_llm.embed("cap on liability", 64)

    sized = (
        await llm.post("/v1/embeddings", json={"input": "x", "dimensions": 8, "encoding_format": "base64"})
    ).json()
    decoded = struct.unpack("<8f", base64.b64decode(sized["data"][0]["embedding"]))
    assert math.isclose(sum(x * x for x in decoded), 1.0, rel_tol=1e-6)
    assert (await llm.post("/v1/embeddings", json={"input": [1, 2]})).status_code == 400
    assert fake_llm.embed("", 4) == [1.0, 0.0, 0.0, 0.0]


async def test_llm_rerank_speaks_the_cohere_wire_weknora_uses(llm: httpx.AsyncClient) -> None:
    """cohererank/client.go: POST {base_url}/rerank {model, query, documents[, top_n]} →
    {results: [{index, relevance_score}]}; indexes unique and in range, scores 0..1."""
    documents: list[Any] = [
        "Confidentiality survives termination.",
        "Each party's liability is capped at the Fees paid.",
        {"text": "The cap on liability excludes gross negligence."},
        "liability",
    ]
    query = "What is the cap on liability?"
    body = (
        await llm.post("/v1/rerank", json={"model": "fake-rerank", "query": query, "documents": documents})
    ).json()
    rows = body["results"]
    assert body["model"] == "fake-rerank" and "document" not in rows[0]
    assert sorted(r["index"] for r in rows) == [0, 1, 2, 3]
    assert [r["index"] for r in rows] == [2, 1, 3, 0]  # best first, ties by index
    assert all(0.0 <= r["relevance_score"] <= 1.0 for r in rows)
    assert rows[0]["relevance_score"] == fake_llm.rerank_score(query, documents[2]["text"])
    assert rows[-1]["relevance_score"] == 0.0

    top = await llm.post(
        "/v1/rerank",
        json={"query": query, "documents": documents, "top_n": 2, "return_documents": True},
    )
    assert [(r["index"], r["document"]["text"]) for r in top.json()["results"]] == [
        (2, documents[2]["text"]),
        (1, documents[1]),
    ]
    assert fake_llm.rerank("", ["a"]) == [(0, 0.0)]
    for bad in (
        {"query": query, "documents": "x"},
        {"query": query, "documents": [1]},
        {"query": 1, "documents": []},
        {"query": query, "documents": [], "top_n": 0},
        {"query": query, "documents": [], "top_n": True},
    ):
        assert (await llm.post("/v1/rerank", json=bad)).status_code == 400, bad


async def test_llm_models_and_api_key() -> None:
    app = fake_llm.create_app(api_key="secret")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://llm") as http:
        assert (await http.get("/v1/models")).status_code == 401
        models = (await http.get("/v1/models", headers={"Authorization": "Bearer secret"})).json()
        assert {m["id"] for m in models["data"]} == {"fake-llm", "fake-embedding", "fake-rerank"}
        rerank = await http.post("/v1/rerank", json={"query": "q", "documents": ["q"]})
        assert rerank.status_code == 401
        assert (await http.get("/health")).status_code == 200
        bad = await http.post(
            "/v1/chat/completions",
            headers={"Authorization": "Bearer secret"},
            json={"messages": []},
        )
        assert bad.status_code == 400
