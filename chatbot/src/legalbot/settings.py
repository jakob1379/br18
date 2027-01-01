"""BFF configuration from environment variables (CONTRACT §5).

Every value is validated once at start-up; a misconfiguration fails fast with a
:class:`SettingsError` naming the variable, never at the first public request.

A blank variable counts as unset, so compose's ``${VAR:-}`` pass-through falls back to the
default (it never replaces, say, the legal disclaimer with an empty string).

Variables beyond the contract list (all optional): ``TURNSTILE_SITE_KEY`` (public key
the widget needs; set together with ``TURNSTILE_SECRET``), ``TURNSTILE_TURNS_PER_SOLVE``,
``MAX_STREAMS_PER_IP``, ``MAX_CONCURRENT_TURNS``, ``SERVER_KEY_RATE_PER_MIN``,
``SERVER_KEY_RATE_PER_DAY``, ``SERVER_KEY_MAX_STREAMS``, ``MAX_BODY_BYTES``,
``UPSTREAM_TIMEOUT_S``, ``UPSTREAM_STREAM_IDLE_S``, ``TURN_TIMEOUT_S``, ``CONVERSATION_TTL_S``,
``CONVERSATION_MAX``, ``LOG_MESSAGE_CONTENT`` and ``LOG_LEVEL``.
"""

from __future__ import annotations

import ipaddress
import logging
import os
import secrets
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal, cast
from urllib.parse import urlsplit

from legalbot.weknora import UPSTREAM_MAX_CONNECTIONS

__all__ = ["DEFAULT_DISCLAIMER", "Settings", "SettingsError", "UpstreamMode"]

log = logging.getLogger(__name__)

UpstreamMode = Literal["embed", "apikey", "mock"]
IPNetwork = ipaddress.IPv4Network | ipaddress.IPv6Network

DEFAULT_DISCLAIMER: Final = (
    "This assistant answers questions about the published documents only. "
    "It is not legal advice; always read the cited sections and consult a qualified lawyer."
)
_MIN_SECRET_LEN: Final = 32
_MIN_SERVER_KEY_LEN: Final = 24
_MODES: Final = ("embed", "apikey", "mock")


class SettingsError(ValueError):
    """A configuration variable is missing or invalid."""


