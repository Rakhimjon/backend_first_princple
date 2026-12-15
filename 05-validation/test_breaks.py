"""
05 buzish testlari.
"""

from fastapi.testclient import TestClient
from fastapi_validation import app

client = TestClient(app)
OK = {"username": "aziz", "email": "aziz@mail.com", "password": "salom12345"}


def test_ok_201_no_password_leak():
    r = client.post("/users", json=OK)
    assert r.status_code == 201
    assert "password" not in r.json()  # parol qaytmasligi shart
    assert r.json()["email"] == "aziz@mail.com"


def test_email_lowercased():
    r = client.post("/users", json={**OK, "email": "AZIZ@Mail.COM"})
    assert r.status_code == 201 and r.json()["email"] == "aziz@mail.com"


def test_missing_field_422():
    assert client.post("/users", json={"username": "aziz"}).status_code == 422


def test_short_password_422():
    assert client.post("/users", json={**OK, "password": "qisqa"}).status_code == 422


def test_bad_email_422():
    assert client.post("/users", json={**OK, "email": "not-email"}).status_code == 422


def test_int_username_422_strict():
    # 03-dars takrori: lax bo'lsa 123 -> "123" bo'lib yutiladi. Strict yutmaydi.
    assert client.post("/users", json={**OK, "username": 123}).status_code == 422


def test_role_injection_forbidden():
    # mass-assignment: mijoz o'ziga admin bera olmaydi
    r = client.post("/users", json={**OK, "role": "admin"})
    assert r.status_code == 422


def test_age_boundary():
    assert client.post("/users", json={**OK, "age": 200}).status_code == 422
    assert client.post("/users", json={**OK, "age": 25}).status_code == 201
