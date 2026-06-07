"""Verifier round-trip tests."""

from __future__ import annotations

import hashlib
import hmac
import time

import pytest

from philiprehberger_webhook_relay_client import sign_body, verify_signature

SECRET = "whsec_test_round_trip"


def test_verify_accepts_a_fresh_signature() -> None:
    body = '{"event":"order.created","amount":100}'
    signed = sign_body(SECRET, body)
    assert verify_signature(SECRET, body, signed.header) is True


def test_verify_rejects_tampered_body() -> None:
    signed = sign_body(SECRET, "original body")
    assert verify_signature(SECRET, "tampered body", signed.header) is False


def test_verify_rejects_wrong_secret() -> None:
    signed = sign_body(SECRET, "body")
    assert verify_signature("whsec_wrong", "body", signed.header) is False


def test_verify_rejects_stale_timestamp() -> None:
    signed = sign_body(SECRET, "body", timestamp=int(time.time()) - 1000)
    assert verify_signature(SECRET, "body", signed.header, tolerance_seconds=300) is False


@pytest.mark.parametrize(
    "header",
    ["garbage", "t=abc,v1=xyz", "v1=xyz", "", None],
)
def test_verify_rejects_malformed_headers(header: str | None) -> None:
    assert verify_signature(SECRET, "body", header) is False


def test_sign_body_matches_independent_hmac() -> None:
    body = '{"x":1}'
    ts = 1717000000
    expected = hmac.new(SECRET.encode(), f"{ts}.{body}".encode(), hashlib.sha256).hexdigest()
    signed = sign_body(SECRET, body, timestamp=ts)
    assert signed.signature == expected
    assert signed.header == f"t={ts},v1={expected}"
    assert signed.timestamp == ts


def test_verify_accepts_bytes_body() -> None:
    body = b'{"event":"order.created"}'
    signed = sign_body(SECRET, body)
    assert verify_signature(SECRET, body, signed.header) is True
