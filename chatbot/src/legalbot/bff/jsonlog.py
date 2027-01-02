"""Structured JSON logging for the BFF.

One JSON object per line. Fields passed via ``extra=`` are included when they are in
:data:`FIELDS`; anything else (in particular message text, unless the operator opts in
with ``LOG_MESSAGE_CONTENT``) never reaches the log. Client addresses are logged as a
keyed hash (:func:`client_tag`), enough to correlate abuse without storing raw IPs.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import sys
from datetime import UTC, datetime
from typing import Final

__all__ = ["FIELDS", "JsonFormatter", "client_tag", "configure_logging"]

FIELDS: Final = (
    "event",
    "method",
    "path",
    "status",
    "duration_ms",
    "client",
    "conversation",
    "outcome",
    "reason",
    "citations",
    "message_chars",
    "message",
    "retry_after",
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, object] = {
            "ts": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname.lower(),
            "logger": record.name,
            "msg": record.getMessage(),
        }
        for field in FIELDS:
            if field in record.__dict__:
                entry[field] = record.__dict__[field]
        if record.exc_info and record.exc_info[0] is not None:
            entry["exc_type"] = record.exc_info[0].__name__
            entry["exc"] = self.formatException(record.exc_info)
        return json.dumps(entry, ensure_ascii=False, default=str)


def configure_logging(level: str) -> None:
    """Route ``legalbot`` and uvicorn logs through :class:`JsonFormatter` on stderr."""
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    for name in ("legalbot", "uvicorn", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers[:] = [handler]
        logger.setLevel(level)
        logger.propagate = False
    # The BFF writes its own access line without query strings or client IPs.
    logging.getLogger("uvicorn.access").disabled = True


def client_tag(key: bytes, client: str) -> str:
    """Short keyed hash of a client address for correlation in logs."""
    return hmac.new(key, client.encode(), hashlib.sha256).hexdigest()[:16]
