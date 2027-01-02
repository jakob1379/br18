"""Public event model and wire encoders for the BFF's two streaming surfaces.

* ``/api/chat`` speaks named Server-Sent Events: ``event: <type>\\ndata: <json>\\n\\n``
  (CONTRACT §5). :func:`encode_event` produces exactly that.
* ``/v1/chat/completions`` speaks OpenAI's unnamed ``data: <json>`` frames terminated by
  ``data: [DONE]`` (:func:`encode_openai_chunk`, :data:`OPENAI_DONE`).

JSON is always serialised with escaped newlines, so a payload can never break out of
its ``data:`` line or forge another event.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Final, Literal

__all__ = [
    "OPENAI_DONE",
    "Event",
    "EventType",
    "encode_event",
    "encode_openai_chunk",
]

EventType = Literal["meta", "status", "delta", "citation", "done", "error"]

OPENAI_DONE: Final = b"data: [DONE]\n\n"


@dataclass(frozen=True, slots=True)
class Event:
    """One public event. ``data`` must already be free of upstream-internal fields."""

    type: EventType
    data: dict[str, Any] = field(default_factory=dict)


def _dumps(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def encode_event(event: Event) -> bytes:
    """``event: <type>\\ndata: <json>\\n\\n`` (UTF-8)."""
    return f"event: {event.type}\ndata: {_dumps(event.data)}\n\n".encode()


def encode_openai_chunk(payload: dict[str, Any]) -> bytes:
    """One OpenAI streaming frame: ``data: <json>\\n\\n``."""
    return f"data: {_dumps(payload)}\n\n".encode()
