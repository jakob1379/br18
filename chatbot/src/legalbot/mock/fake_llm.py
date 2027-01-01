"""Deterministic OpenAI-compatible fake LLM + embeddings, good enough to drive WeKnora Lite.

Run it with::

    python -m legalbot.mock.fake_llm --port 8090 [--dim 256] [--model fake-llm]

Endpoints: ``GET /v1/models``, ``POST /v1/embeddings``, ``POST /v1/chat/completions``
(``stream`` true/false, ``stream_options.include_usage``) and ``POST /v1/rerank``. Set
``FAKE_LLM_API_KEY`` to require ``Authorization: Bearer <key>``.

How chat requests are answered (WeKnora ``cf7befb`` call sites in brackets):

1. **Agent ReAct round** (``tools`` offered, ``search_knowledge`` among them, no tool result
   since the last user turn; agent/think.go): a ``search_knowledge`` tool call with the user's
   query, stripped of the ``<runtime_context>`` envelope (agent/observe.go
   ``RenderUserTurnContent``).
2. **Sources present**: WeKnora shows retrieved chunks as ``<chunk id="chunk://N" …>`` inside a
   ``<retrieval>`` block (modelcontext/model_output.go ``renderKnowledgeChunks``) and tells the
   model to cite with exactly ``<ref id="chunk://N"/>`` inline (modelcontext/citations.go
   ``citationEnabledProtocolPrompt``). The answer quotes the first two retrieved chunks and
   cites each with that tag. Only chunks inside ``<retrieval>`` blocks count, so navigation
   handles from the runtime context are never cited. A finished ReAct turn ends with plain
   text and ``finish_reason: "stop"`` (agent/observe.go ``analyzeResponse``).
3. **Auxiliary prompts** (config/prompt_templates): query rewrite (JSON with
   ``rewrite_query``/``intent`` or plain), session title, document profile / KB description
   (strict JSON), keyword extraction, question generation, graph extraction (``[]``).
4. Anything else: a short fixed reply (model connectivity checks).

Embeddings are L2-normalised hashed bag-of-words vectors (blake2b of each lower-cased word
picks a dimension and a sign), so texts sharing words get positive cosine similarity.

Rerank speaks the Cohere/Jina wire format that WeKnora's ``generic`` provider uses
(models/api/cohererank/client.go: ``POST {base_url}/rerank`` with ``{model, query,
documents[, top_n, return_documents]}`` → ``{results: [{index, relevance_score}]}``). With
``RERANK_BASE_URL=http://host:8090/v1`` that is ``/v1/rerank``. The score is the share of the
query's distinct words found in the document: deterministic, in ``[0, 1]`` (WeKnora's
default ``score_scale`` is ``probability``), highest first, ties by index.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import json
import math
import os
import re
import struct
from collections.abc import AsyncIterator, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Final

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse

__all__ = [
    "DEFAULT_DIM",
    "DEFAULT_MODEL",
    "SEARCH_TOOL",
    "Reply",
    "ToolCall",
    "create_app",
    "embed",
    "plan_reply",
    "rerank",
    "rerank_score",
]

DEFAULT_MODEL: Final = "fake-llm"
DEFAULT_EMBED_MODEL: Final = "fake-embedding"
DEFAULT_RERANK_MODEL: Final = "fake-rerank"
DEFAULT_DIM: Final = 256
SEARCH_TOOL: Final = "search_knowledge"
_CREATED: Final = 1_700_000_000  # fixed so responses are byte-for-byte reproducible
_MAX_BODY_BYTES: Final = 8 * 1024 * 1024
_MAX_DIM: Final = 8192
_DELTA_SIZE: Final = 16
_WORD: Final = re.compile(r"\w+")
_RETRIEVAL: Final = re.compile(r"<retrieval\b[^>]*>(.*?)</retrieval>", re.DOTALL)
_CHUNK: Final = re.compile(
    r'<chunk\s+id="(chunk://[1-9][0-9]*)"[^>]*>(.*?)</chunk>', re.DOTALL | re.IGNORECASE
)
_CONTENT: Final = re.compile(r"<content>(.*?)</content>", re.DOTALL)
_ENVELOPE: Final = re.compile(r"<(runtime_context|must_use)\b[^>]*>.*?</\1>", re.DOTALL)
_USER_QUESTION: Final = re.compile(r"##\s*(?:User Question(?: to Rewrite)?)\s*\n(.*?)(?:\n##|\Z)", re.DOTALL)
_TAG: Final = re.compile(r"<[^>]+>")
_MD_LINK: Final = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_LIST_MARKER: Final = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_NO_ANSWER: Final = "The retrieved documents do not contain provisions that answer this question."

# --------------------------------------------------------------------------- embeddings


def embed(text: str, dim: int) -> list[float]:
    """Deterministic, L2-normalised hashed bag-of-words vector of ``dim`` floats.

    An input without words maps to a fixed unit vector, never to zeros (cosine of a zero
    vector is undefined and breaks vector stores).
    """
    vector = [0.0] * dim
    for word in _WORD.findall(text.lower()):
        digest = hashlib.blake2b(word.encode(), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        vector[value % dim] += 1.0 if (value >> 63) & 1 else -1.0
    norm = math.sqrt(sum(x * x for x in vector))
    if norm == 0.0:
        vector[0] = 1.0
        return vector
    return [x / norm for x in vector]


def rerank_score(query: str, document: str) -> float:
    """Share of the query's distinct (lower-cased) words that occur in ``document``."""
    wanted = set(_WORD.findall(query.lower()))
    if not wanted:
        return 0.0
    return len(wanted & set(_WORD.findall(document.lower()))) / len(wanted)


