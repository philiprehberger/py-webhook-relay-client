"""Client tests using urllib mocking."""

from __future__ import annotations

import io
import json
from typing import Any
from unittest import mock

import pytest

from philiprehberger_webhook_relay_client import WebhookRelayClient, WebhookRelayError


def fake_response(status: int, body: dict[str, Any], headers: dict[str, str] | None = None):
    payload = json.dumps(body).encode("utf-8")
    response = mock.MagicMock()
    response.status = status
    response.read.return_value = payload
    response.__enter__ = lambda self_: self_
    response.__exit__ = lambda *_args, **_kw: False
    return response


def test_ingest_sends_bearer_idempotency_and_body() -> None:
    captured: dict[str, Any] = {}

    def opener(req: Any, timeout: int):  # noqa: ARG001
        captured["url"] = req.full_url
        captured["method"] = req.get_method()
        captured["headers"] = {k.lower(): v for k, v in req.header_items()}
        captured["body"] = req.data.decode("utf-8") if req.data else None
        return fake_response(
            202, {"id": "01TEST", "type": "x", "payload": {}, "deliveries_summary": {}}
        )

    client = WebhookRelayClient(api_key="whk_test_abc")
    with mock.patch(
        "philiprehberger_webhook_relay_client.client.request.urlopen", side_effect=opener
    ):
        client.ingest(event_type="order.created", payload={"orderId": 42}, idempotency_key="order-42")

    assert captured["method"] == "POST"
    assert captured["url"] == "https://api.webhook-relay.dcsuniverse.com/v1/events"
    assert captured["headers"]["authorization"] == "Bearer whk_test_abc"
    assert captured["headers"]["idempotency-key"] == "order-42"
    assert captured["headers"]["content-type"] == "application/json"
    assert json.loads(captured["body"]) == {"type": "order.created", "payload": {"orderId": 42}}


def test_4xx_raises_webhook_relay_error_with_problem_body() -> None:
    from urllib import error as urllib_error

    def opener(req: Any, timeout: int):  # noqa: ARG001
        problem = {
            "type": "about:blank",
            "title": "Invalid request",
            "status": 400,
            "detail": "type missing",
        }
        raise urllib_error.HTTPError(
            url=req.full_url,
            code=400,
            msg="Bad Request",
            hdrs={},  # type: ignore[arg-type]
            fp=io.BytesIO(json.dumps(problem).encode("utf-8")),
        )

    client = WebhookRelayClient(api_key="whk_test_x")
    with mock.patch(
        "philiprehberger_webhook_relay_client.client.request.urlopen", side_effect=opener
    ):
        with pytest.raises(WebhookRelayError) as info:
            client.ingest(event_type="", payload={})

    err = info.value
    assert err.status == 400
    assert err.title == "Invalid request"
    assert err.detail == "type missing"


def test_list_subscriptions_encodes_query_params() -> None:
    captured: dict[str, Any] = {}

    def opener(req: Any, timeout: int):  # noqa: ARG001
        captured["url"] = req.full_url
        return fake_response(200, {"data": [], "next_cursor": None})

    client = WebhookRelayClient(api_key="whk_test_x")
    with mock.patch(
        "philiprehberger_webhook_relay_client.client.request.urlopen", side_effect=opener
    ):
        client.list_subscriptions(state="paused", limit=10)

    assert captured["url"].endswith("/v1/subscriptions?state=paused&limit=10")


def test_custom_base_url_is_honored() -> None:
    captured: dict[str, Any] = {}

    def opener(req: Any, timeout: int):  # noqa: ARG001
        captured["url"] = req.full_url
        return fake_response(200, {"status": "healthy", "version": "1.0"})

    client = WebhookRelayClient(
        api_key="whk_test_x",
        base_url="https://my.relay.example/",
    )
    with mock.patch(
        "philiprehberger_webhook_relay_client.client.request.urlopen", side_effect=opener
    ):
        client.request("GET", "/v1/healthz")

    assert captured["url"] == "https://my.relay.example/v1/healthz"


def test_api_key_is_required() -> None:
    with pytest.raises(ValueError, match="api_key is required"):
        WebhookRelayClient(api_key="")
