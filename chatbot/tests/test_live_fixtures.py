"""Replays of real WeKnora Lite v0.9.1 captures through the BFF (client → translator → resolver).

The fixtures were captured from a WeKnora Lite build of ``cf7befb`` (VERSION 0.9.1) driven by
``legalbot.mock.fake_llm``, with the corpus ingested by ``legalbot.ingest`` (README § Live run):

* ``weknora_v091_agent_chat.sse`` - one smart-reasoning turn, byte for byte as streamed
  (``POST /api/v1/agent-chat/:session_id``, question "What is the cap on liability?");
* ``weknora_v091_messages_load.json`` - ``GET /api/v1/messages/:session_id/load`` afterwards;
* ``weknora_v091_chunk_by_id.json`` - ``GET /api/v1/chunks/by-id/:id`` for the first cited chunk;
* ``weknora_v091_agent_chat_rerank_error.sse`` - the head of a turn of an agent without a
  rerank model: a terminal ``error`` frame, then heartbeats. WeKnora never closes that stream
  (it only ends after ``complete``, handler/session/stream.go:455-524).

Offsets in the captures refer to the uploaded text of ``docs-site/docs/contracts/msa.md`` at
capture time, pinned by :data:`MSA_SHA256`. Re-capture the fixtures when that page changes.
"""

from __future__ import annotations

import asyncio
import json
import re
from collections.abc import AsyncIterator, Callable
from pathlib import Path
from typing import Any, Final

import httpx
import pytest

from legalbot.anchors import AnchorStore, KnowledgeEntry, Page, build_page, load_site_config
from legalbot.bff.app import create_app
from legalbot.settings import Settings
from legalbot.weknora import ChatUpstream, EmbedClient, WeKnoraClient

ROOT: Final = Path(__file__).resolve().parents[1]
FIXTURES: Final = Path(__file__).parent / "fixtures"
SITE: Final = "http://localhost:8000/"  # the site_url the capture's corpus was ingested with
ORIGIN: Final = "http://localhost:8000"
BASE: Final = "http://weknora.internal:8080"
MSA_KNOWLEDGE_ID: Final = "f7a8352f-9662-45dc-9f42-69c94c7d7874"
MSA_SHA256: Final = "fc748775cbc41d5bfb751ca622925937855cd1ef1383e31869ce2370e9539a05"
CAP_CHUNK: Final = "768417e1-972b-45eb-8d15-bf17040d6537"  # § 9.2, cited first
SUPER_CAP_CHUNK: Final = "231f1c2c-c2d0-46c6-9634-a7b8c6df7065"  # § 9.4, cited second
CHANNEL: Final = "ch-live"
_UUID: Final = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")

CHAT_SSE: Final = (FIXTURES / "weknora_v091_agent_chat.sse").read_bytes()
RERANK_ERROR_SSE: Final = (FIXTURES / "weknora_v091_agent_chat_rerank_error.sse").read_bytes()
LOAD: Final = json.loads((FIXTURES / "weknora_v091_messages_load.json").read_text("utf-8"))
CHUNK: Final = json.loads((FIXTURES / "weknora_v091_chunk_by_id.json").read_text("utf-8"))


def frames_of(raw: bytes) -> list[dict[str, Any]]:
    return [json.loads(line[5:]) for line in raw.decode("utf-8").splitlines() if line.startswith("data:")]


FRAMES: Final = frames_of(CHAT_SSE)
SESSION_ID: Final = str(FRAMES[0]["session_id"])


def without(raw: bytes, kind: str) -> bytes:
    """The capture minus every event of one ``response_type`` (gin events end in a blank line)."""
    events = raw.decode("utf-8").split("\n\n")
    kept = [e for e in events if f'"response_type":"{kind}"' not in e]
    return "\n\n".join(kept).encode("utf-8")


@pytest.fixture(scope="module")
def msa_page() -> Page:
    config = load_site_config(ROOT / "docs-site" / "zensical.toml")
    raw = (ROOT / "docs-site" / "docs" / "contracts" / "msa.md").read_bytes()
    page, problems = build_page("contracts/msa.md", raw, config, config.new_markdown(), {})
    assert not problems
    assert page["sha256"] == MSA_SHA256, "msa.md changed since the capture: re-capture fixtures"
    return page


@pytest.fixture(scope="module")
def store(msa_page: Page) -> AnchorStore:
    knowledge = {MSA_KNOWLEDGE_ID: KnowledgeEntry(src=msa_page["src"], sha256=msa_page["sha256"])}
    return AnchorStore(SITE, "kb-live", knowledge, {msa_page["src"]: msa_page})


# --------------------------------------------------------------------------- fake WeKnora


class ReplayStream(httpx.AsyncByteStream):
    """Streams ``raw`` in small pieces (frames and tags cross reads), then optionally hangs
    the way WeKnora does after a terminal ``error`` frame. ``closed`` is set when the client
    closes the response, which is what ends the upstream connection in production."""

    def __init__(self, raw: bytes, *, hang: bool) -> None:
        self._raw, self._hang = raw, hang
        self.closed = asyncio.Event()

    async def __aiter__(self) -> AsyncIterator[bytes]:
        for start in range(0, len(self._raw), 7):
            yield self._raw[start : start + 7]
        if self._hang:
            await asyncio.Event().wait()  # heartbeats only: no frame of interest arrives

    async def aclose(self) -> None:
        self.closed.set()


