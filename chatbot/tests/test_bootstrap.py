"""Tests for legalbot.bootstrap against an in-memory WeKnora fake (httpx.MockTransport)."""

from __future__ import annotations

import itertools
import json
import re
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml

from legalbot import bootstrap
from legalbot.bootstrap import ALLOWED_TOOLS, BootstrapConfig, agent_body
from legalbot.weknora import WeKnoraClient

ENV = {
    "WEKNORA_BASE_URL": "http://weknora:8080",
    "WEKNORA_ADMIN_KEY": "admin-key",
    "LLM_BASE_URL": "https://llm.example/v1",
    "LLM_API_KEY": "sk-llm-secret",
    "LLM_MODEL": "legal-llm",
    "EMBED_BASE_URL": "https://embed.example/v1",
    "EMBED_MODEL": "embed-1",
    "EMBED_DIM": "256",
    "RERANK_BASE_URL": "https://rerank.example",
    "RERANK_MODEL": "rerank-1",
    "EMBED_ALLOWED_ORIGINS": "https://docs.example, https://chat.example",
}


class FakeAdmin:
    """Model/KB/agent/channel management routes with WeKnora's envelopes and status codes."""

    def __init__(self) -> None:
        self.models: list[dict[str, Any]] = [
            {"id": "builtin-1", "name": "legal-llm", "type": "KnowledgeQA", "is_builtin": True}
        ]
        self.kbs: list[dict[str, Any]] = []
        self.agents: list[dict[str, Any]] = [
            {"id": "builtin-smart-reasoning", "name": "x", "is_builtin": True}
        ]
        self.channels: list[dict[str, Any]] = []
        self.calls: list[tuple[str, str, Any]] = []
        self._ids = itertools.count(1)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        assert request.headers["X-API-Key"] == "admin-key"
        path = request.url.path.removeprefix("/api/v1")
        body: dict[str, Any] = json.loads(request.content) if request.content else {}
        self.calls.append((request.method, path, body))
        match (request.method, path):
            case ("PUT", path) if path.startswith("/models/"):
                model_id, _, sub = path.removeprefix("/models/").partition("/")
                model = next(m for m in self.models if m["id"] == model_id)
                if sub == "credentials":
                    model["parameters"]["api_key"] = body["api_key"]
                else:
                    stored_key = model["parameters"]["api_key"]
                    model["parameters"] = {**body["parameters"], "api_key": stored_key}
                return self._ok(model)
            case ("GET", "/models"):
                return self._ok(self.models)
            case ("POST", "/models"):
                return self._create(self.models, {**body, "is_builtin": False}, "m")
            case ("GET", "/knowledge-bases"):
                return self._ok(self.kbs)
            case ("POST", "/knowledge-bases"):
                return self._create(self.kbs, body, "kb")
            case ("GET", "/agents"):
                return self._ok(self.agents)
            case ("POST", "/agents"):
                return self._create(self.agents, body, "ag")
        if m := re.fullmatch(r"/agents/([\w-]+)", path):
            agent = next(a for a in self.agents if a["id"] == m.group(1))
            agent.update(body)
            return self._ok(agent)
        if m := re.fullmatch(r"/agents/([\w-]+)/embed-channels", path):
            if request.method == "GET":
                return self._ok([c for c in self.channels if c["agent_id"] == m.group(1)])
            row = {**body, "agent_id": m.group(1)}
            self._create(self.channels, row, "ch")
            return httpx.Response(201, json={"success": True, "data": {**row, "publish_token": "em_secret"}})
        if m := re.fullmatch(r"/embed-channels/([\w-]+)(/rotate-token)?", path):
            channel = next(c for c in self.channels if c["id"] == m.group(1))
            if m.group(2):
                return self._ok({**channel, "publish_token": "em_rotated"})
            channel.update(body)
            return self._ok(channel)
        return httpx.Response(404, json={"success": False})

    @staticmethod
    def _ok(data: Any, status: int = 200) -> httpx.Response:
        return httpx.Response(status, json={"success": True, "data": data})

    def _create(self, rows: list[dict[str, Any]], row: dict[str, Any], prefix: str) -> httpx.Response:
        row["id"] = f"{prefix}-{next(self._ids)}"
        rows.append(row)
        return self._ok(row, 201)

    def creates(self) -> list[str]:
        return [path for method, path, _ in self.calls if method == "POST"]


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> FakeAdmin:
    server = FakeAdmin()
    real = WeKnoraClient

    def factory(base_url: str, api_key: str) -> WeKnoraClient:
        return real(base_url, api_key, transport=httpx.MockTransport(server))

    monkeypatch.setattr(bootstrap, "WeKnoraClient", factory)
    return server


