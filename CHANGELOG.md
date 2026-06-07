# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-06-07

### Added

- `verify_signature(secret, body, header, tolerance_seconds=300)` — receiver-side HMAC verifier matching the `t=…,v1=…` Stripe/Svix header format. Accepts `str` or `bytes` bodies. Constant-time comparison via `hmac.compare_digest`.
- `sign_body(secret, body, timestamp=None)` — produces the same header format for tests and compatible senders. Returns a `Signed` named tuple.
- `WebhookRelayClient` — small urllib-based client covering events, subscriptions, and deliveries. Zero runtime dependencies.
- `WebhookRelayError` — raised on 4xx/5xx with the RFC 7807 problem payload preserved.