@dataclass(frozen=True, slots=True)
class Settings:
    """Validated BFF settings. Build with :meth:`from_env` (or directly in tests)."""

    upstream_mode: UpstreamMode
    docs_site_url: str
    bff_secret: bytes
    anchor_store: Path = Path("build/anchor_store.json")
    weknora_base_url: str = ""
    weknora_api_key: str = ""
    weknora_agent_id: str = ""
    weknora_kb_id: str = ""
    weknora_embed_channel_id: str = ""
    weknora_embed_token: str = ""
    weknora_embed_origin: str = ""
    server_keys: tuple[str, ...] = ()
    allowed_origins: frozenset[str] = frozenset()
    trusted_proxies: tuple[IPNetwork, ...] = ()
    rate_per_min: int = 6
    rate_per_day: int = 100
    global_daily_turns: int = 2000
    max_message_chars: int = 2000
    max_streams_per_ip: int = 2
    #: Turns in flight at once across all clients. A turn holds its stream and, while it
    #: resolves a citation, one chunk request, so at most half the upstream pool.
    max_concurrent_turns: int = UPSTREAM_MAX_CONNECTIONS // 2
    #: Per ``BFF_SERVER_KEYS`` entry, across all of its conversation scopes.
    server_key_rate_per_min: int = 30
    server_key_rate_per_day: int = 1000
    server_key_max_streams: int = 8
    max_body_bytes: int = 16 * 1024
    turnstile_secret: str = ""
    turnstile_site_key: str = ""
    #: Turns one Turnstile solve buys a conversation before the challenge is due again.
    turnstile_turns_per_solve: int = 20
    disclaimer: str = DEFAULT_DISCLAIMER
    upstream_timeout_s: float = 30.0
    upstream_stream_idle_s: float = 60.0
    turn_timeout_s: float = 240.0
    conversation_ttl_s: int = 24 * 3600
    conversation_max: int = 10_000
    log_message_content: bool = False
    log_level: str = "INFO"

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        """Parse and validate ``env`` (defaults to :data:`os.environ`)."""
        e = _Env(os.environ if env is None else env)
        mode = e.text("UPSTREAM_MODE", "embed")
        if mode not in _MODES:
            raise SettingsError(f"UPSTREAM_MODE must be one of {', '.join(_MODES)}")
        settings = cls(
            upstream_mode=cast(UpstreamMode, mode),
            docs_site_url=_site_url(e.required("DOCS_SITE_URL")),
            bff_secret=_secret(e.text("BFF_SECRET", ""), mode),
            anchor_store=Path(e.text("ANCHOR_STORE", "build/anchor_store.json")),
            weknora_base_url=e.text("WEKNORA_BASE_URL", ""),
            weknora_api_key=e.text("WEKNORA_API_KEY", ""),
            weknora_agent_id=e.text("WEKNORA_AGENT_ID", ""),
            weknora_kb_id=e.text("WEKNORA_KB_ID", ""),
            weknora_embed_channel_id=e.text("WEKNORA_EMBED_CHANNEL_ID", ""),
            weknora_embed_token=e.text("WEKNORA_EMBED_TOKEN", ""),
            weknora_embed_origin=e.text("WEKNORA_EMBED_ORIGIN", ""),
            server_keys=_server_keys(e.text("BFF_SERVER_KEYS", "")),
            allowed_origins=_origins(e.text("ALLOWED_ORIGINS", "")),
            trusted_proxies=_networks(e.text("TRUSTED_PROXIES", "")),
            rate_per_min=e.integer("RATE_PER_MIN", 6),
            rate_per_day=e.integer("RATE_PER_DAY", 100),
            global_daily_turns=e.integer("GLOBAL_DAILY_TURNS", 2000),
            max_message_chars=e.integer("MAX_MESSAGE_CHARS", 2000, upper=2000),
            max_streams_per_ip=e.integer("MAX_STREAMS_PER_IP", 2),
            max_concurrent_turns=e.integer(
                "MAX_CONCURRENT_TURNS", UPSTREAM_MAX_CONNECTIONS // 2, upper=UPSTREAM_MAX_CONNECTIONS // 2
            ),
            server_key_rate_per_min=e.integer("SERVER_KEY_RATE_PER_MIN", 30),
            server_key_rate_per_day=e.integer("SERVER_KEY_RATE_PER_DAY", 1000),
            server_key_max_streams=e.integer("SERVER_KEY_MAX_STREAMS", 8),
            max_body_bytes=e.integer("MAX_BODY_BYTES", 16 * 1024, lower=1024),
            turnstile_secret=e.text("TURNSTILE_SECRET", ""),
            turnstile_site_key=e.text("TURNSTILE_SITE_KEY", ""),
            turnstile_turns_per_solve=e.integer("TURNSTILE_TURNS_PER_SOLVE", 20),
            disclaimer=e.text("DISCLAIMER", DEFAULT_DISCLAIMER),
            upstream_timeout_s=e.number("UPSTREAM_TIMEOUT_S", 30.0),
            upstream_stream_idle_s=e.number("UPSTREAM_STREAM_IDLE_S", 60.0),
            turn_timeout_s=e.number("TURN_TIMEOUT_S", 240.0),
            conversation_ttl_s=e.integer("CONVERSATION_TTL_S", 24 * 3600),
            conversation_max=e.integer("CONVERSATION_MAX", 10_000),
            log_message_content=e.flag("LOG_MESSAGE_CONTENT", False),
            log_level=e.text("LOG_LEVEL", "INFO").upper(),
        )
        settings.validate_upstream()
        if bool(settings.turnstile_secret) != bool(settings.turnstile_site_key):
            raise SettingsError(
                "TURNSTILE_SECRET and TURNSTILE_SITE_KEY must be set together: a site key alone "
                "shows a challenge the server never verifies"
            )
        return settings

    def validate_upstream(self) -> None:
        """Require the variables the selected upstream mode needs."""
        needed = {
            "embed": {
                "WEKNORA_BASE_URL": self.weknora_base_url,
                "WEKNORA_EMBED_CHANNEL_ID": self.weknora_embed_channel_id,
                "WEKNORA_EMBED_TOKEN": self.weknora_embed_token,
                "WEKNORA_EMBED_ORIGIN": self.weknora_embed_origin,
            },
            "apikey": {
                "WEKNORA_BASE_URL": self.weknora_base_url,
                "WEKNORA_API_KEY": self.weknora_api_key,
                "WEKNORA_AGENT_ID": self.weknora_agent_id,
                "WEKNORA_KB_ID": self.weknora_kb_id,
            },
            "mock": {},
        }[self.upstream_mode]
        missing = [name for name, value in needed.items() if not value]
        if missing:
            raise SettingsError(f"UPSTREAM_MODE={self.upstream_mode} requires {', '.join(missing)}")