class LiveReplay:
    """Serves the captures on the API-key or the embed routes, whichever the client uses."""

    def __init__(
        self,
        sse: bytes = CHAT_SSE,
        *,
        chunks: dict[str, Any] | None = None,
        load: dict[str, Any] = LOAD,
        hang_after_stream: bool = False,
    ) -> None:
        self.sse = sse
        self.chunks = {CHUNK["data"]["id"]: CHUNK} if chunks is None else chunks
        self.load = load
        self.hang = hang_after_stream
        self.streams: list[ReplayStream] = []
        self.paths: list[str] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/api/v1").removeprefix(f"/embed/{CHANNEL}")
        self.paths.append(f"{request.method} {path}")
        if path == "/exchange":  # WeKnora Lite has no Redis, hence no session tokens
            return httpx.Response(503, json={"error": "session tokens unavailable"})
        if request.method == "POST" and path == "/sessions":
            return httpx.Response(201, json={"success": True, "data": {"id": SESSION_ID, "sig": "sig-live"}})
        if path == f"/agent-chat/{SESSION_ID}":
            self.streams.append(ReplayStream(self.sse, hang=self.hang))
            headers = {"content-type": "text/event-stream;charset=utf-8"}
            return httpx.Response(200, headers=headers, stream=self.streams[-1])
        if path.startswith(("/chunks/by-id/", "/chunks/")):
            chunk = self.chunks.get(path.rsplit("/", 1)[1])
            return httpx.Response(200, json=chunk) if chunk else httpx.Response(404, json={})
        if path == f"/messages/{SESSION_ID}/load":
            return httpx.Response(200, json=self.load)
        return httpx.Response(404, json={"error": "not found"})


def apikey_client(replay: LiveReplay) -> ChatUpstream:
    return WeKnoraClient(
        BASE,
        "sk-test",
        agent_id="agent-live",
        knowledge_base_ids=["kb-live"],
        transport=httpx.MockTransport(replay),
    )


def embed_client(replay: LiveReplay) -> ChatUpstream:
    return EmbedClient(BASE, CHANNEL, "em_test", ORIGIN, transport=httpx.MockTransport(replay))


CLIENTS: Final[dict[str, Callable[[LiveReplay], ChatUpstream]]] = {
    "apikey": apikey_client,
    "embed": embed_client,
}


async def ask(
    store: AnchorStore, upstream: ChatUpstream, **overrides: Any
) -> list[tuple[str, dict[str, Any]]]:
    settings = Settings(
        upstream_mode="apikey",
        docs_site_url=SITE,
        bff_secret=b"s" * 32,
        allowed_origins=frozenset({ORIGIN}),
        **overrides,
    )
    app = create_app(settings, store=store, upstream=upstream)
    transport = httpx.ASGITransport(app=app, client=("203.0.113.9", 50000))
    async with httpx.AsyncClient(transport=transport, base_url="http://bff.test") as http:
        response = await http.post(
            "/api/chat",
            json={"message": "What is the cap on liability?"},
            headers={"origin": ORIGIN},
        )
    assert response.status_code == 200
    body = response.text
    events = [
        (block.split("\n")[0][7:], json.loads(block.split("\n")[1][6:]))
        for block in body.split("\n\n")
        if block.strip()
    ]
    conversation = events[0][1]["conversation"]
    assert_no_internal_leaks(body.replace(conversation, ""))
    return events


def assert_no_internal_leaks(body: str) -> None:
    """No id, tool, model, usage or citation markup from the capture reaches the public."""
    internal = set(_UUID.findall(CHAT_SSE.decode("utf-8")))
    assert {CAP_CHUNK, SUPER_CAP_CHUNK, SESSION_ID} <= internal
    leaked = [value for value in internal if value in body]
    assert not leaked
    for marker in ("<kb", "&lt;kb", "\\u003ckb", "chunk_id", "kb_id", "search_knowledge"):
        assert marker not in body
    for marker in ("tool_call", "tool_result", "prompt_tokens", "model_id", "Calling tool"):
        assert marker not in body


# --------------------------------------------------------------------------- facts


