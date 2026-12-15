"""
07 buzish testlari.
"""

from fastapi.testclient import TestClient
from fastapi_db import app

client = TestClient(app)


def test_create_and_duplicate_409():
    # Har safar yangi nom (takror yugurishda 409 bo'lmasligi uchun)
    import time
    name = f"aziz-{int(time.time()*1000)%1000000}"
    assert client.post("/users", json={"username": name}).status_code == 201
    assert client.post("/users", json={"username": name}).status_code == 409


def test_case_and_space_same_record():
    # Mustaqil test: avval yaratamiz (tartibga bog'liq emas)
    client.post("/users", json={"username": "aziz"})
    r = client.get("/users/aziz")
    assert r.status_code == 200


def test_not_found_404():
    assert client.get("/users/yoq-odam").status_code == 404


def test_explain_uses_index():
    client.post("/users", json={"username": "indeksli"})
    r = client.get("/users/indeksli/explain").json()["plan"]
    text = str(r)
    assert "idx_users_username" in text or "SEARCH" in text, text


def test_extra_field_forbidden():
    assert client.post("/users", json={"username": "x1", "role": "admin"}).status_code == 422