class _Env:
    """Typed accessors over a string mapping; every error names the variable."""

    def __init__(self, env: Mapping[str, str]) -> None:
        self._env = env

    def text(self, name: str, default: str) -> str:
        """The stripped value; blank or missing means ``default``."""
        return self._env.get(name, "").strip() or default

    def required(self, name: str) -> str:
        value = self.text(name, "")
        if not value:
            raise SettingsError(f"{name} is required")
        return value

    def integer(self, name: str, default: int, *, lower: int = 1, upper: int | None = None) -> int:
        raw = self.text(name, "")
        try:
            value = int(raw) if raw else default
        except ValueError:
            raise SettingsError(f"{name} must be an integer") from None
        if value < lower or (upper is not None and value > upper):
            bound = f"between {lower} and {upper}" if upper is not None else f">= {lower}"
            raise SettingsError(f"{name} must be {bound}")
        return value

    def number(self, name: str, default: float) -> float:
        raw = self.text(name, "")
        try:
            value = float(raw) if raw else default
        except ValueError:
            raise SettingsError(f"{name} must be a number") from None
        if not value > 0:
            raise SettingsError(f"{name} must be > 0")
        return value

    def flag(self, name: str, default: bool) -> bool:
        raw = self.text(name, "").lower()
        if not raw:
            return default
        if raw in ("1", "true", "yes", "on"):
            return True
        if raw in ("0", "false", "no", "off"):
            return False
        raise SettingsError(f"{name} must be a boolean")


def _site_url(raw: str) -> str:
    parts = urlsplit(raw)
    if parts.scheme not in ("http", "https") or not parts.netloc or parts.query or parts.fragment:
        raise SettingsError("DOCS_SITE_URL must be an absolute http(s) URL without query or fragment")
    return raw if raw.endswith("/") else raw + "/"


def _secret(raw: str, mode: str) -> bytes:
    if raw:
        if len(raw) < _MIN_SECRET_LEN:
            raise SettingsError(f"BFF_SECRET must be at least {_MIN_SECRET_LEN} characters")
        return raw.encode()
    if mode == "mock":
        log.warning("BFF_SECRET unset: using an ephemeral random secret (mock mode only)")
        return secrets.token_bytes(32)
    raise SettingsError("BFF_SECRET is required")


def _server_keys(raw: str) -> tuple[str, ...]:
    keys = tuple(k.strip() for k in raw.split(",") if k.strip())
    if any(len(k) < _MIN_SERVER_KEY_LEN for k in keys):
        raise SettingsError(f"each BFF_SERVER_KEYS entry must be at least {_MIN_SERVER_KEY_LEN} characters")
    return keys


def _origin(item: str) -> str:
    """An exact ``scheme://host[:port]`` origin, lower-cased; wildcards and paths are rejected."""
    parts = urlsplit(item)
    if (
        parts.scheme not in ("http", "https")
        or not parts.hostname
        or "*" in item
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
        or parts.username
        or parts.password
    ):
        raise SettingsError(f"ALLOWED_ORIGINS entry {item!r} must be an exact http(s) origin")
    return f"{parts.scheme}://{parts.netloc}".lower()


def _origins(raw: str) -> frozenset[str]:
    return frozenset(_origin(item) for item in (o.strip() for o in raw.split(",")) if item)


def _networks(raw: str) -> tuple[IPNetwork, ...]:
    networks = []
    for item in (n.strip() for n in raw.split(",")):
        if not item:
            continue
        try:
            networks.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            raise SettingsError(f"TRUSTED_PROXIES entry {item!r} is not an IP address or network") from None
    return tuple(networks)
