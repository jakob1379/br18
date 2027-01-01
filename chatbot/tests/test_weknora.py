"""Tests for legalbot.weknora: SSE parsing, envelopes, API-key and embed clients."""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Callable
from typing import Any

import httpx
import pytest

from legalbot.weknora import (
    ChatUpstream,
    DuplicateKnowledgeError,
    EmbedClient,
    SSEParser,
    UpstreamConv,
    UpstreamError,
    UpstreamTimeout,
    WeKnoraClient,
    iter_stream_responses,
)

BASE = "http://weknora.internal:8080"
SECRET_BODY = "pq: relation tenants does not exist (SQLSTATE 42P01)"


def sse(*frames: dict[str, Any], sep: str = "\n") -> bytes:
    return "".join(f"event: message{sep}data: {json.dumps(f)}{sep}{sep}" for f in frames).encode()


async def chunks(*parts: bytes) -> AsyncIterator[bytes]:
    for part in parts:
        yield part


async def collect(it: AsyncIterator[dict[str, Any]]) -> list[dict[str, Any]]:
    return [frame async for frame in it]


def stream_response(body: bytes, status: int = 200) -> httpx.Response:
    return httpx.Response(status, headers={"content-type": "text/event-stream"}, content=body)


def ok(data: object, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json={"success": True, "data": data})


# --------------------------------------------------------------------------- SSE parser


class TestSSEParser:
    def test_lf_crlf_and_cr_line_endings(self) -> None:
        for sep in ("\n", "\r\n", "\r"):
            events = SSEParser().feed(f"event: message{sep}data: x{sep}{sep}".encode())
            assert [(e.event, e.data) for e in events] == [("message", "x")]

    def test_crlf_split_across_reads_is_one_line_ending(self) -> None:
        parser = SSEParser()
        assert parser.feed(b"data: a\r") == []
        assert parser.feed(b"\n") == []
        events = parser.feed(b"\r") + parser.feed(b"\n")
        assert [e.data for e in events] == ["a"]

    def test_lone_lf_after_split_cr_still_counts_as_blank_line(self) -> None:
        parser = SSEParser()
        parser.feed(b"data: a\r")
        parser.feed(b"\n")  # completes the CRLF
        assert [e.data for e in parser.feed(b"\n")] == ["a"]  # the blank line dispatches

    def test_multiline_data_comments_bom_and_byte_splits(self) -> None:
        raw = '\ufeff: padding\ndata: {"a":\ndata:  1}\nid: 7\n\n'.encode()
        parser = SSEParser()
        events = [e for i in range(len(raw)) for e in parser.feed(raw[i : i + 1])]
        assert [e.data for e in events] == ['{"a":\n 1}']

    def test_multibyte_utf8_split_across_reads(self) -> None:
        raw = "data: § 9.2 Ærø\n\n".encode()
        parser = SSEParser()
        events = parser.feed(raw[:8]) + parser.feed(raw[8:])
        assert events[0].data == "§ 9.2 Ærø"

    def test_large_lines_up_to_limit_and_rejects_beyond(self) -> None:
        big = "x" * (4 * 1024 * 1024)
        assert SSEParser().feed(f"data: {big}\n\n".encode())[0].data == big
        with pytest.raises(UpstreamError) as exc:
            SSEParser(max_line_bytes=1024).feed(b"data: " + b"y" * 2048)
        assert exc.value.code == "sse_line_too_large"

    def test_incomplete_event_at_eof_raises(self) -> None:
        parser = SSEParser()
        parser.feed(b'data: {"response_type":"answer"}\n')
        with pytest.raises(UpstreamError):
            parser.close()


