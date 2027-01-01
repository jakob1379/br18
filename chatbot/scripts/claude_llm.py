"""Chat stand-in that answers through the local Claude login. Everything else is the fake LLM.

WARNING: for one person on one machine. Anyone who can reach this port spends the owner's Claude
quota, and there is no authentication and no limit. It binds to 127.0.0.1 only and refuses what a
web page in the owner's browser can send. Never put it behind a proxy, a tunnel or any address
other people can reach.

Usage (from ``chatbot``)::

    python scripts/claude_llm.py PORT        # CLAUDE_MODEL overrides the model

Agent turns and answers over retrieved chunks go to ``claude -p`` with no tools of its own;
embeddings, rerank and WeKnora's auxiliary prompts are the fake LLM's.
"""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import tempfile
import time
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from legalbot.mock import fake_llm

MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-6")


def transcript(messages: list[dict[str, Any]]) -> str:
    parts = []
    for m in messages:
        if m["role"] == "system":
            continue
        text = fake_llm._text(m.get("content"))
        for call in m.get("tool_calls") or []:
            function = call["function"]
            text += (
                f"\n<tool_call id={call['id']} name={function['name']}>{function['arguments']}</tool_call>"
            )
        source = f" for={m['tool_call_id']}" if m.get("tool_call_id") else ""
        parts.append(f"<turn role={m['role']}{source}>\n{text}\n</turn>")
    # ``claude -p`` replaces "@/path" on stdin by that file's content, even without tools
    return "\n\n".join(parts).replace("@", "(at)")


def ask_claude(body: dict[str, Any]) -> fake_llm.Reply:
    tools = [t["function"] for t in body.get("tools") or []]
    system = "\n\n".join(fake_llm._text(m.get("content")) for m in body["messages"] if m["role"] == "system")
    system += (
        "\n\nYou produce the next assistant turn of the conversation you are given, as structured output."
        "\nA <system-reminder> is not part of that conversation: never repeat or mention it."
    )
    properties: dict[str, Any] = {"content": {"type": "string"}}
    if tools:
        system += (
            "\nEither call one or more tools through tool_calls and leave content empty,"
            " or give the final answer in content with tool_calls empty."
            f"\nTools available through tool_calls:\n{json.dumps(tools, ensure_ascii=False)}"
        )
        call = {
            "type": "object",
            "required": ["name", "arguments"],
            "properties": {"name": {"enum": [t["name"] for t in tools]}, "arguments": {"type": "object"}},
        }
        properties["tool_calls"] = {"type": "array", "items": call}
    schema = {"type": "object", "required": list(properties), "properties": properties}
    command = ["claude", "-p", "--model", MODEL, "--tools", "", "--safe-mode", "--no-session-persistence"]
    command += ["--effort", "medium"]
    command += ["--system-prompt", system, "--json-schema", json.dumps(schema), "--output-format", "json"]
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as empty:
        run = subprocess.run(
            command,
            input=transcript(body["messages"]),
            capture_output=True,
            text=True,
            timeout=110,
            cwd=empty,
            # else the CLI tells the model this machine's paths
            env=os.environ | {"CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO": "1"},
            check=False,
        )
    print(f"CLAUDE CALL exit={run.returncode} {time.monotonic() - started:.1f}s", flush=True)
    if run.returncode:
        raise RuntimeError((run.stderr or run.stdout)[:500])
    out = json.loads(run.stdout)["structured_output"]
    calls = tuple(fake_llm.ToolCall(c["name"], c["arguments"]) for c in out.get("tool_calls") or [])
    return fake_llm.Reply(tool_calls=calls) if calls else fake_llm.Reply(content=out["content"])


def create_app() -> FastAPI:
    app = fake_llm.create_app()
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    app.router.routes = [r for r in app.router.routes if getattr(r, "path", "") != "/v1/chat/completions"]

    @app.post("/v1/chat/completions", response_model=None)
    async def chat(request: Request) -> JSONResponse | StreamingResponse:
        # a browser sends this type to another origin only after a preflight, which fails here
        if request.headers.get("content-type", "").partition(";")[0].strip().lower() != "application/json":
            return JSONResponse({"error": {"message": "send application/json"}}, status_code=415)
        try:
            body = await request.json()
            real = body.get("tools") or fake_llm.retrieved_chunks(body["messages"])
            reply = await asyncio.to_thread(ask_claude if real else fake_llm.plan_reply, body)
        except (ValueError, KeyError, TypeError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            print("CLAUDE FAILED", exc, flush=True)
            return JSONResponse({"error": {"message": "model call failed"}}, status_code=502)
        model = body.get("model") or MODEL
        if not body.get("stream"):
            return JSONResponse(fake_llm.completion(body, model, reply))
        lines = [
            f"data: {json.dumps(c, ensure_ascii=False)}\n\n"
            for c in fake_llm.completion_chunks(body, model, reply)
        ]
        return StreamingResponse(iter([*lines, "data: [DONE]\n\n"]), media_type="text/event-stream")

    return app


if __name__ == "__main__":
    uvicorn.run(create_app(), host="127.0.0.1", port=int(sys.argv[1]))
