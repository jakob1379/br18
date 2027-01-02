"""In-process abuse controls: per-client token buckets, a global daily budget and
concurrency caps.

A request can be charged to several keys at once (``hit_many``/``acquire_many``), each with
a *scale*: the multiple of the configured limits that key gets. That is how an IPv6
client's /64, /56 and /48 share progressively larger caps (:func:`~legalbot.bff.security.rate_keys`).

State is per worker process. Run the BFF with a single worker (or move these behind a
shared store) so limits are not multiplied by the worker count.
"""

from __future__ import annotations

import math
import time
from collections import OrderedDict
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Final

__all__ = ["ConcurrencyLimiter", "DailyBudget", "Limited", "RateLimiter", "ScaledKey"]

Clock = Callable[[], float]
#: A limit key and the multiple of the configured limits it gets.
ScaledKey = tuple[str, int]
_DEFAULT_MAX_CLIENTS: Final = 100_000


class Limited(Exception):
    """A limit was hit; ``retry_after`` is in whole seconds (>= 1)."""

    def __init__(self, reason: str, retry_after: int) -> None:
        super().__init__(reason)
        self.reason = reason
        self.retry_after = max(1, retry_after)


@dataclass(slots=True)
class _Bucket:
    tokens: float
    updated: float

    def refill(self, now: float, capacity: float, rate: float) -> None:
        self.tokens = min(capacity, self.tokens + (now - self.updated) * rate)
        self.updated = now

    def wait(self, rate: float) -> float:
        """Seconds until one token is available."""
        return 0.0 if self.tokens >= 1 else (1 - self.tokens) / rate


class RateLimiter:
    """Two token buckets per key: ``per_min`` per minute and ``per_day`` per day.

    A request consumes from every bucket it is charged to or from none. Keys are kept in
    an LRU bounded by ``max_clients``; an evicted key starts with full buckets again.
    """

    def __init__(
        self,
        per_min: int,
        per_day: int,
        *,
        clock: Clock = time.monotonic,
        max_clients: int = _DEFAULT_MAX_CLIENTS,
    ) -> None:
        self._limits = ((float(per_min), per_min / 60.0), (float(per_day), per_day / 86_400.0))
        self._clock = clock
        self._max = max_clients
        self._buckets: OrderedDict[str, tuple[_Bucket, _Bucket]] = OrderedDict()

    def hit(self, key: str) -> None:
        """Consume one request for ``key`` or raise :class:`Limited`."""
        self.hit_many(((key, 1),))

    def hit_many(self, keys: Sequence[ScaledKey]) -> None:
        """Consume one request from every key (``scale`` times the limits each) or raise
        :class:`Limited` having consumed nothing."""
        now = self._clock()
        waits = [0.0]
        charged: list[_Bucket] = []
        for key, scale in keys:
            buckets = self._buckets_of(key, scale, now)
            for bucket, (capacity, rate) in zip(buckets, self._limits, strict=True):
                bucket.refill(now, capacity * scale, rate * scale)
                waits.append(bucket.wait(rate * scale))
            charged.extend(buckets)
        if max(waits) > 0:
            raise Limited("rate_limited", math.ceil(max(waits)))
        for bucket in charged:
            bucket.tokens -= 1

    def _buckets_of(self, key: str, scale: int, now: float) -> tuple[_Bucket, _Bucket]:
        buckets = self._buckets.get(key)
        if buckets is None:
            (minute_cap, _), (day_cap, _) = self._limits
            buckets = (_Bucket(minute_cap * scale, now), _Bucket(day_cap * scale, now))
            self._buckets[key] = buckets
            if len(self._buckets) > self._max:
                self._buckets.popitem(last=False)
        self._buckets.move_to_end(key)
        return buckets


class DailyBudget:
    """A global number of turns per UTC day."""

    def __init__(self, turns: int, *, now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self._turns = turns
        self._now = now
        self._day = self._now().date()
        self._used = 0

    def hit(self) -> None:
        now = self._now()
        if now.date() != self._day:
            self._day, self._used = now.date(), 0
        if self._used >= self._turns:
            midnight = datetime.combine(self._day + timedelta(days=1), datetime.min.time(), UTC)
            raise Limited("daily_budget_exhausted", math.ceil((midnight - now).total_seconds()))
        self._used += 1


class ConcurrencyLimiter:
    """At most ``limit`` simultaneous holders per key; a full key raises ``Limited(reason)``."""

    def __init__(self, limit: int, *, reason: str = "too_many_streams") -> None:
        self._limit = limit
        self._reason = reason
        self._active: dict[str, int] = {}

    def acquire(self, key: str) -> Callable[[], None]:
        """Take a slot or raise :class:`Limited`; returns an idempotent release function."""
        return self.acquire_many(((key, 1),))

    def acquire_many(self, keys: Sequence[ScaledKey]) -> Callable[[], None]:
        """Take a slot of every key (``scale * limit`` slots each) or none of them."""
        if any(self._active.get(key, 0) >= self._limit * scale for key, scale in keys):
            raise Limited(self._reason, 5)
        names = [key for key, _ in keys]
        for key in names:
            self._active[key] = self._active.get(key, 0) + 1
        released = False

        def release() -> None:
            nonlocal released
            if released:
                return
            released = True
            for key in names:
                remaining = self._active.get(key, 1) - 1
                if remaining > 0:
                    self._active[key] = remaining
                else:
                    self._active.pop(key, None)

        return release

    def active(self, key: str) -> int:
        return self._active.get(key, 0)
