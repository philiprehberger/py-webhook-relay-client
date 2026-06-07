"""Sender-side client for the Webhook Relay API.

Uses :mod:`urllib.request` so the package has zero third-party runtime
dependencies. For endpoints the typed surface doesn't cover (manual
retry, dead-letters, webhook test probe) drop down to :meth:`request`.
"""

from __future__ import annotations

import json
from typing import Any
from urllib import error, parse, request

DEFAULT_BASE = "https://api.webhook-relay.dcsuniverse.com"
DEFAULT_TIMEOUT_SECONDS = 15


class WebhookRelayError(Exception):
    """Raised on 4xx / 5xx responses. Preserves the RFC 7807 problem payload."""

    def __init__(
        self,
        status: int,
        title: str,
        detail: str | None = None,
        raw: dict[str, Any] | None = None,
    ) -> None:
        self.status = status
        self.title = title
        self.detail = detail
        self.raw = raw
        message = f"{status} {title}: {detail}" if detail else f"{status} {title}"
        super().__init__(message)


class WebhookRelayClient:
    """Sender-side client. Construct once per API key."""

    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE,
        timeout_seconds: int = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        if not api_key:
            raise ValueError("WebhookRelayClient: api_key is required")
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    # ─── events ──────────────────────────────────────────────────────────

    def ingest(
        self,
        event_type: str,
        payload: dict[str, Any],
        idempotency_key: str | None = None,
    ) -> dict[str, Any]:
        headers = {"Idempotency-Key": idempotency_key} if idempotency_key else {}
        return self.request(
            "POST",
            "/v1/events",
            body={"type": event_type, "payload": payload},
            headers=headers,
        )

    def list_events(self, **params: str | int | None) -> dict[str, Any]:
        return self.request("GET", "/v1/events" + _qs(params))

    def get_event(self, event_id: str) -> dict[str, Any]:
        return self.request("GET", f"/v1/events/{parse.quote(event_id, safe='')}")

    # ─── subscriptions ───────────────────────────────────────────────────

    def create_subscription(
        self,
        url: str,
        name: str | None = None,
        event_filter: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"url": url}
        if name is not None:
            body["name"] = name
        if event_filter is not None:
            body["event_filter"] = event_filter
        return self.request("POST", "/v1/subscriptions", body=body)

    def list_subscriptions(self, **params: str | int | None) -> dict[str, Any]:
        return self.request("GET", "/v1/subscriptions" + _qs(params))

    def get_subscription(self, subscription_id: str) -> dict[str, Any]:
        return self.request("GET", f"/v1/subscriptions/{parse.quote(subscription_id, safe='')}")

    def pause_subscription(self, subscription_id: str) -> dict[str, Any]:
        return self.request(
            "POST", f"/v1/subscriptions/{parse.quote(subscription_id, safe='')}/pause"
        )

    def resume_subscription(self, subscription_id: str) -> dict[str, Any]:
        return self.request(
            "POST", f"/v1/subscriptions/{parse.quote(subscription_id, safe='')}/resume"
        )

    def rotate_subscription_secret(self, subscription_id: str) -> dict[str, Any]:
        return self.request(
            "POST", f"/v1/subscriptions/{parse.quote(subscription_id, safe='')}/rotate-secret"
        )

    # ─── deliveries ──────────────────────────────────────────────────────

    def list_deliveries(self, **params: str | int | None) -> dict[str, Any]:
        return self.request("GET", "/v1/deliveries" + _qs(params))

    def get_delivery(self, delivery_id: str) -> dict[str, Any]:
        return self.request("GET", f"/v1/deliveries/{parse.quote(delivery_id, safe='')}")

    # ─── escape hatch ────────────────────────────────────────────────────

    def request(
        self,
        method: str,
        path: str,
        body: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        url = f"{self._base_url}{path}"
        all_headers: dict[str, str] = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
        }
        encoded_body: bytes | None = None
        if body is not None:
            encoded_body = json.dumps(body).encode("utf-8")
            all_headers["Content-Type"] = "application/json"
        if headers:
            all_headers.update(headers)

        req = request.Request(url, data=encoded_body, method=method, headers=all_headers)

        try:
            with request.urlopen(req, timeout=self._timeout_seconds) as response:
                if response.status == 204:
                    return {}
                raw = response.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="replace") if e.fp is not None else ""
            decoded = json.loads(raw) if raw else {}
            status = decoded.get("status", e.code) if isinstance(decoded, dict) else e.code
            title = decoded.get("title", e.reason) if isinstance(decoded, dict) else e.reason
            detail = decoded.get("detail") if isinstance(decoded, dict) else None
            raise WebhookRelayError(
                status=int(status),
                title=str(title),
                detail=str(detail) if detail else None,
                raw=decoded if isinstance(decoded, dict) else None,
            ) from None


def _qs(params: dict[str, str | int | None]) -> str:
    filtered = {k: str(v) for k, v in params.items() if v is not None and v != ""}
    return "?" + parse.urlencode(filtered) if filtered else ""