def rerank(query: str, documents: Sequence[str], top_n: int | None = None) -> list[tuple[int, float]]:
    """``(index, score)`` best first (ties: lower index first), at most ``top_n`` rows."""
    scored = sorted(
        ((i, rerank_score(query, doc)) for i, doc in enumerate(documents)),
        key=lambda row: (-row[1], row[0]),
    )
    return scored if top_n is None else scored[:top_n]


def _encode_vector(vector: Sequence[float], encoding: str) -> list[float] | str:
    """OpenAI ``encoding_format``: floats, or base64 of little-endian float32."""
    if encoding == "base64":
        return base64.b64encode(struct.pack(f"<{len(vector)}f", *vector)).decode()
    return list(vector)


# --------------------------------------------------------------------------- reply planning


@dataclass(frozen=True, slots=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Reply:
    """What the fake model says: plain ``content`` or ``tool_calls`` (never both)."""

    content: str = ""
    tool_calls: tuple[ToolCall, ...] = field(default_factory=tuple)

    @property
    def finish_reason(self) -> str:
        return "tool_calls" if self.tool_calls else "stop"


def _text(content: object) -> str:
    """OpenAI message content: a string or a list of ``{"type": "text", "text"}`` parts."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            str(part.get("text", ""))
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        )
    return ""


def _messages(body: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw = body.get("messages")
    if not isinstance(raw, list) or not raw:
        raise ValueError("messages must be a non-empty array")
    return [m for m in raw if isinstance(m, dict)]


def _last_user_index(messages: Sequence[Mapping[str, Any]]) -> int:
    return max((i for i, m in enumerate(messages) if m.get("role") == "user"), default=-1)


def user_query(messages: Sequence[Mapping[str, Any]]) -> str:
    """The user's question: the last user turn without WeKnora's context envelopes."""
    index = _last_user_index(messages)
    if index < 0:
        return ""
    text = _text(messages[index].get("content"))
    if match := _USER_QUESTION.search(text):
        return match.group(1).strip()
    return _ENVELOPE.sub("", text).strip()


def _tool_names(tools: object) -> set[str]:
    names: set[str] = set()
    for tool in tools if isinstance(tools, list) else []:
        function = tool.get("function") if isinstance(tool, dict) else None
        if isinstance(function, dict) and isinstance(function.get("name"), str):
            names.add(function["name"])
    return names


def retrieved_chunks(messages: Iterable[Mapping[str, Any]]) -> list[tuple[str, str]]:
    """``(handle, text)`` of every chunk inside a ``<retrieval>`` block, first seen first."""
    seen: dict[str, str] = {}
    for message in messages:
        for block in _RETRIEVAL.findall(_text(message.get("content"))):
            for handle, inner in _CHUNK.findall(block):
                content = _CONTENT.search(inner)
                seen.setdefault(handle.lower(), (content.group(1) if content else inner))
    return list(seen.items())


def _sentence(text: str, limit: int = 160) -> str:
    """First sentence of a chunk's text, unescaped and without markup, links or headings.

    Markdown links keep only their text: the documents link to each other relatively
    (``msa.md#s9``), and a real model would not repeat those as answer links either.
    Headings, admonition openers (``!!! info``) and list markers are dropped, and a colon
    does not end the sentence, so a definition list reads as its first definition.
    """
    plain = _MD_LINK.sub(r"\1", _TAG.sub(" ", text))
    plain = plain.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
    plain = plain.replace("&#39;", "'").replace("&amp;", "&")
    lines = [
        _LIST_MARKER.sub("", ln)
        for ln in plain.splitlines()
        if ln.strip() and not ln.lstrip().startswith(("#", "!!!", "???"))
    ]
    prose = re.sub(r"\{[#.:][^}]*\}|[*_`]+|[<>]", "", " ".join(" ".join(lines).split()))
    sentence = re.split(r"(?<=[.;])\s", prose, maxsplit=1)[0] if prose else ""
    if len(sentence) > limit:
        cut = sentence.rfind(" ", 0, limit)
        sentence = sentence[: cut if cut > 0 else limit].rstrip(",;: ") + "…"
    return sentence


def cited_answer(chunks: Sequence[tuple[str, str]]) -> str:
    """Answer citing the first two retrieved chunks with WeKnora's ``<ref id=…/>`` syntax."""
    if not chunks:
        return _NO_ANSWER
    lines = ["According to the retrieved documents:"]
    for handle, text in chunks[:2]:
        sentence = _sentence(text) or "This passage is relevant."
        lines.append(f'- {sentence} <ref id="{handle}"/>')
    return "\n".join(lines)


def _auxiliary(prompt: str, query: str) -> str | None:
    """Replies to WeKnora's non-chat prompt templates, recognised by their fixed wording."""
    lowered = prompt.lower()
    words = _WORD.findall(query)
    if '"rewrite_query"' in prompt:
        return json.dumps(
            {"rewrite_query": query, "intent": "kb_search", "image_description": ""},
            ensure_ascii=False,
        )
    if "rewriting" in lowered or "rewrite the user" in lowered:
        return query
    if "session title" in lowered:
        return " ".join(words[:5]) or "Legal question"
    if '"typical_question"' in prompt:
        gist = " ".join(words[:25])
        return json.dumps(
            {
                "summary": gist,
                "gist": gist,
                "topics": sorted({w.lower() for w in words if len(w) > 4})[:5],
                "doc_type": "contract",
                "typical_question": "What does this document provide?",
            },
            ensure_ascii=False,
        )
    if '"typical_questions"' in prompt:
        return json.dumps(
            {
                "gist": "Published legal documents.",
                "topics": ["contracts", "policies"],
                "typical_questions": ["What do the published documents provide?"],
            }
        )
    if "keyword" in lowered and "extract" in lowered:
        return ", ".join(dict.fromkeys(w.lower() for w in words if len(w) > 3)) or query
    if "question generation" in lowered or "generate {{question_count}}" in lowered:
        return "What does this passage provide?\nWhich conditions apply?"
    if "json array" in lowered:
        return "[]"
    return None


def plan_reply(body: Mapping[str, Any]) -> Reply:
    """Decide the fake model's reply for one chat-completions request body."""
    messages = _messages(body)
    query = user_query(messages)
    after_user = messages[_last_user_index(messages) + 1 :]
    if SEARCH_TOOL in _tool_names(body.get("tools")) and not any(m.get("role") == "tool" for m in after_user):
        return Reply(tool_calls=(ToolCall(SEARCH_TOOL, {"query": query or "documents"}),))
    # Evidence from this turn's tool results wins over retrieval blocks earlier in history.
    chunks = retrieved_chunks(after_user) or retrieved_chunks(messages)
    if body.get("tools") or chunks:
        return Reply(content=cited_answer(chunks))
    prompt = "\n".join(_text(m.get("content")) for m in messages)
    if (aux := _auxiliary(prompt, query)) is not None:
        return Reply(content=aux)
    response_format = body.get("response_format")
    if isinstance(response_format, dict) and response_format.get("type") == "json_object":
        return Reply(content="{}")
    return Reply(content="OK")


# --------------------------------------------------------------------------- OpenAI wire


def _completion_id(body: Mapping[str, Any]) -> str:
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False, default=str).encode()
    return "chatcmpl-" + hashlib.sha256(raw).hexdigest()[:24]


def _usage(body: Mapping[str, Any], reply: Reply) -> dict[str, int]:
    prompt = sum(len(_text(m.get("content"))) for m in _messages(body)) // 4 + 1
    completion = len(reply.content) // 4 + 1
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": prompt + completion,
    }