class TestIterStreamResponses:
    async def test_skips_heartbeats_and_stops_after_complete(self) -> None:
        body = sse(
            {"response_type": "agent_query", "session_id": "s1"},
            {"response_type": "heartbeat"},
            {"response_type": "answer", "content": 'Hi <kb doc="x" chunk_id="c1" />'},
            {"response_type": "complete", "done": True, "data": {"final_content": "Hi"}},
            {"response_type": "answer", "content": "after terminal"},
        )
        frames = await collect(iter_stream_responses(chunks(body[:10], body[10:])))
        assert [f["response_type"] for f in frames] == ["agent_query", "answer", "complete"]

    async def test_error_frame_with_done_is_yielded_and_terminal(self) -> None:
        body = sse({"response_type": "error", "done": True, "content": "x"})
        frames = await collect(iter_stream_responses(chunks(body)))
        assert frames[0]["response_type"] == "error"

    async def test_stream_without_terminal_frame_raises(self) -> None:
        with pytest.raises(UpstreamError) as exc:
            await collect(iter_stream_responses(chunks(sse({"response_type": "answer"}))))
        assert exc.value.code == "incomplete_stream"

    async def test_malformed_json_raises(self) -> None:
        with pytest.raises(UpstreamError) as exc:
            await collect(iter_stream_responses(chunks(b"data: {not json\n\n")))
        assert exc.value.code == "bad_event"


# --------------------------------------------------------------------------- API-key client


def apikey_client(handler: Callable[[httpx.Request], httpx.Response], **kw: Any) -> WeKnoraClient:
    return WeKnoraClient(
        BASE + "/api/v1/",
        "sk-test",
        agent_id="agent-1",
        knowledge_base_ids=["kb-1"],
        transport=httpx.MockTransport(handler),
        **kw,
    )


