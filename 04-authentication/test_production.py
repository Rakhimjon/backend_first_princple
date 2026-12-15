#
#  test_production.py
#  04-authentication
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
fastapi_auth_production.py buzish testlari: JWT kaliti va rol.
Ishga tushirish: python -m pytest -q test_production.py
"""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from fastapi_auth_production import USERS_DB, app, get_settings

GOOD_KEY = "x" * 48


@pytest.fixture(autouse=True)
def clean(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # papkadagi .env aralashmasin
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    get_settings.cache_clear()
    USERS_DB.clear()


def start(monkeypatch, key=GOOD_KEY):
    monkeypatch.setenv("JWT_SECRET_KEY", key)
    get_settings.cache_clear()
    return TestClient(app)


def register_and_login(client, **extra):
    body = {"username": "aziz", "email": "aziz@mail.uz", "password": "secret123", **extra}
    r = client.post("/api/v1/auth/register", json=body)
    token = client.post("/api/v1/auth/login",
                        json={"email": body["email"], "password": body["password"]}).json().get("access_token")
    return r, token


def test_server_refuses_to_start_without_key():
    with pytest.raises(ValidationError, match="jwt_secret_key"):
        with TestClient(app):
            pass


def test_short_key_rejected(monkeypatch):
    with pytest.raises(ValidationError):
        with start(monkeypatch, key="qisqa"):
            pass


def test_login_and_profile_work_with_key(monkeypatch):
    with start(monkeypatch) as client:
        _, token = register_and_login(client)
        r = client.get("/api/v1/users/profile", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200 and r.json()["role"] == "member"


def test_token_signed_with_other_key_is_401(monkeypatch):
    with start(monkeypatch) as client:
        _, token = register_and_login(client)
    # Kalit almashtirildi (rotatsiya): eski kalit bilan imzolangan token endi yaroqsiz
    with start(monkeypatch, key="y" * 48) as client:
        r = client.get("/api/v1/users/profile", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_key_not_leaked_in_responses(monkeypatch):
    with start(monkeypatch) as client:
        r, token = register_and_login(client)
        bad = client.get("/api/v1/users/profile", headers={"Authorization": "Bearer buzuq"})
    assert GOOD_KEY not in r.text + token + bad.text


def test_client_cannot_register_as_admin(monkeypatch):
    with start(monkeypatch) as client:
        r = client.post("/api/v1/auth/register", json={
            "username": "hacker", "email": "h@mail.uz", "password": "secret123", "role": "admin"})
    assert r.status_code == 422


def test_admin_dashboard_403_for_member(monkeypatch):
    with start(monkeypatch) as client:
        _, token = register_and_login(client)
        r = client.get("/api/v1/admin/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 403
