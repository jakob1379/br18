"""Consistency of the deployment files: deploy/env.example, deploy/compose.yaml and the
variables legalbot.settings actually reads."""

from __future__ import annotations

import re
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any

import yaml

from legalbot.settings import Settings

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"
#: ``${VAR}``, ``${VAR:-default}``, ``${VAR:?message}``; ``$${VAR}`` is a literal for the container shell.
_INTERPOLATION = re.compile(r"(?<!\$)\$\{([A-Z][A-Z0-9_]*)")


def _env_example() -> dict[str, str]:
    """``NAME -> value`` of deploy/env.example (comments and trailing ``# ...`` removed)."""
    values: dict[str, str] = {}
    for line in (DEPLOY / "env.example").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        name, _, rest = line.partition("=")
        assert re.fullmatch(r"[A-Z][A-Z0-9_]*", name), f"malformed line: {line!r}"
        assert name not in values, f"{name} listed twice"
        values[name] = rest.split(" #", 1)[0].strip()
    return values


def _compose() -> dict[str, Any]:
    compose: dict[str, Any] = yaml.safe_load((DEPLOY / "compose.yaml").read_text(encoding="utf-8"))
    return compose


class _Recording(Mapping[str, str]):
    """A mapping that remembers every name looked up in it."""

    def __init__(self, values: dict[str, str]) -> None:
        self._values = values
        self.seen: set[str] = set()

    def __getitem__(self, name: str) -> str:
        self.seen.add(name)
        return self._values[name]

    def get(self, name: str, default: Any = None) -> Any:
        self.seen.add(name)
        return self._values.get(name, default)

    def __iter__(self) -> Iterator[str]:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


def test_env_example_documents_exactly_the_interpolated_variables() -> None:
    interpolated = set(_INTERPOLATION.findall((DEPLOY / "compose.yaml").read_text(encoding="utf-8")))
    documented = set(_env_example())
    assert interpolated - documented == set(), "compose reads variables env.example does not list"
    assert documented - interpolated == set(), "env.example lists variables compose never passes on"


def test_every_bff_setting_reaches_the_bff_container() -> None:
    env = _Recording({"UPSTREAM_MODE": "mock", "DOCS_SITE_URL": "https://docs.example/"})
    Settings.from_env(env)
    passed = set(_compose()["services"]["bff"]["environment"])
    assert env.seen - passed == set()


def test_env_example_holds_no_secrets() -> None:
    secret_names = re.compile(r"SECRET|PASSWORD|_KEY$|_KEYS$|TOKEN")
    for name, value in _env_example().items():
        if secret_names.search(name) and name != "TURNSTILE_SITE_KEY":
            assert value in ("", "CHANGE-ME"), f"{name} must be empty or CHANGE-ME"


def test_env_example_values_are_valid_bff_settings() -> None:
    values = _env_example()
    bff = {
        name: value for name, value in values.items() if name in _compose()["services"]["bff"]["environment"]
    }
    bff |= {"BFF_SECRET": "x" * 32, "WEKNORA_BASE_URL": "http://app:8080"}
    bff |= {"WEKNORA_EMBED_CHANNEL_ID": "ch-1", "WEKNORA_EMBED_TOKEN": "em_token"}
    settings = Settings.from_env(bff)
    assert settings.upstream_mode == "embed"
    assert settings.disclaimer  # blank DISCLAIMER falls back to the built-in text
