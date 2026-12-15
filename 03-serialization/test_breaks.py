"""
Topic 03: Buzish testlari — serializatsiya qayerda o'ladi?
Ishga tushirish: python -m pytest test_breaks.py -v  (yoki python test_breaks.py)
"""

from fastapi.testclient import TestClient
from fastapi_serialization import app

client = TestClient(app)


def test_str_id_rejected_422():
    # JSON jim qabul qilgan narsani production rad etishi shart
    r = client.post("/users", json={"id": "300", "name": "Aziz"})
    assert r.status_code == 422, r.text


def test_float_money_rejected():
    r = client.post("/users", json={"id": 1, "name": "Aziz", "balance_cents": 19.99})
    assert r.status_code == 422


def test_missing_name_rejected():
    r = client.post("/users", json={"id": 1})
    assert r.status_code == 422


def test_negative_id_rejected():
    r = client.post("/users", json={"id": -5, "name": "x"})
    assert r.status_code == 422


def test_ok():
    r = client.post("/users", json={"id": 300, "name": "Aziz", "balance_cents": 1999})
    assert r.status_code == 201 and r.json()["balance_cents"] == 1999


def test_pickle_warning():
    # Eng xavfli xato: pickle.loads(klient_bayti) = RCE. Hech qachon qilma.
    # Bu test hujjat sifatida: pickle API da yo'qligini eslatadi.
    import fastapi_serialization as m
    import inspect
    assert "pickle" not in inspect.getsource(m)
