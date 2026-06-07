"""Webhook Relay Python SDK — verifier + sender client.

Zero runtime dependencies. Receiver-side ``verify_signature`` matches the
``t=…,v1=…`` Stripe / Svix header format used by Webhook Relay
byte-for-byte.
"""

from .client import (
    DEFAULT_BASE,
    DEFAULT_TIMEOUT_SECONDS,
    WebhookRelayClient,
    WebhookRelayError,
)
from .signature import Signed, sign_body, verify_signature

__all__ = [
    "DEFAULT_BASE",
    "DEFAULT_TIMEOUT_SECONDS",
    "Signed",
    "WebhookRelayClient",
    "WebhookRelayError",
    "sign_body",
    "verify_signature",
]
__version__ = "0.1.0"
