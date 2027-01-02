"""Per-process BFF state, request admission and the turn pipeline shared by the chat endpoints."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import AsyncGenerator, Callable, Sequence
from contextlib import aclosing
from dataclasses import dataclass

from starlette.requests import Request

from legalbot.anchors import AnchorStore
from legalbot.bff.jsonlog import client_tag
from legalbot.bff.limits import ConcurrencyLimiter, DailyBudget, Limited, RateLimiter, ScaledKey
from legalbot.bff.security import (
    ConversationRef,
    ConversationTokens,
    TurnstileVerifier,
    client_ip,
    derive_key,
)
from legalbot.bff.store import ConversationStore, MemoryConversationStore
from legalbot.bff.turn import run_turn, upstream_error_event
from legalbot.resolver import CitationResolver
from legalbot.settings import Settings
from legalbot.sse import Event
from legalbot.weknora import ChatUpstream

__all__ = ["Runtime"]

log = logging.getLogger("legalbot.turn")

_ALL_TURNS = "*"


@dataclass(slots=True)
class Runtime:
    """Everything a request handler needs; one instance per app."""

    settings: Settings
    store: AnchorStore
    upstream: ChatUpstream
    conversations: ConversationStore
    #: Turns each conversation may still take before Turnstile is due again.
    verified_turns: MemoryConversationStore[int]
    tokens: ConversationTokens
    limiter: RateLimiter
    key_limiter: RateLimiter
    budget: DailyBudget
    streams: ConcurrencyLimiter
    key_streams: ConcurrencyLimiter
    turns: ConcurrencyLimiter
    conversation_locks: ConcurrencyLimiter
    turnstile: TurnstileVerifier | None
    log_key: bytes
    openai_key: bytes

    @classmethod
    def build(
        cls,
        settings: Settings,
        store: AnchorStore,
        upstream: ChatUpstream,
        turnstile: TurnstileVerifier | None,
    ) -> Runtime:
        return cls(
            settings=settings,
            store=store,
            upstream=upstream,
            conversations=MemoryConversationStore(settings.conversation_ttl_s, settings.conversation_max),
            verified_turns=MemoryConversationStore(settings.conversation_ttl_s, settings.conversation_max),
            tokens=ConversationTokens(settings.bff_secret, settings.conversation_ttl_s),
            limiter=RateLimiter(settings.rate_per_min, settings.rate_per_day),
            key_limiter=RateLimiter(settings.server_key_rate_per_min, settings.server_key_rate_per_day),
            budget=DailyBudget(settings.global_daily_turns),
            streams=ConcurrencyLimiter(settings.max_streams_per_ip),
            key_streams=ConcurrencyLimiter(settings.server_key_max_streams),
            turns=ConcurrencyLimiter(settings.max_concurrent_turns, reason="busy"),
            conversation_locks=ConcurrencyLimiter(1),
            turnstile=turnstile,
            log_key=derive_key(settings.bff_secret, "log-client-hash"),
            openai_key=derive_key(settings.bff_secret, "openai-conversation"),
        )

    def client_ip(self, request: Request) -> str:
        peer = request.client.host if request.client else None
        return client_ip(peer, request.headers.get("x-forwarded-for"), self.settings.trusted_proxies)

    def admit(
        self, conversation_id: str, streams: ConcurrencyLimiter, stream_keys: Sequence[ScaledKey]
    ) -> list[Callable[[], None]]:
        """Take what one turn holds - a global turn slot, a slot of ``stream_keys`` in
        ``streams`` and the conversation's lock - and only then charge the global daily
        budget, so a request refused by a concurrency cap costs no budget.

        Returns the release functions; on :class:`Limited` nothing stays held.
        """
        releases: list[Callable[[], None]] = []
        try:
            releases.append(self.turns.acquire(_ALL_TURNS))
            releases.append(streams.acquire_many(stream_keys))
            releases.append(self.conversation_locks.acquire(conversation_id))
            self.budget.hit()
        except Limited:
            for release in releases:
                release()
            raise
        return releases

    def challenge_due(self, conversation: ConversationRef | None) -> bool:
        """Whether this turn needs a Turnstile solve: always for a new conversation, one the
        server no longer holds (evicted, expired, or lost in a restart) and one that used
        up the turns of its last solve."""
        if self.turnstile is None:
            return False
        if conversation is None or self.conversations.get(conversation.id) is None:
            return True
        return (self.verified_turns.get(conversation.id) or 0) <= 0

    def spend_verified_turn(self, conversation_id: str, *, solved: bool) -> None:
        """Count an admitted turn against the conversation's last solve (or a fresh one)."""
        if self.turnstile is None:
            return
        left = self.settings.turnstile_turns_per_solve if solved else self.verified_turns.get(conversation_id)
        self.verified_turns.put(conversation_id, max((left or 0) - 1, 0))

    async def chat_events(
        self, conversation: ConversationRef, message: str, ip: str, *, with_meta: bool
    ) -> AsyncGenerator[Event, None]:
        """Public events of one turn in ``conversation`` (created upstream on first use)."""
        conversation_id = conversation.id
        started = time.perf_counter()
        outcome, reason, citations = "error", "", 0
        try:
            conv = self.conversations.get(conversation_id)
            if conv is None:
                try:
                    async with asyncio.timeout(self.settings.upstream_timeout_s):
                        conv = await self.upstream.new_conversation(ip)
                except Exception as exc:  # noqa: BLE001 - reported as one generic public error event
                    reason = type(exc).__name__
                    yield upstream_error_event(exc)
                    return
                self.conversations.put(conversation_id, conv)
            if with_meta:
                yield Event(
                    "meta",
                    {
                        "conversation": self.tokens.issue(conversation),
                        "disclaimer": self.settings.disclaimer,
                    },
                )
            resolver = CitationResolver(self.store, self.settings.docs_site_url)
            turn = run_turn(
                self.upstream, conv, message, ip, resolver, timeout_s=self.settings.turn_timeout_s
            )
            async with aclosing(turn) as events:
                async for event in events:
                    if event.type == "done":
                        outcome, citations = "ok", len(event.data["citations"])
                    elif event.type == "error":
                        reason = event.data["message"]
                    yield event
        except (asyncio.CancelledError, GeneratorExit):
            if outcome != "ok":  # closing right after ``done`` (non-stream OpenAI) is success
                outcome = "cancelled"
            raise
        finally:
            self._log_turn(conversation_id, ip, message, outcome, reason, citations, started)

    def _log_turn(
        self,
        conversation_id: str,
        ip: str,
        message: str,
        outcome: str,
        reason: str,
        citations: int,
        started: float,
    ) -> None:
        extra: dict[str, object] = {
            "event": "chat_turn",
            "conversation": conversation_id[:8],
            "client": client_tag(self.log_key, ip),
            "outcome": outcome,
            "reason": reason,
            "citations": citations,
            "message_chars": len(message),
            "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        }
        if self.settings.log_message_content:
            extra["message"] = message
        log.info("chat turn", extra=extra)
