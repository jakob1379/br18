"""Request-level security primitives for the public BFF.

* :func:`client_ip` / :func:`rate_keys` - the visitor address, trusting
  ``X-Forwarded-For`` only when the TCP peer is a configured proxy, and the limit keys
  it is charged to.
* :func:`sanitize_message` - normalisation and character filtering of user input.
* :class:`ConversationTokens` - HMAC-signed opaque conversation tokens with an absolute expiry.
* :func:`match_server_key` - constant-time bearer key check for ``/v1``.
* :class:`TurnstileVerifier` - Cloudflare Turnstile ``siteverify`` (fails closed).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import ipaddress
import logging
import re
import secrets
import time
import unicodedata
from collections.abc import Callable, Sequence
from typing import Final, NamedTuple

import httpx

from legalbot.bff.limits import ScaledKey
from legalbot.settings import IPNetwork

__all__ = [
    "ConversationRef",
    "ConversationTokens",
    "InvalidMessage",
    "TurnstileVerifier",
    "client_ip",
    "derive_key",
    "match_server_key",
    "rate_key",
    "rate_keys",
    "sanitize_message",
]

log = logging.getLogger(__name__)

UNKNOWN_CLIENT: Final = "unknown"
IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address


def derive_key(secret: bytes, purpose: str) -> bytes:
    """A purpose-specific subkey, so one secret never signs two kinds of data."""
    return hmac.new(secret, f"legalbot/{purpose}".encode(), hashlib.sha256).digest()


# --------------------------------------------------------------------------- client address


def _parse_ip(raw: str | None) -> IPAddress | None:
    if not raw:
        return None
    try:
        ip = ipaddress.ip_address(raw.strip())
    except ValueError:
        return None
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        return ip.ipv4_mapped
    return ip


def client_ip(peer: str | None, forwarded_for: str | None, trusted: Sequence[IPNetwork]) -> str:
    """The visitor IP.

    ``X-Forwarded-For`` is read right-to-left only while the hop that added an entry
    is a trusted proxy; the first untrusted address is the client. With no trusted
    proxies configured the header is ignored entirely (it is client-controlled).
    """
    ip = _parse_ip(peer)
    if ip is None:
        return UNKNOWN_CLIENT
    hops = [h for h in (forwarded_for or "").split(",") if h.strip()]
    while hops and any(ip in net for net in trusted):
        hop = _parse_ip(hops.pop())
        if hop is None:
            break
        ip = hop
    return str(ip)


#: The IPv6 prefixes a client is charged to, narrowest first, with the multiple of the
#: per-client limits each one shares. A /64 is one subscriber, but ISPs commonly delegate a
#: /56 to one home and a /48 to one site or hosting customer, so a single connection holds
#: up to 256 or 65,536 /64s. A /56 shares 4x and a /48 16x the limits of one /64.
_IPV6_TIERS: Final = ((64, 1), (56, 4), (48, 16))


def rate_keys(ip: str) -> tuple[ScaledKey, ...]:
    """The limit keys of an address: an IPv4 address alone (canonical form); for IPv6 its
    /64, /56 and /48. Anything unparsable is its own key."""
    parsed = _parse_ip(ip)
    if isinstance(parsed, ipaddress.IPv6Address):
        return tuple(
            (str(ipaddress.IPv6Network((parsed, bits), strict=False)), scale) for bits, scale in _IPV6_TIERS
        )
    return ((ip if parsed is None else str(parsed), 1),)


def rate_key(ip: str) -> str:
    """The narrowest limit key of an address (IPv6: its /64, one subscriber)."""
    return rate_keys(ip)[0][0]


# --------------------------------------------------------------------------- user input


class InvalidMessage(ValueError):
    """The message is empty or too long after sanitisation."""


#: Bidirectional overrides/isolates ("Trojan Source") and the Arabic letter mark.
_BIDI_CONTROLS: Final = frozenset({0x061C, 0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)})
_EXCESS_BLANK_LINES: Final = re.compile(r"\n{3,}")


def _keep(ch: str) -> bool:
    if ch in "\n\t":
        return True
    return unicodedata.category(ch) not in ("Cc", "Cs") and ord(ch) not in _BIDI_CONTROLS


def sanitize_message(raw: str, max_chars: int) -> str:
    """NFC-normalise, drop control/surrogate/bidi-override characters, bound length."""
    text = unicodedata.normalize("NFC", raw.replace("\r\n", "\n").replace("\r", "\n"))
    text = "".join(ch for ch in text if _keep(ch))
    text = _EXCESS_BLANK_LINES.sub("\n\n", text).strip()
    if not text:
        raise InvalidMessage("empty")
    if len(text) > max_chars:
        raise InvalidMessage("too_long")
    return text


# --------------------------------------------------------------------------- conversation tokens


_TOKEN_RE: Final = re.compile(r"^v1\.([A-Za-z0-9_-]{16,64})\.(\d{1,12})\.([A-Za-z0-9_-]{43})$")


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


class ConversationRef(NamedTuple):
    """A conversation: its server-side id and the absolute expiry of its tokens."""

    id: str
    expires: int


class ConversationTokens:
    """``v1.<id>.<expiry>.<HMAC-SHA256>`` tokens naming a server-side conversation.

    The id is random and meaningless without the server-side store; the signature
    stops clients from guessing or forging ids. The expiry is fixed when the
    conversation starts and every re-issued token keeps it, so no conversation (and no
    Turnstile exemption tied to one) outlives ``ttl_s``, however many turns it takes.
    """

    def __init__(self, secret: bytes, ttl_s: int, *, clock: Callable[[], float] = time.time) -> None:
        self._key = derive_key(secret, "conversation-token/v1")
        self._ttl = ttl_s
        self._clock = clock

    def _sign(self, conversation_id: str, expires: int) -> str:
        message = f"v1.{conversation_id}.{expires}".encode()
        return _b64(hmac.new(self._key, message, hashlib.sha256).digest())

    def start(self, conversation_id: str | None = None) -> ConversationRef:
        """A conversation (a random id unless given) whose tokens expire ``ttl_s`` from now."""
        return ConversationRef(conversation_id or secrets.token_urlsafe(18), int(self._clock()) + self._ttl)

    def issue(self, conversation: ConversationRef) -> str:
        """A token for ``conversation``, expiring when the conversation does."""
        conversation_id, expires = conversation
        return f"v1.{conversation_id}.{expires}.{self._sign(conversation_id, expires)}"

    def verify(self, token: str | None) -> ConversationRef | None:
        """The conversation of a valid, unexpired token; otherwise ``None``."""
        if not isinstance(token, str) or not (match := _TOKEN_RE.fullmatch(token)):
            return None
        conversation_id, expires_raw, signature = match.groups()
        expires = int(expires_raw)
        if not hmac.compare_digest(signature, self._sign(conversation_id, expires)):
            return None
        return ConversationRef(conversation_id, expires) if expires > self._clock() else None


# --------------------------------------------------------------------------- server keys


def match_server_key(authorization: str | None, keys: Sequence[str]) -> int | None:
    """Index of the configured key presented as ``Bearer <key>``, compared in constant time.

    Every key is compared (no early exit) over fixed-length digests, so neither the
    position nor the length of a key leaks through timing.
    """
    if not authorization or not keys:
        return None
    scheme, _, presented = authorization.partition(" ")
    if scheme.lower() != "bearer" or not presented.strip():
        return None
    digest = hashlib.sha256(presented.strip().encode()).digest()
    found: int | None = None
    for index, key in enumerate(keys):
        if hmac.compare_digest(digest, hashlib.sha256(key.encode()).digest()):
            found = index
    return found


# --------------------------------------------------------------------------- Turnstile

TURNSTILE_VERIFY_URL: Final = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
_MAX_TURNSTILE_TOKEN: Final = 2048


class TurnstileVerifier:
    """Server-side Turnstile check. Network or protocol errors count as failure."""

    def __init__(self, secret: str, client: httpx.AsyncClient, *, timeout_s: float = 5.0) -> None:
        self._secret = secret
        self._client = client
        self._timeout = timeout_s

    async def verify(self, token: str | None, remote_ip: str | None) -> bool:
        if not token or len(token) > _MAX_TURNSTILE_TOKEN:
            return False
        form = {"secret": self._secret, "response": token}
        if _parse_ip(remote_ip) is not None:
            form["remoteip"] = str(remote_ip)
        try:
            response = await self._client.post(TURNSTILE_VERIFY_URL, data=form, timeout=self._timeout)
            body = response.json() if response.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            log.warning("turnstile verification unavailable", extra={"event": "turnstile_error"})
            return False
        return isinstance(body, dict) and body.get("success") is True