def _wire_tool_calls(reply: Reply, completion_id: str) -> list[dict[str, Any]]:
    return [
        {
            "id": f"call_{completion_id[-12:]}_{index}",
            "type": "function",
            "function": {
                "name": call.name,
                "arguments": json.dumps(call.arguments, ensure_ascii=False),
            },
        }
        for index, call in enumerate(reply.tool_calls)
    ]


def completion(body: Mapping[str, Any], model: str, reply: Reply | None = None) -> dict[str, Any]:
    """Non-streaming ``chat.completion`` object."""
    reply = reply or plan_reply(body)
    completion_id = _completion_id(body)
    message: dict[str, Any] = {"role": "assistant", "content": reply.content or None}
    if reply.tool_calls:
        message["tool_calls"] = _wire_tool_calls(reply, completion_id)
    return {
        "id": completion_id,
        "object": "chat.completion",
        "created": _CREATED,
        "model": model,
        "choices": [{"index": 0, "message": message, "finish_reason": reply.finish_reason}],
        "usage": _usage(body, reply),
    }


def completion_chunks(
    body: Mapping[str, Any], model: str, reply: Reply | None = None
) -> list[dict[str, Any]]:
    """``chat.completion.chunk`` objects for a streamed reply (role, deltas, finish, usage)."""
    reply = reply or plan_reply(body)
    completion_id = _completion_id(body)

    def chunk(delta: dict[str, Any], finish: str | None = None) -> dict[str, Any]:
        return {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": _CREATED,
            "model": model,
            "choices": [{"index": 0, "delta": delta, "finish_reason": finish}],
        }

    chunks = [chunk({"role": "assistant", "content": ""})]
    for index, call in enumerate(_wire_tool_calls(reply, completion_id)):
        arguments = call["function"]["arguments"]
        head = {**call, "function": {"name": call["function"]["name"], "arguments": ""}}
        chunks.append(chunk({"tool_calls": [{"index": index, **head}]}))
        for start in range(0, len(arguments), _DELTA_SIZE):
            piece = arguments[start : start + _DELTA_SIZE]
            chunks.append(chunk({"tool_calls": [{"index": index, "function": {"arguments": piece}}]}))
    for start in range(0, len(reply.content), _DELTA_SIZE):
        chunks.append(chunk({"content": reply.content[start : start + _DELTA_SIZE]}))
    chunks.append(chunk({}, reply.finish_reason))
    options = body.get("stream_options")
    if isinstance(options, dict) and options.get("include_usage"):
        chunks.append({**chunk({}), "choices": [], "usage": _usage(body, reply)})
    return chunks


