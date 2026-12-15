"""
10 buzish testlari.
"""

from fastapi.testclient import TestClient
from fastapi_search import app

client = TestClient(app)


def test_search_ranks():
    r = client.get("/search", params={"q": "olma"})
    assert r.status_code == 200 and len(r.json()["results"]) >= 1
    # tf yuqori hujjat birinchi
    assert "olma" in r.json()["results"][0]["text"].lower()


def test_case_insensitive():
    a = client.get("/search", params={"q": "OLMA"}).json()
    b = client.get("/search", params={"q": "olma"}).json()
    assert len(a["results"]) == len(b["results"])


def test_empty_q_422():
    assert client.get("/search").status_code == 422
    assert client.get("/search", params={"q": "  "}).status_code == 422


def test_unknown_term_empty():
    assert client.get("/search", params={"q": "zzzzqqqq"}).json()["results"] == []


def test_add_then_search():
    did = client.post("/docs", json={"text": "Tarvuz yozgi meva, backend aloqasi yo'q"}).json()["id"]
    assert did
    r = client.get("/search", params={"q": "tarvuz"}).json()["results"]
    assert any(x["id"] == did for x in r)


def test_short_doc_422():
    assert client.post("/docs", json={"text": "a"}).status_code == 422
