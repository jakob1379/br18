"""Construct the :class:`~legalbot.weknora.ChatUpstream` for ``UPSTREAM_MODE``.

* ``embed`` (recommended): :class:`~legalbot.weknora.EmbedClient`; WeKnora forces the
  agent/KB and applies its own per-IP limits on top of ours.
* ``apikey``: :class:`~legalbot.weknora.WeKnoraClient` with ``agent_id`` and
  ``knowledge_base_ids`` pinned from settings.
* ``mock``: the embed client, wired in-process to ``legalbot.mock.fake_weknora``
  (loaded with the same anchor store) through :class:`httpx.ASGITransport`.
"""

from __future__ import annotations

import importlib

import httpx

from legalbot.settings import Settings
from legalbot.weknora import EmbedClient, WeKnoraClient

__all__ = ["MOCK_BASE_URL", "build_upstream"]

MOCK_BASE_URL = "http://fake-weknora.invalid"


def _timeout(settings: Settings) -> httpx.Timeout:
    return httpx.Timeout(settings.upstream_timeout_s, connect=min(5.0, settings.upstream_timeout_s))


def build_upstream(settings: Settings, kb_id: str) -> EmbedClient | WeKnoraClient:
    """The upstream client; ``kb_id`` (from the anchor store) is used when ``WEKNORA_KB_ID`` is unset."""
    if settings.upstream_mode == "embed":
        return EmbedClient(
            settings.weknora_base_url,
            settings.weknora_embed_channel_id,
            settings.weknora_embed_token,
            settings.weknora_embed_origin,
            _timeout(settings),
            stream_read_timeout=settings.upstream_stream_idle_s,
        )
    if settings.upstream_mode == "apikey":
        return WeKnoraClient(
            settings.weknora_base_url,
            settings.weknora_api_key,
            _timeout(settings),
            agent_id=settings.weknora_agent_id,
            knowledge_base_ids=[settings.weknora_kb_id or kb_id],
            stream_read_timeout=settings.upstream_stream_idle_s,
        )
    return _mock_upstream(settings)


def _mock_upstream(settings: Settings) -> EmbedClient:
    """The preferred embed path, served in-process by the fake with its default channel."""
    try:
        fake = importlib.import_module("legalbot.mock.fake_weknora")
    except ModuleNotFoundError as exc:
        raise RuntimeError("UPSTREAM_MODE=mock needs legalbot.mock.fake_weknora") from exc
    return EmbedClient(
        MOCK_BASE_URL,
        fake.DEFAULT_CHANNEL_ID,
        fake.DEFAULT_PUBLISH_TOKEN,
        fake.DEFAULT_ORIGIN,
        _timeout(settings),
        stream_read_timeout=settings.upstream_stream_idle_s,
        transport=httpx.ASGITransport(app=fake.create_app(settings.anchor_store)),
    )