# --------------------------------------------------------------------------- app


class _BadRequest(ValueError):
    """A request the OpenAI-compatible API answers with 400."""


def _error(status: int, message: str, kind: str = "invalid_request_error") -> JSONResponse:
    return JSONResponse({"error": {"message": message, "type": kind, "code": None}}, status_code=status)


async def _read_json(request: Request) -> dict[str, Any]:
    raw = await request.body()
    if len(raw) > _MAX_BODY_BYTES:
        raise _BadRequest("request body too large")
    body = json.loads(raw or b"null")
    if not isinstance(body, dict):
        raise _BadRequest("request body must be a JSON object")
    return body


def _dimension(body: Mapping[str, Any], default: int) -> int:
    requested = body.get("dimensions")
    if requested is None:
        return default
    if not isinstance(requested, int) or not 1 <= requested <= _MAX_DIM:
        raise _BadRequest(f"dimensions must be an integer between 1 and {_MAX_DIM}")
    return requested


def _inputs(body: Mapping[str, Any]) -> list[str]:
    raw = body.get("input")
    items = [raw] if isinstance(raw, str) else raw
    if not isinstance(items, list) or not items or not all(isinstance(i, str) for i in items):
        raise _BadRequest("input must be a string or a non-empty array of strings")
    return items


def _documents(body: Mapping[str, Any]) -> list[str]:
    """Cohere/Jina ``documents``: strings, or objects carrying a ``text`` string."""
    raw = body.get("documents")
    if not isinstance(raw, list):
        raise _BadRequest("documents must be an array")
    texts = [d.get("text") if isinstance(d, dict) else d for d in raw]
    if not all(isinstance(t, str) for t in texts):
        raise _BadRequest("documents must be strings or objects with a text string")
    return [t for t in texts if isinstance(t, str)]


