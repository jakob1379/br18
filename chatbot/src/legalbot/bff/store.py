"""Server-side conversation state: opaque id → upstream conversation (CONTRACT §5).

The id travels to the browser only inside an HMAC-signed token
(:mod:`legalbot.bff.security`); the WeKnora session id and embed ``sig`` never do.
:class:`ConversationStore` is the pluggable interface; :class:`MemoryConversationStore`
is an in-process LRU with a sliding TTL, also used for other per-conversation values
(the Turnstile-verified turns a conversation has left).
"""

from __future__ import annotations

import time
from collections import OrderedDict
from collections.abc import Callable
from typing import Generic, Protocol, TypeVar

from legalbot.weknora import UpstreamConv

__all__ = ["ConversationStore", "MemoryConversationStore"]

V = TypeVar("V")


class ConversationStore(Protocol):
    def get(self, conversation_id: str) -> UpstreamConv | None: ...

    def put(self, conversation_id: str, conv: UpstreamConv) -> None: ...


class MemoryConversationStore(Generic[V]):
    """LRU of at most ``max_entries`` per-conversation values; each expires ``ttl_s`` after last use."""

    def __init__(
        self, ttl_s: float, max_entries: int, *, clock: Callable[[], float] = time.monotonic
    ) -> None:
        self._ttl = ttl_s
        self._max = max_entries
        self._clock = clock
        self._items: OrderedDict[str, tuple[float, V]] = OrderedDict()

    def get(self, conversation_id: str) -> V | None:
        item = self._items.get(conversation_id)
        if item is None:
            return None
        expires, value = item
        now = self._clock()
        if now >= expires:
            del self._items[conversation_id]
            return None
        self._items[conversation_id] = (now + self._ttl, value)
        self._items.move_to_end(conversation_id)
        return value

    def put(self, conversation_id: str, value: V) -> None:
        self._items[conversation_id] = (self._clock() + self._ttl, value)
        self._items.move_to_end(conversation_id)
        while len(self._items) > self._max:
            self._items.popitem(last=False)

    def __len__(self) -> int:
        return len(self._items)