class TestWeKnoraClient:
    async def test_chat_round_trip_uses_hardcoded_payload(self) -> None:
        seen: list[httpx.Request] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen.append(request)
            assert request.headers["X-API-Key"] == "sk-test"
            if request.url.path == "/api/v1/sessions":
                return ok({"id": "sess-1"}, 201)
            assert request.url.path == "/api/v1/agent-chat/sess-1"
            return stream_response(
                sse(
                    {"response_type": "agent_query"},
                    {"response_type": "complete", "done": True},
                    sep="\r\n",
                )
            )

        async with apikey_client(handler) as client:
            assert isinstance(client, ChatUpstream)
            conv = await client.new_conversation()
            frames = await collect(client.stream(conv, "Is § 9.2 capped?", "203.0.113.9"))
        assert conv == UpstreamConv("sess-1", None)
        assert [f["response_type"] for f in frames] == ["agent_query", "complete"]
        assert json.loads(seen[1].content) == {
            "query": "Is § 9.2 capped?",
            "agent_id": "agent-1",
            "agent_enabled": True,
            "knowledge_base_ids": ["kb-1"],
            "web_search_enabled": False,
            "disable_title": True,
            "channel": "api",
        }

    async def test_http_error_never_leaks_body(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(500, json={"success": False, "message": SECRET_BODY})

        async with apikey_client(handler) as client:
            with pytest.raises(UpstreamError) as exc:
                await collect(client.stream(UpstreamConv("s1"), "q"))
        assert exc.value.status == 500
        assert SECRET_BODY not in str(exc.value)

    async def test_non_sse_200_is_rejected(self) -> None:
        async with apikey_client(lambda r: ok({})) as client:
            with pytest.raises(UpstreamError) as exc:
                await collect(client.stream(UpstreamConv("s1"), "q"))
        assert exc.value.code == "bad_content_type"

    async def test_rate_limit_carries_retry_after(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(429, headers={"Retry-After": "12"}, json={"error": "rate limit exceeded"})

        async with apikey_client(handler) as client:
            with pytest.raises(UpstreamError) as exc:
                await client.create_session()
        assert (exc.value.status, exc.value.retry_after) == (429, 12)

    async def test_success_false_envelope_is_an_error(self) -> None:
        async with apikey_client(lambda r: httpx.Response(200, json={"success": False})) as client:
            with pytest.raises(UpstreamError) as exc:
                await client.list_models()
        assert exc.value.code == "bad_envelope"

    async def test_timeout_maps_to_upstream_timeout(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("slow", request=request)

        async with apikey_client(handler) as client:
            with pytest.raises(UpstreamTimeout):
                await client.create_session()

    async def test_get_chunk_404_and_untrusted_ids(self) -> None:
        paths: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            paths.append(request.url.path)
            if request.url.path.endswith("/c-ok"):
                return ok({"id": "c-ok", "source_locators": [{"type": "text", "start": 0, "end": 5}]})
            return httpx.Response(404, json={"success": False})

        async with apikey_client(handler) as client:
            conv = UpstreamConv("s1")
            chunk = await client.get_chunk(conv, "c-ok")
            assert chunk is not None and chunk["id"] == "c-ok"
            assert await client.get_chunk(conv, "missing") is None
            assert await client.get_chunk(conv, "../../knowledge-bases") is None
            assert await client.get_chunk(conv, "a/b") is None
        assert paths == ["/api/v1/chunks/by-id/c-ok", "/api/v1/chunks/by-id/missing"]

    async def test_load_messages(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            assert request.url.path == "/api/v1/messages/s1/load"
            assert request.url.params["limit"] == "5"
            return ok([{"role": "assistant", "knowledge_references": []}])

        async with apikey_client(handler) as client:
            messages = await client.load_messages(UpstreamConv("s1"))
        assert messages[0]["role"] == "assistant"

    async def test_upload_markdown_multipart_fields(self) -> None:
        captured: dict[str, bytes] = {}

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.url.path == "/api/v1/knowledge-bases/kb-1/knowledge/file"
            assert request.headers["content-type"].startswith("multipart/form-data")
            captured["body"] = request.content
            return ok({"id": "k-1", "parse_status": "pending"})

        async with apikey_client(handler) as client:
            k = await client.upload_markdown(
                "kb-1",
                "contracts/msa.md",
                "# MSA\n\nText",
                {"page_url": "contracts/msa/", "sha256": "ab"},
            )
        body = captured["body"].decode()
        assert k["id"] == "k-1"
        assert 'name="fileName"\r\n\r\ncontracts/msa.md' in body
        assert 'name="channel"\r\n\r\napi' in body
        assert '{"page_url":"contracts/msa/","sha256":"ab"}' in body
        assert 'filename="msa.md"' in body and "# MSA\n\nText" in body

    async def test_upload_duplicate_raises_with_existing(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                409,
                json={
                    "success": False,
                    "code": "duplicate_file",
                    "message": "dup",
                    "data": {"id": "k-old"},
                },
            )

        async with apikey_client(handler) as client:
            with pytest.raises(DuplicateKnowledgeError) as exc:
                await client.upload_markdown("kb-1", "a.md", "x", {})
        assert exc.value.existing == {"id": "k-old"}
        assert exc.value.status == 409

    async def test_upload_rejects_non_string_metadata(self) -> None:
        async with apikey_client(lambda r: ok({})) as client:
            with pytest.raises(ValueError):
                await client.upload_markdown("kb-1", "a.md", "x", {"n": 1})  # type: ignore[dict-item]

    async def test_batch_delete_splits_into_batches_of_200(self) -> None:
        sizes: list[int] = []

        def handler(request: httpx.Request) -> httpx.Response:
            sizes.append(len(json.loads(request.content)["ids"]))
            return ok({"task_id": "t"})

        async with apikey_client(handler) as client:
            await client.batch_delete_knowledge("kb-1", [f"k{i}" for i in range(450)])
        assert sizes == [200, 200, 50]

    def test_stream_requires_agent_and_kb(self) -> None:
        client = WeKnoraClient(BASE, "k")
        with pytest.raises(RuntimeError):
            client.build_chat_payload("q")

    def test_base_url_must_be_http(self) -> None:
        with pytest.raises(ValueError):
            WeKnoraClient("file:///etc/passwd")


# --------------------------------------------------------------------------- embed client


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class EmbedServer:
    """Minimal embed-route fake that checks the headers WeKnora requires."""

    def __init__(self) -> None:
        self.exchanges = 0
        self.requests: list[httpx.Request] = []
        self.reject_next_session_token = False
        self.exchange_error: str | None = None  # 503 body, e.g. WeKnora Lite (no Redis)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.headers["Origin"] == "https://docs.example"
        auth = request.headers["Authorization"]
        path = request.url.path.removeprefix("/api/v1/embed/ch-1")
        if path == "/exchange":
            assert auth == "Embed em_publish"
            self.exchanges += 1
            if self.exchange_error is not None:
                return httpx.Response(503, json={"error": self.exchange_error})
            return ok({"session_token": f"ems_{self.exchanges}", "expires_in": 1800})
        if self.exchange_error is None:
            assert auth.startswith("Embed ems_"), "publish token must only reach /exchange"
        if self.reject_next_session_token:
            self.reject_next_session_token = False
            return httpx.Response(401, json={"error": "invalid embed channel or token"})
        if path == "/sessions":
            return ok({"id": "s-9", "sig": "sig-9"}, 201)
        assert path.startswith("/chunks/") or request.headers.get("X-Embed-Session") == "sig-9"
        if path == "/agent-chat/s-9":
            body = json.loads(request.content)
            assert body == {"query": "q", "web_search_enabled": False, "disable_title": True}
            return stream_response(sse({"response_type": "complete", "done": True}))
        if path == "/chunks/c-1":
            return ok({"id": "c-1", "knowledge_id": "k-1"})
        if path == "/chunks/c-other-kb":
            return httpx.Response(403, json={"error": "chunk not accessible"})
        if path == "/messages/s-9/load":
            return ok([{"role": "assistant"}])
        return httpx.Response(404, json={"error": "not found"})


def embed_client(server: EmbedServer, clock: FakeClock) -> EmbedClient:
    return EmbedClient(
        BASE,
        "ch-1",
        "em_publish",
        "https://docs.example/",
        transport=httpx.MockTransport(server),
        clock=clock,
    )


class TestEmbedClient:
    async def test_full_conversation_with_headers(self) -> None:
        server, clock = EmbedServer(), FakeClock()
        async with embed_client(server, clock) as client:
            conv = await client.new_conversation("198.51.100.7")
            frames = await collect(client.stream(conv, "q", "198.51.100.7"))
            chunk = await client.get_chunk(conv, "c-1", "198.51.100.7")
            forbidden = await client.get_chunk(conv, "c-other-kb")
            messages = await client.load_messages(conv, "198.51.100.7")
        assert conv == UpstreamConv("s-9", "sig-9")
        assert frames[-1]["response_type"] == "complete"
        assert chunk == {"id": "c-1", "knowledge_id": "k-1"}
        assert forbidden is None
        assert messages == [{"role": "assistant"}]
        assert server.exchanges == 1
        forwarded = {r.headers.get("X-Forwarded-For") for r in server.requests[1:]}
        assert forwarded == {"198.51.100.7", None}

    async def test_refreshes_token_before_expiry(self) -> None:
        server, clock = EmbedServer(), FakeClock()
        async with embed_client(server, clock) as client:
            await client.new_conversation()
            clock.now += 1200  # still > 20% of the TTL left
            await client.new_conversation()
            assert server.exchanges == 1
            clock.now += 300  # inside the refresh margin
            await client.new_conversation()
        assert server.exchanges == 2
        assert server.requests[-1].headers["Authorization"] == "Embed ems_2"

    async def test_reexchanges_once_on_401(self) -> None:
        server, clock = EmbedServer(), FakeClock()
        async with embed_client(server, clock) as client:
            conv = await client.new_conversation()
            server.reject_next_session_token = True
            frames = await collect(client.stream(conv, "q"))
        assert frames[-1]["response_type"] == "complete"
        assert server.exchanges == 2

    async def test_without_session_tokens_uses_the_publish_token(self) -> None:
        """WeKnora Lite has no Redis: ``/exchange`` is 503 but every embed route accepts the
        publish token (middleware/embed_auth.go:99-110). Retry ``/exchange`` later."""
        server, clock = EmbedServer(), FakeClock()
        server.exchange_error = "session tokens unavailable"
        async with embed_client(server, clock) as client:
            conv = await client.new_conversation()
            frames = await collect(client.stream(conv, "q"))
            assert frames[-1]["response_type"] == "complete"
            assert await client.get_chunk(conv, "c-1") == {"id": "c-1", "knowledge_id": "k-1"}
            assert server.exchanges == 1
            assert server.requests[-1].headers["Authorization"] == "Embed em_publish"

            server.exchange_error = None  # e.g. Redis came back
            clock.now += 301
            await client.new_conversation()
        assert server.exchanges == 2
        assert server.requests[-1].headers["Authorization"] == "Embed ems_2"

    async def test_other_exchange_failures_still_fail(self) -> None:
        server, clock = EmbedServer(), FakeClock()
        server.exchange_error = "workspace unavailable"
        async with embed_client(server, clock) as client:
            with pytest.raises(UpstreamError) as err:
                await client.new_conversation()
        assert err.value.status == 503
        assert len(server.requests) == 1

    async def test_spoofed_client_ip_is_not_forwarded(self) -> None:
        server, clock = EmbedServer(), FakeClock()
        async with embed_client(server, clock) as client:
            await client.new_conversation("1.2.3.4, 10.0.0.1")
        assert "X-Forwarded-For" not in server.requests[-1].headers

    def test_rejects_session_token_as_publish_token(self) -> None:
        with pytest.raises(ValueError):
            EmbedClient(BASE, "ch-1", "ems_abc", "https://docs.example")
        with pytest.raises(ValueError):
            EmbedClient(BASE, "../x", "em_abc", "https://docs.example")

    def test_stream_requires_sig(self) -> None:
        client = EmbedClient(BASE, "ch-1", "em_abc", "https://docs.example")
        with pytest.raises(ValueError):
            client.stream(UpstreamConv("s-1"), "q")


def test_upstream_conv_round_trip_and_validation() -> None:
    conv = UpstreamConv("s-1", "sig")
    assert UpstreamConv.from_dict(json.loads(json.dumps(conv.to_dict()))) == conv
    with pytest.raises(ValueError):
        UpstreamConv.from_dict({"session_id": "../x"})


class RevokingEmbedServer:
    """Embed server whose current session token can be revoked (Redis flush, rotation)."""

    def __init__(self) -> None:
        self.exchanges = 0
        self.valid = ""
        self.streams_open = 0
        self.streams_closed = 0

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/exchange"):
            self.exchanges += 1
            await asyncio.sleep(0.01)
            self.valid = f"ems_{self.exchanges}"
            return ok({"session_token": self.valid, "expires_in": 1800})
        await asyncio.sleep(0.01)
        if request.headers["authorization"] != f"Embed {self.valid}":
            return httpx.Response(401, json={"error": "invalid"})
        if "/agent-chat/" in path:
            return httpx.Response(200, headers={"content-type": "text/event-stream"}, stream=self._endless())
        return ok({"id": "c1", "knowledge_id": "k1"})

    def _endless(self) -> httpx.AsyncByteStream:
        server = self

        class Body(httpx.AsyncByteStream):
            async def __aiter__(self) -> AsyncIterator[bytes]:
                server.streams_open += 1
                while True:
                    yield b'data: {"response_type":"answer","content":"x"}\n\n'
                    await asyncio.sleep(0.001)

            async def aclose(self) -> None:  # httpx closes the response (and connection)
                server.streams_closed += 1

        return Body()


class TestEmbedTokenLifecycle:
    def client(self, server: RevokingEmbedServer) -> EmbedClient:
        return EmbedClient(
            "http://wk:8080", "ch1", "em_x", "https://site", transport=httpx.MockTransport(server)
        )

    async def test_a_burst_of_401s_shares_one_exchange(self) -> None:
        server = RevokingEmbedServer()
        async with self.client(server) as client:
            await client.fetch_chunk("c1")
            server.valid = "revoked"
            results = await asyncio.gather(*(client.fetch_chunk("c1") for _ in range(10)))
        assert all(r == {"id": "c1", "knowledge_id": "k1"} for r in results)
        assert server.exchanges == 2

    async def test_closing_the_chat_closes_the_upstream_stream_at_once(self) -> None:
        server = RevokingEmbedServer()
        async with self.client(server) as client:
            frames = client.agent_chat("s1", "sig", {"query": "q"})
            assert (await anext(frames))["content"] == "x"
            await frames.aclose()
            assert (server.streams_open, server.streams_closed) == (1, 1)