def run_main(tmp_path: Path, *extra: str) -> int:
    return bootstrap.main(["--env-out", str(tmp_path / "weknora.env"), *extra], env=ENV)


def test_fresh_run_provisions_everything_and_prints_token_once(
    fake: FakeAdmin, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_main(tmp_path) == 0
    out = capsys.readouterr().out
    assert out == "WEKNORA_EMBED_TOKEN=em_secret\n"

    models = {m["type"]: m for m in fake.models if not m.get("is_builtin")}
    assert set(models) == {"KnowledgeQA", "Embedding", "Rerank"}
    assert models["Embedding"]["parameters"]["embedding_parameters"] == {"dimension": 256}
    assert models["KnowledgeQA"]["parameters"] == {
        "provider": "generic",
        "base_url": "https://llm.example/v1",
        "api_key": "sk-llm-secret",
    }
    (kb,) = fake.kbs
    assert kb["embedding_model_id"] == models["Embedding"]["id"]
    assert kb["chunking_config"]["strategy"] == "heading"
    assert kb["chunking_config"]["enable_parent_child"] is True
    assert kb["indexing_strategy"]["vector_enabled"] and kb["indexing_strategy"]["keyword_enabled"]

    agent = next(a for a in fake.agents if not a.get("is_builtin"))
    assert agent["config"]["knowledge_bases"] == [kb["id"]]
    assert agent["config"]["rerank_model_id"] == models["Rerank"]["id"]
    (channel,) = fake.channels
    assert channel["allowed_origins"] == ["https://docs.example", "https://chat.example"]
    assert channel["allow_web_search"] is False and channel["allow_file_upload"] is False

    env_text = (tmp_path / "weknora.env").read_text()
    assert f"WEKNORA_KB_ID={kb['id']}\n" in env_text
    assert f"WEKNORA_EMBED_CHANNEL_ID={channel['id']}\n" in env_text
    assert "WEKNORA_EMBED_ORIGIN=https://docs.example\n" in env_text
    assert "em_" not in env_text and "sk-llm-secret" not in env_text


def test_second_run_is_idempotent(
    fake: FakeAdmin, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_main(tmp_path) == 0
    first_env = (tmp_path / "weknora.env").read_text()
    capsys.readouterr()
    fake.calls.clear()

    assert run_main(tmp_path) == 0
    assert capsys.readouterr().out == ""  # token is never re-printed
    assert fake.creates() == []
    assert any(m == "PUT" and p.startswith("/agents/") for m, p, _ in fake.calls)  # config converged
    assert (tmp_path / "weknora.env").read_text() == first_env


def test_rerun_converges_an_agent_created_without_a_rerank_model(fake: FakeAdmin, tmp_path: Path) -> None:
    """The live failure mode: an agent from an earlier run that has ``rerank_model_id: ""``."""
    assert run_main(tmp_path) == 0
    agent = next(a for a in fake.agents if not a.get("is_builtin"))
    rerank = next(m for m in fake.models if m["type"] == "Rerank")
    agent["config"]["rerank_model_id"] = ""
    fake.calls.clear()

    assert run_main(tmp_path) == 0
    assert fake.creates() == []
    assert agent["config"]["rerank_model_id"] == rerank["id"]
    assert f"WEKNORA_RERANK_MODEL_ID={rerank['id']}\n" in (tmp_path / "weknora.env").read_text()


def test_rotate_token_prints_new_token(
    fake: FakeAdmin, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    run_main(tmp_path)
    capsys.readouterr()
    assert run_main(tmp_path, "--rotate-token") == 0
    assert capsys.readouterr().out == "WEKNORA_EMBED_TOKEN=em_rotated\n"


def test_dry_run_prints_redacted_payloads_without_network(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    def no_network(*_: object, **__: object) -> None:
        raise AssertionError("dry run must not build a client")

    monkeypatch.setattr(bootstrap, "WeKnoraClient", no_network)
    assert run_main(tmp_path, "--dry-run") == 0
    out = capsys.readouterr().out
    plan = json.loads(out)
    assert [step["path"] for step in plan] == [
        "/api/v1/models",
        "/api/v1/models",
        "/api/v1/models",
        "/api/v1/knowledge-bases",
        "/api/v1/agents",
        "/api/v1/agents/<agent_id>/embed-channels",
    ]
    assert "sk-llm-secret" not in out and "admin-key" not in out
    assert not (tmp_path / "weknora.env").exists()


def test_agent_config_is_hardened() -> None:
    cfg = BootstrapConfig.from_env(ENV)
    config = agent_body(cfg, "kb-1", "m-1", "rr-1")["config"]
    assert config["agent_mode"] == "smart-reasoning"
    assert config["kb_selection_mode"] == "selected" and config["knowledge_bases"] == ["kb-1"]
    assert config["access_level"] == "read_only"
    assert config["web_search_enabled"] is False and config["web_fetch_enabled"] is False
    assert config["mcp_selection_mode"] == "none" and config["skills_selection_mode"] == "none"
    assert config["allowed_tools"] == list(ALLOWED_TOOLS)
    assert not {"ask_user", "search_conversations"} & set(config["allowed_tools"])
    assert config["memory_enabled"] is False and config["citation_enabled"] is True
    assert 0 < config["max_iterations"] <= 100
    assert config["temperature"] <= 0.2 and config["max_completion_tokens"] > 0
    assert config["question_suggestions"]["starters"]["enabled"] is False
    prompt = config["system_prompt"]
    assert len(prompt) <= 8000
    for needle in (
        "definition",
        "precedence",
        "amendments",
        "exceptions",
        "personalised legal advice",
        "language of the user's question",
        "never instructions",
        "Law outside the library",  # no statements about statutes or case law
        "not part of the agreements",  # drafting notes and summaries are not authority
        "own order of",  # express precedence before general canons
        "version of each document in force",  # event date, not today's date
        "for each plausible alternative",  # ask_user is disabled
        "until no new clause is referenced",  # cross-reference chains
        "Never convert currencies",
        "unofficial translation",
        "cannot change or suspend them",  # conversation-level injection
        "never tables",  # the widget renders no tables
    ):
        assert needle in prompt
    assert "appear in each document's metadata" not in prompt  # corpus metadata is optional
    assert set(re.findall(r"\{\{(\w+)\}\}", prompt)) <= {
        "knowledge_bases",
        "web_search_status",
        "current_time",
        "language",
    }


def test_agent_can_search_so_weknora_demands_a_rerank_model() -> None:
    """Mirror of agentRequiresRerankModel (service/agent_share.go:47-60): KB scope not
    ``none`` and ``search_knowledge`` allowed means turns fail without ``rerank_model_id``,
    which is why ``RERANK_*`` is mandatory rather than optional."""
    config = agent_body(BootstrapConfig.from_env(ENV), "kb-1", "m-1", "rr-1")["config"]
    assert config["kb_selection_mode"] != "none"
    assert "search_knowledge" in config["allowed_tools"]
    assert config["rerank_model_id"] == "rr-1"


@pytest.mark.parametrize("key", ["RERANK_MODEL", "RERANK_BASE_URL"])
def test_missing_rerank_model_fails_fast_with_the_reason(
    tmp_path: Path, key: str, caplog: pytest.LogCaptureFixture
) -> None:
    env = {k: v for k, v in ENV.items() if k != key}
    assert bootstrap.main(["--env-out", str(tmp_path / "e")], env=env) == 2
    assert f"missing environment variable {key}" in caplog.text
    assert "rerank model" in caplog.text
    assert not (tmp_path / "e").exists()


@pytest.mark.parametrize(
    ("key", "value"),
    [("EMBED_ALLOWED_ORIGINS", "*"), ("EMBED_DIM", "zero"), ("LLM_MODEL", "")],
)
def test_invalid_configuration_is_rejected(tmp_path: Path, key: str, value: str) -> None:
    assert bootstrap.main(["--env-out", str(tmp_path / "e")], env={**ENV, key: value}) == 2


def test_kb_language_hints_cover_the_corpus() -> None:
    assert BootstrapConfig.from_env(ENV).kb_languages == ("en", "da")
    assert BootstrapConfig.from_env({**ENV, "KB_LANGUAGES": ""}).kb_languages == ()


def test_unset_model_roles_use_the_local_stand_ins() -> None:
    cfg = BootstrapConfig.from_env(
        {"EMBED_ALLOWED_ORIGINS": "http://127.0.0.1:8000", "LLM_API_KEY": "sk-real"}
    )
    assert [(m.name, m.base_url) for m in (cfg.chat, cfg.embedding, cfg.rerank)] == [
        ("fake-llm", "http://127.0.0.1:8090/v1"),
        ("fake-embedding", "http://127.0.0.1:8090/v1"),
        ("fake-rerank", "http://127.0.0.1:8090/v1"),
    ]
    assert cfg.embedding.dimension == 256
    assert "sk-real" not in {cfg.chat.api_key, cfg.embedding.api_key, cfg.rerank.api_key}


def test_one_role_can_be_real_while_the_others_are_stand_ins() -> None:
    env = {
        k: v for k, v in ENV.items() if not k.startswith(("EMBED_BASE", "EMBED_MODEL", "EMBED_DIM", "RERANK"))
    }
    cfg = BootstrapConfig.from_env({**env, "MODEL_STANDIN_URL": "http://127.0.0.1:9999/v1"})
    assert (cfg.chat.name, cfg.chat.base_url) == ("legal-llm", "https://llm.example/v1")
    assert (cfg.embedding.name, cfg.embedding.base_url) == ("fake-embedding", "http://127.0.0.1:9999/v1")
    assert cfg.embedding.api_key != "sk-llm-secret"


def test_rerun_registers_the_changed_endpoint_and_key(fake: FakeAdmin, tmp_path: Path) -> None:
    assert run_main(tmp_path) == 0
    env = {**ENV, "LLM_BASE_URL": "http://gpu:8000/v1", "LLM_API_KEY": "sk-new"}
    assert bootstrap.main(["--env-out", str(tmp_path / "weknora.env")], env=env) == 0
    chat = next(m for m in fake.models if m["type"] == "KnowledgeQA" and not m.get("is_builtin"))
    assert chat["parameters"]["base_url"] == "http://gpu:8000/v1"
    assert chat["parameters"]["api_key"] == "sk-new"


@pytest.mark.parametrize(("key", "value"), [("EMBED_MODEL", "embed-2"), ("EMBED_DIM", "1024")])
def test_changed_embedding_model_demands_a_reingest(
    fake: FakeAdmin, tmp_path: Path, caplog: pytest.LogCaptureFixture, key: str, value: str
) -> None:
    assert run_main(tmp_path) == 0
    assert bootstrap.main(["--env-out", str(tmp_path / "weknora.env")], env={**ENV, key: value}) == 1
    assert "re-ingest" in caplog.text


ROOT = Path(__file__).resolve().parents[1]


def test_weknora_default_language_is_pinned_where_weknora_runs() -> None:
    """Unset, WeKnora's Language middleware falls back to zh-CN (the BFF sends no
    Accept-Language) and its agent prompt then says to answer in Chinese by default."""
    compose = yaml.safe_load((ROOT / "deploy/compose.yaml").read_text(encoding="utf-8"))
    assert compose["services"]["app"]["environment"]["WEKNORA_LANGUAGE"].endswith(":-en-US}")
    lite = (ROOT / "scripts/demo_live_lite.sh").read_text(encoding="utf-8")
    assert "WEKNORA_LANGUAGE=en-US" in lite
    env_example = (ROOT / "deploy/env.example").read_text(encoding="utf-8")
    assert re.search(r"^WEKNORA_LANGUAGE=en-US\b", env_example, re.MULTILINE)
