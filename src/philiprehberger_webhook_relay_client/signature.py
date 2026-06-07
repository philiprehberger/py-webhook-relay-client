"""Sign and verify Webhook Relay payloads.

Header format: ``t=<unix_ts>,v1=<hex_hmac_sha256>`` where the HMAC is
computed over ``"{t}.{raw_body}"`` using the subscription's signing
secret. Matches Stripe and Svix byte-for-byte.

The raw body must be the exact bytes received. ``json.dumps(json.loads(...))``
is NOT safe — Python's serializer may reorder keys or change whitespace,
breaking the signature.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from typing import NamedTuple


class Signed(NamedTuple):
    """Result of :func:`sign_body`."""

    timestamp: int
    signature: str
    header: str


def sign_body(secret: str, body: str | bytes, timestamp: int | None = None) -> Signed:
    """Produce a Webhook Relay-compatible signature header.

    Useful for tests and for standing up compatible senders.
    """
    if timestamp is None:
        timestamp = int(time.time())

    body_bytes = body.encode("utf-8") if isinstance(body, str) else body
    payload = f"{timestamp}.".encode("utf-8") + body_bytes
    signature = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()

    return Signed(timestamp=timestamp, signature=signature, header=f"t={timestamp},v1={signature}")


def verify_signature(
    secret: str,
    body: str | bytes,
    header: str | None,
    tolerance_seconds: int = 300,
) -> bool:
    """Return True if the header signature matches body + secret within tolerance.

    Constant-time comparison via :func:`hmac.compare_digest`.
    """
    if not header:
        return False

    parts: dict[str, str] = {}
    for segment in header.split(","):
        kv = segment.strip().split("=", 1)
        if len(kv) == 2:
            parts[kv[0]] = kv[1]

    if "t" not in parts or "v1" not in parts:
        return False

    try:
        ts = int(parts["t"])
    except ValueError:
        return False

    if abs(int(time.time()) - ts) > tolerance_seconds:
        return False

    body_bytes = body.encode("utf-8") if isinstance(body, str) else body
    signed = f"{ts}.".encode("utf-8") + body_bytes
    expected = hmac.new(secret.encode("utf-8"), signed, hashlib.sha256).hexdigest()

    return hmac.compare_digest(expected, parts["v1"])
