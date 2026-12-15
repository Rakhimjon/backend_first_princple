"""
04 buzish testlari: hujumchi ko'zi bilan.
Ishga tushirish: venv python -c bilan (pytest shart emas).
"""

from fastapi.testclient import TestClient
from fastapi_auth import USERS, app
from raw_auth import create_jwt

client = TestClient(app)
USERS.clear()
client.post("/register", json={"username": "aziz", "password": "salom12345"})
tok = client.post("/login", json={"username": "aziz", "password": "salom12345"}).json()["access_token"]
H = {"Authorization": f"Bearer {tok}"}


def test_login_ok_me():
    r = client.get("/me", headers=H)
    assert r.status_code == 200 and r.json()["role"] == "user"


def test_wrong_password_401_no_hint():
    r = client.post("/login", json={"username": "aziz", "password": "xato-parol"})
    assert r.status_code == 401 and "login yoki parol" in r.text  # qaysi biri sir


def test_no_token_401():
    assert client.get("/me").status_code == 401


def test_tampered_401():
    bad = tok[:-4] + "xxxx"
    assert client.get("/me", headers={"Authorization": f"Bearer {bad}"}).status_code == 401


def test_expired_401():
    old = create_jwt(1, "user", ttl_sec=-10)
    assert client.get("/me", headers={"Authorization": f"Bearer {old}"}).status_code == 401


def test_user_cannot_delete_403():
    assert client.delete("/users/1", headers=H).status_code == 403  # user admin emas


def test_admin_can_delete():
    admin_tok = create_jwt(999, "admin")
    r = client.delete("/users/1", headers={"Authorization": f"Bearer {admin_tok}"})
    assert r.status_code == 200


def test_register_admin_forbidden():
    r = client.post("/register", json={"username": "hacker", "password": "salom12345", "role": "admin"})
    assert r.status_code == 403  # o'zi admin bo'la olmaydi