def test_capture_shapes_that_decide_the_resolver_strategy() -> None:
    """What agent mode actually provides (README § Live run). If WeKnora changes any of
    these, the resolver's assumptions need revisiting."""
    kinds = [f["response_type"] for f in FRAMES]
    assert kinds[0] == "agent_query" and kinds[-1] == "complete"
    assert "references" not in kinds  # agent mode streams no references event
    (result,) = [f for f in FRAMES if f["response_type"] == "tool_result"]
    rows = result["data"]["results"]
    assert result["data"]["display_type"] == "search_results" and len(rows) == 10
    row = next(r for r in rows if r["chunk_id"] == CAP_CHUNK)
    # search rows: child chunk ids and locators, but no start_at/end_at and no parent id
    assert "start_at" not in row and "end_at" not in row and "parent_chunk_id" not in row
    assert row["knowledge_id"] == MSA_KNOWLEDGE_ID and row["knowledge_metadata"] == ""
    assert [loc["type"] for loc in row["source_locators"]] == ["text"]
    # the cited tag is WeKnora's rewrite of the model's <ref id="chunk://N"/>
    final = FRAMES[-1]["data"]["final_content"]
    assert f'chunk_id="{CAP_CHUNK}"' in final and f'chunk_id="{SUPER_CAP_CHUNK}"' in final
    # persisted turn: no knowledge_references, the rows only inside agent_steps
    assistant = [m for m in LOAD["data"] if m["role"] == "assistant"]
    assert assistant and all(m["knowledge_references"] == [] for m in assistant)
    persisted = assistant[0]["agent_steps"][0]["tool_calls"][0]["result"]["data"]["results"]
    assert [r["chunk_id"] for r in persisted] == [r["chunk_id"] for r in rows]
    # chunk by id: exact start_at/end_at, a parent, and a locator no narrower than the chunk
    chunk = CHUNK["data"]
    assert chunk["parent_chunk_id"] and chunk["start_at"] < chunk["end_at"]
    (locator,) = chunk["source_locators"]
    assert locator["start"] <= chunk["start_at"] and locator["end"] >= chunk["end_at"] - 1


def test_chunk_offsets_are_code_points_into_the_uploaded_text(msa_page: Page) -> None:
    chunk = CHUNK["data"]
    assert msa_page["text"][chunk["start_at"] : chunk["end_at"]].strip() == chunk["content"].strip()


# --------------------------------------------------------------------------- replays


@pytest.mark.parametrize("mode", sorted(CLIENTS))
async def test_real_turn_streams_deep_linked_citations(store: AnchorStore, mode: str) -> None:
    replay = LiveReplay()
    events = await ask(store, CLIENTS[mode](replay))
    kinds = [kind for kind, _ in events]
    assert kinds[0] == "meta" and kinds[-1] == "done" and "error" not in kinds
    assert {data["stage"] for kind, data in events if kind == "status"} <= {
        "reasoning",
        "searching",
        "writing",
    }
    citations = [data for kind, data in events if kind == "citation"]
    assert [(c["n"], c["url"]) for c in citations] == [
        (1, f"{SITE}contracts/msa/#s9-2"),
        (2, f"{SITE}contracts/msa/#s9-4"),
    ]
    assert citations[0]["section_title"] == "§ 9.2 Cap on Liability"
    assert set(citations[0]) == {"n", "url", "page_title", "section_title", "quote", "status"}
    done = events[-1][1]
    streamed = "".join(data["text"] for kind, data in events if kind == "delta")
    assert streamed == done["answer"]
    assert done["answer"].count("[1]") == 1 and done["answer"].count("[2]") == 1
    assert "aggregate liability" in done["answer"]
    assert done["citations"] == citations
    # the rows of the live tool_result were enough: no chunk fetch, no history load
    assert not [p for p in replay.paths if "/chunks/" in p or "/load" in p]


async def test_history_rows_resolve_tags_when_the_stream_had_no_tool_result(
    store: AnchorStore,
) -> None:
    """Agent turns persist ``knowledge_references: []``; ``agent_steps`` keeps the rows."""
    replay = LiveReplay(without(CHAT_SSE, "tool_result"), chunks={})
    events = await ask(store, apikey_client(replay))
    assert f"GET /messages/{SESSION_ID}/load" in replay.paths
    urls = [data["url"] for kind, data in events if kind == "citation"]
    assert urls == [f"{SITE}contracts/msa/#s9-2", f"{SITE}contracts/msa/#s9-4"]


async def test_chunk_by_id_resolves_a_tag_missing_from_every_row(store: AnchorStore) -> None:
    empty_history = {"success": True, "data": [{"role": "assistant", "knowledge_references": []}]}
    replay = LiveReplay(without(CHAT_SSE, "tool_result"), load=empty_history)
    events = await ask(store, apikey_client(replay))
    assert f"GET /chunks/by-id/{CAP_CHUNK}" in replay.paths
    urls = [data["url"] for kind, data in events if kind == "citation"]
    assert urls == [f"{SITE}contracts/msa/#s9-2"]  # the super-cap chunk was not captured
    assert events[-1][0] == "done" and events[-1][1]["answer"].count("[1]") == 1


@pytest.mark.parametrize("mode", sorted(CLIENTS))
async def test_terminal_error_frame_ends_the_turn_although_weknora_keeps_streaming(
    store: AnchorStore, mode: str
) -> None:
    """The rerank-less agent's stream: ``error`` with ``done: true``, then heartbeats forever.
    The client must stop reading at the error frame and close the connection."""
    replay = LiveReplay(RERANK_ERROR_SSE, hang_after_stream=True)
    events = await asyncio.wait_for(ask(store, CLIENTS[mode](replay)), timeout=5)
    assert [kind for kind, _ in events] == ["meta", "status", "error"]
    assert "rerank" not in json.dumps(events)  # upstream error text never reaches the public
    (stream,) = replay.streams
    assert stream.closed.is_set()
