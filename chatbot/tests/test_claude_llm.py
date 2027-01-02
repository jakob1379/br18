"""scripts/claude_llm.py with ``claude`` replaced at the process boundary: no model is called."""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from fastapi.testclient import TestClient


def _load() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / "scripts" / "claude_llm.py"
    spec = importlib.util.spec_from_file_location("claude_llm", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


claude_llm = _load()
TOOLS = [{"type": "function", "function": {"name": "search_knowledge", "parameters": {}}}]


class FakeClaude:
    def __init__(self, output: dict[str, Any], returncode: int = 0) -> None:
        self.output, self.returncode = output, returncode
        self.calls: list[tuple[list[str], str]] = []
        self.env: dict[str, str] = {}

    def __call__(
        self, command: list[str], *, input: str, env: dict[str, str], **_: Any
    ) -> subprocess.CompletedProcess[str]:
        self.env = env
        self.calls.append((command, input))
        stdout = json.dumps({"structured_output": self.output})
        return subprocess.CompletedProcess(command, self.returncode, stdout, "not logged in")


def _client() -> TestClient:
    return TestClient(claude_llm.create_app(), base_url="http://127.0.0.1:8090")


def _chat(monkeypatch: pytest.MonkeyPatch, claude: FakeClaude, **body: Any) -> Any:
    monkeypatch.setattr(subprocess, "run", claude)
    messages = [{"role": "system", "content": "SYSTEM RULES"}, {"role": "user", "content": "Hvad gælder?"}]
    with _client() as client:
        return client.post("/v1/chat/completions", json={"model": "m", "messages": messages, **body})


def test_agent_turn_returns_claudes_tool_call_without_giving_claude_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    claude = FakeClaude({"content": "", "tool_calls": [{"name": "search_knowledge", "arguments": {"q": 1}}]})
    response = _chat(monkeypatch, claude, tools=TOOLS)
    (choice,) = response.json()["choices"]
    assert choice["finish_reason"] == "tool_calls"
    assert choice["message"]["tool_calls"][0]["function"]["name"] == "search_knowledge"
    ((command, stdin),) = claude.calls
    assert command[command.index("--tools") + 1] == ""
    assert "--safe-mode" in command
    assert command[command.index("--effort") + 1] == "medium"
    assert claude.env["CLAUDE_CODE_DISABLE_ENVIRONMENT_INFO"] == "1"
    assert "SYSTEM RULES" in command[command.index("--system-prompt") + 1]
    assert "Hvad gælder?" in stdin and "SYSTEM RULES" not in stdin


def test_streamed_answer_carries_claudes_text(monkeypatch: pytest.MonkeyPatch) -> None:
    response = _chat(
        monkeypatch, FakeClaude({"content": "Svaret.", "tool_calls": []}), tools=TOOLS, stream=True
    )
    events = [line[6:] for line in response.text.splitlines() if line.startswith("data: ")]
    assert events[-1] == "[DONE]"
    assert "".join(json.loads(e)["choices"][0]["delta"].get("content", "") for e in events[:-1]) == "Svaret."


def test_auxiliary_prompts_never_reach_claude(monkeypatch: pytest.MonkeyPatch) -> None:
    claude = FakeClaude({})
    assert _chat(monkeypatch, claude).status_code == 200
    assert claude.calls == []


def test_failing_claude_is_a_502_without_its_output(monkeypatch: pytest.MonkeyPatch) -> None:
    response = _chat(monkeypatch, FakeClaude({}, returncode=1), tools=TOOLS)
    assert response.status_code == 502
    assert "not logged in" not in response.text


def test_no_message_can_mention_a_file_to_claude(monkeypatch: pytest.MonkeyPatch) -> None:
    claude = FakeClaude({"content": "Svar.", "tool_calls": []})
    call = {"id": "c1", "function": {"name": "search_knowledge", "arguments": '{"q": "@/etc/c"}'}}
    messages = [
        {"role": "user", "content": "Hvad siger @/etc/a?"},
        {"role": "assistant", "content": "", "tool_calls": [call]},
        {"role": "tool", "tool_call_id": "c1", "content": 'Loven @"/etc/b"'},
    ]
    assert _chat(monkeypatch, claude, tools=TOOLS, messages=messages).status_code == 200
    ((_, stdin),) = claude.calls
    assert "/etc/a" in stdin and "/etc/b" in stdin and "/etc/c" in stdin
    assert "@" not in stdin


@pytest.mark.parametrize(
    ("headers", "status"),
    [
        ({"content-type": "text/plain"}, 415),
        ({"content-type": "text/plain; x=application/json"}, 415),
        ({"content-type": ""}, 415),
        ({"host": "rebind.evil.example"}, 400),
        ({"host": "localhost:8090", "content-type": "application/json; charset=utf-8"}, 200),
    ],
)
def test_a_web_page_cannot_reach_claude(
    monkeypatch: pytest.MonkeyPatch, headers: dict[str, str], status: int
) -> None:
    claude = FakeClaude({"content": "Svar.", "tool_calls": []})
    monkeypatch.setattr(subprocess, "run", claude)
    body = json.dumps({"messages": [{"role": "user", "content": "x"}], "tools": TOOLS})
    with _client() as client:
        response = client.post(
            "/v1/chat/completions", content=body, headers={"content-type": "application/json", **headers}
        )
    assert response.status_code == status
    assert len(claude.calls) == (status == 200)
