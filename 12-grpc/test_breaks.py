"""
12 buzish testlari — sekin va aniq.
"""

from fastapi.testclient import TestClient
from fastapi_grpc import app
from raw_grpc import (
    DeadlineExceeded,
    call_with_deadline,
    chat_bidi,
    check_contract,
    frame,
    get_user_unary,
    list_orders_server_stream,
    sum_amounts_client_stream,
    unframe,
)

client = TestClient(app)


def test_rpc_ok():
    r = client.post("/rpc/GetUser", json={"id": 42})
    assert r.status_code == 200 and r.json()["name"] == "Aziz"


def test_rpc_404():
    assert client.post("/rpc/GetUser", json={"id": 999}).status_code == 404


def test_rpc_strict_422():
    assert client.post("/rpc/GetUser", json={"id": "42"}).status_code == 422
    assert client.post("/rpc/GetUser", json={}).status_code == 422


def test_stream_3_lines():
    r = client.get("/stream/orders?user_id=42")
    assert r.status_code == 200
    lines = [l for l in r.text.strip().split("\n") if l]
    assert len(lines) == 3


def test_frame_roundtrip():
    assert unframe(frame(b"a") + frame(b"bc")) == [b"a", b"bc"]


def test_shapes():
    assert get_user_unary(42)["id"] == 42
    assert len(list(list_orders_server_stream(42))) == 3
    assert sum_amounts_client_stream([100, 200]) == {"count": 2, "total_cents": 300}
    assert list(chat_bidi(iter([" x "]))) == ["echo:x"]


def test_deadline():
    import time as _t

    def slow():
        _t.sleep(0.05)
        return 1

    try:
        call_with_deadline(slow, timeout_sec=0.01)
        assert False, "deadline kutilgandi"
    except DeadlineExceeded:
        pass
