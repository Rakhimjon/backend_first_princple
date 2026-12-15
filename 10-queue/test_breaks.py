"""
09 buzish testlari.
"""

import time
from fastapi.testclient import TestClient
from fastapi_queue import app

client = TestClient(app)


def wait_done(tid, timeout=5.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = client.get(f"/tasks/{tid}").json()
        if r["status"] in ("done", "failed"):
            return r
        time.sleep(0.05)
    raise AssertionError(f"kutish tugadi: {tid}")


def test_enqueue_202_and_done():
    r = client.post("/tasks", json={"payload": "osh"})
    assert r.status_code == 202
    final = wait_done(r.json()["task_id"])
    assert final["status"] == "done" and final["result"] == "pishdi:osh"


def test_idempotency_key_one_job():
    h = {"Idempotency-Key": "kalit-12345"}
    r1 = client.post("/tasks", json={"payload": "a"}, headers=h)
    r2 = client.post("/tasks", json={"payload": "a"}, headers=h)
    assert r1.json()["task_id"] == r2.json()["task_id"] and r2.json()["deduplicated"] is True


def test_retry_then_done():
    r = client.post("/tasks", json={"payload": "mastava", "fail_times": 2})
    final = wait_done(r.json()["task_id"])
    assert final["status"] == "done" and final["attempts"] == 3


def test_poison_failed_not_stuck():
    r = client.post("/tasks", json={"payload": "kuygan", "fail_times": 5})
    final = wait_done(r.json()["task_id"])
    assert final["status"] == "failed"  # lenta to'xtamadi, keyingi ishlar yuradi
    r2 = client.post("/tasks", json={"payload": "keyingi"})
    assert wait_done(r2.json()["task_id"])["status"] == "done"


def test_empty_payload_422():
    assert client.post("/tasks", json={"payload": ""}).status_code == 422


def test_unknown_404():
    assert client.get("/tasks/yoq-id").status_code == 404
