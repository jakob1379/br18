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

    def __call__(self, command: list[str], *, input: str, **_: Any) -> subprocess.CompletedProcess[str]:
        self.calls.append((command, input))
        stdout = json.dumps({"structured_output": self.output})
        return subprocess.CompletedProcess(command, self.returncode, stdout, "not logged in")


def _chat(monkeypatch: pytest.MonkeyPatch, claude: FakeClaude, **body: Any) -> Any:
    monkeypatch.setattr(subprocess, "run", claude)
    messages = [{"role": "system", "content": "SYSTEM RULES"}, {"role": "user", "content": "Hvad gælder?"}]
    with TestClient(claude_llm.create_app()) as client:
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
