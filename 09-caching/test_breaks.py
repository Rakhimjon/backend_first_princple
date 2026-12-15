"""
08 buzish testlari.
"""

from fastapi.testclient import TestClient
from fastapi_caching import CACHE, app

client = TestClient(app)
CACHE.clear()


def test_miss_then_hit():
    r1 = client.get("/products/42")
    assert r1.status_code == 200 and r1.headers["X-Cache"] == "MISS"
    r2 = client.get("/products/42")
    assert r2.headers["X-Cache"] == "HIT"


def test_404():
    assert client.get("/products/9999").status_code == 404


def test_write_invalidates():
    client.get("/products/42")  # keshga tushsin
    client.put("/products/42", json={"price_cents": 111})
    r = client.get("/products/42")
    assert r.json()["price_cents"] == 111  # eski 199900 emas
    client.put("/products/42", json={"price_cents": 199900})  # qaytaramiz


def test_negative_price_allowed_doc():
    # Hujjat-test: hozir manfiy narx o'tadi. Prod da ge=0 qo'yish kerak.
    # Ataylab qoldirildi — keyingi darsda DTO qattiqlashadi.
    r = client.put("/products/42", json={"price_cents": -5})
    assert r.status_code == 200
    client.put("/products/42", json={"price_cents": 199900})