def _top_n(body: Mapping[str, Any]) -> int | None:
    top_n = body.get("top_n")
    if top_n is None:
        return None
    if not isinstance(top_n, int) or isinstance(top_n, bool) or top_n < 1:
        raise _BadRequest("top_n must be a positive integer")
    return top_n


def create_app(
    *,
    model: str = DEFAULT_MODEL,
    embed_model: str = DEFAULT_EMBED_MODEL,
    rerank_model: str = DEFAULT_RERANK_MODEL,
    dim: int = DEFAULT_DIM,
    api_key: str | None = None,
) -> FastAPI:
    """Build the fake. ``api_key`` (if set) is required as a Bearer token on ``/v1/*``."""
    if not 1 <= dim <= _MAX_DIM:
        raise ValueError(f"dim must be between 1 and {_MAX_DIM}")
    app = FastAPI(title="fake LLM", docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def _auth(request: Request, call_next: Any) -> Any:
        supplied = request.headers.get("authorization", "").encode()
        if (
            api_key
            and request.url.path.startswith("/v1/")
            and not hmac.compare_digest(supplied, f"Bearer {api_key}".encode())
        ):
            return _error(401, "invalid api key", "authentication_error")
        return await call_next(request)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/v1/models")
    async def models() -> dict[str, Any]:
        rows = [
            {"id": m, "object": "model", "created": _CREATED, "owned_by": "legalbot-fake"}
            for m in (model, embed_model, rerank_model)
        ]
        return {"object": "list", "data": rows}

    @app.post("/v1/embeddings")
    async def embeddings(request: Request) -> JSONResponse:
        try:
            body = await _read_json(request)
            size, texts = _dimension(body, dim), _inputs(body)
        except ValueError as exc:  # json.JSONDecodeError is a ValueError
            return _error(400, str(exc))
        encoding = "base64" if body.get("encoding_format") == "base64" else "float"
        data = [
            {
                "object": "embedding",
                "index": i,
                "embedding": _encode_vector(embed(t, size), encoding),
            }
            for i, t in enumerate(texts)
        ]
        tokens = sum(len(_WORD.findall(t)) for t in texts)
        return JSONResponse(
            {
                "object": "list",
                "data": data,
                "model": body.get("model") or embed_model,
                "usage": {"prompt_tokens": tokens, "total_tokens": tokens},
            }
        )

    @app.post("/v1/rerank")
    async def rerank_endpoint(request: Request) -> JSONResponse:
        try:
            body = await _read_json(request)
            query = body.get("query")
            if not isinstance(query, str):
                raise _BadRequest("query must be a string")
            documents, top_n = _documents(body), _top_n(body)
        except ValueError as exc:
            return _error(400, str(exc))
        results: list[dict[str, Any]] = []
        for index, score in rerank(query, documents, top_n):
            row: dict[str, Any] = {"index": index, "relevance_score": score}
            if body.get("return_documents") is True:
                row["document"] = {"text": documents[index]}
            results.append(row)
        tokens = len(_WORD.findall(query)) + sum(len(_WORD.findall(d)) for d in documents)
        return JSONResponse(
            {
                "model": body.get("model") or rerank_model,
                "results": results,
                "usage": {"total_tokens": tokens},
            }
        )

    @app.post("/v1/chat/completions", response_model=None)
    async def chat(request: Request) -> JSONResponse | StreamingResponse:
        try:
            body = await _read_json(request)
            requested = body.get("model")
            name = requested if isinstance(requested, str) and requested else model
            if not body.get("stream"):
                return JSONResponse(completion(body, name))
            chunks = completion_chunks(body, name)
        except ValueError as exc:
            return _error(400, str(exc))

        async def stream() -> AsyncIterator[bytes]:
            for item in chunks:
                yield f"data: {json.dumps(item, ensure_ascii=False)}\n\n".encode()
            yield b"data: [DONE]\n\n"

        return StreamingResponse(
            stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"}
        )

    return app


#: Module-level app for ``uvicorn legalbot.mock.fake_llm:app`` (CONTRACT §7); env-configured.
app = create_app(
    model=os.environ.get("FAKE_LLM_MODEL", DEFAULT_MODEL),
    embed_model=os.environ.get("FAKE_LLM_EMBED_MODEL", DEFAULT_EMBED_MODEL),
    rerank_model=os.environ.get("FAKE_LLM_RERANK_MODEL", DEFAULT_RERANK_MODEL),
    dim=int(os.environ.get("FAKE_LLM_DIM", str(DEFAULT_DIM))),
    api_key=os.environ.get("FAKE_LLM_API_KEY") or None,
)


def main(argv: list[str] | None = None) -> None:
    import uvicorn

    parser = argparse.ArgumentParser(prog="python -m legalbot.mock.fake_llm")
    parser.add_argument("--host", default=os.environ.get("FAKE_LLM_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("FAKE_LLM_PORT", "8090")))
    parser.add_argument("--dim", type=int, default=int(os.environ.get("FAKE_LLM_DIM", str(DEFAULT_DIM))))
    parser.add_argument("--model", default=os.environ.get("FAKE_LLM_MODEL", DEFAULT_MODEL))
    parser.add_argument("--embed-model", default=os.environ.get("FAKE_LLM_EMBED_MODEL", DEFAULT_EMBED_MODEL))
    parser.add_argument(
        "--rerank-model", default=os.environ.get("FAKE_LLM_RERANK_MODEL", DEFAULT_RERANK_MODEL)
    )
    args = parser.parse_args(argv)
    served = create_app(
        model=args.model,
        embed_model=args.embed_model,
        rerank_model=args.rerank_model,
        dim=args.dim,
        api_key=os.environ.get("FAKE_LLM_API_KEY") or None,
    )
    uvicorn.run(served, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
