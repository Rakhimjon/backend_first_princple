#
#  test_breaks.py
#  15-observability
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
15 buzish testlari: log, trace va metrika qayerda buziladi?
Ishga tushirish: python -m pytest -q test_breaks.py
"""

import io
import json
import logging
import re

import pytest
from fastapi.testclient import TestClient

from fastapi_observability import REQUESTS, JsonFormatter, app, log, repo

client = TestClient(app, raise_server_exceptions=False)
ORDER = {"productId": "sku_42", "quantity": 2, "cardNumber": "4111111111111111"}


@pytest.fixture
def logs():
    """Logger chiqishini xotiraga yig'adi. Har element: bitta JSON qator, dict qilib."""
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(JsonFormatter())
    log.addHandler(handler)
    old_level = log.level
    log.setLevel(logging.INFO)
    repo.rows.clear()
    yield lambda: [json.loads(line) for line in stream.getvalue().splitlines()]
    log.removeHandler(handler)
    log.setLevel(old_level)


def by_message(lines, message):
    return [l for l in lines if l["message"] == message]


def test_every_line_is_json_with_required_fields(logs):
    client.post("/v1/orders", json=ORDER)
    for line in logs():
        assert {"timestamp", "level", "message", "service", "request_id", "trace_id"} <= line.keys()


def test_request_id_from_header_reaches_service_log_and_response(logs):
    r = client.post("/v1/orders", json=ORDER, headers={"X-Request-ID": "req_mobil_1"})
    assert r.headers["X-Request-ID"] == "req_mobil_1"
    event = by_message(logs(), "order_created")[0]
    assert event["request_id"] == "req_mobil_1"  # Service request_id ni hech qayerdan olmadi


def test_request_id_generated_when_missing(logs):
    r = client.get("/v1/orders/ord_yoq")
    assert r.headers["X-Request-ID"].startswith("req_")
    assert r.json()["error"]["requestId"] == r.headers["X-Request-ID"]


def test_incoming_trace_id_is_kept_with_new_span(logs):
    incoming = "00-" + "a" * 32 + "-" + "b" * 16 + "-01"
    r = client.get("/v1/orders/ord_yoq", headers={"traceparent": incoming})
    _, trace_id, span_id, _ = r.headers["traceparent"].split("-")
    assert trace_id == "a" * 32 and span_id != "b" * 16
    assert by_message(logs(), "request_completed")[0]["trace_id"] == "a" * 32


def test_invalid_traceparent_starts_new_trace_not_crash(logs):
    r = client.get("/v1/orders/ord_yoq", headers={"traceparent": "00-abc123-span001-01"})
    assert r.status_code == 404
    assert re.fullmatch(r"00-[0-9a-f]{32}-[0-9a-f]{16}-01", r.headers["traceparent"])


def test_card_number_never_in_logs(logs):
    client.post("/v1/orders", json=ORDER)
    raw = json.dumps(logs())
    assert "4111111111111111" not in raw
    assert by_message(logs(), "order_created")[0]["card_number"] == "***"


def test_500_stack_in_log_not_in_response(logs):
    r = client.get("/v1/boom", headers={"X-Request-ID": "req_shikoyat"})
    assert r.status_code == 500
    assert r.headers["X-Request-ID"] == r.json()["error"]["requestId"] == "req_shikoyat"
    assert "Traceback" not in r.text and "DB ulanishi" not in r.text
    error = by_message(logs(), "unhandled_exception")[0]
    assert "RuntimeError: DB ulanishi uzildi" in error["stack"]
    assert error["request_id"] == "req_shikoyat"  # mijoz shikoyati -> logdagi aynan shu qator


def test_debug_hidden_at_info_level(logs):
    client.get("/v1/orders/ord_yoq")
    assert by_message(logs(), "order_lookup_miss") == []


def test_metrics_use_route_template_not_raw_path(logs):
    before = len(REQUESTS.collect()[0].samples)
    for n in range(20):
        client.get(f"/v1/orders/ord_{n}")
    text = client.get("/metrics").text
    assert 'route="/v1/orders/{order_id}"' in text and "ord_7" not in text
    assert len(REQUESTS.collect()[0].samples) - before <= 2  # 20 emas: kardinallik nazoratda


def test_business_counter_and_histogram_exposed(logs):
    client.post("/v1/orders", json=ORDER)
    text = client.get("/metrics").text
    assert re.search(r"^orders_created_total [1-9]", text, re.M)
    assert "http_request_duration_seconds_bucket" in text
