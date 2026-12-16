#
#  test_breaks.py
#  17-backend-security
#
#  Created by Rakhim Abdullayev on 16.12.2026.
#
"""
17 buzish testlari: hujumchi nima yuboradi va server nima qaytaradi.
Ishga tushirish: python -m pytest -q test_breaks.py
"""

import os
import statistics
import time

os.environ["BCRYPT_ROUNDS"] = "8"  # ~15 ms: timing testi uchun yetarli, umumiy test tez

import pytest
from fastapi.testclient import TestClient

from fastapi_security import SECURITY_HEADERS, create_app

ALICE = {"email": "alice@x.uz", "password": "alice-pass-1"}


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def client(clock):
    # https: Secure cookie faqat HTTPS'da qaytarib yuboriladi
    return TestClient(create_app(clock), base_url="https://testserver")


def login(client, email, password="wrong-password", **headers):
    return client.post("/v1/login", json={"email": email, "password": password}, headers=headers)


def as_user(client, creds):
    assert login(client, **creds).status_code == 200
    return client


# --- Injection -----------------------------------------------------------------
def test_sql_injection_payload_is_just_a_wrong_email(client):
    response = login(client, "'OR'1'='1'--@x.uz")
    assert response.status_code == 401


# --- Login javobi hech narsani oshkor qilmaydi -----------------------------------
def test_unknown_email_and_wrong_password_look_identical(client):
    known, unknown = login(client, "alice@x.uz"), login(client, "nobody@x.uz")
    assert (known.status_code, known.json()) == (unknown.status_code, unknown.json()) == (401, {"detail": "invalid email or password"})


def test_unknown_email_takes_as_long_as_wrong_password(client):
    def median_ms(email):
        samples = []
        for _ in range(4):  # 4 + 4 = 8 urinish: IP limiti (10) va bloklash (5) ga yetmaydi
            start = time.perf_counter()
            login(client, email)
            samples.append(time.perf_counter() - start)
        return statistics.median(samples)

    known, unknown = median_ms("alice@x.uz"), median_ms("nobody@x.uz")
    # dummy hash bo'lmasa, unknown ~1 ms, known ~15 ms bo'lardi
    assert unknown > known * 0.5, (known, unknown)


# --- Rate limiting ---------------------------------------------------------------
def test_lockout_blocks_even_correct_password_then_expires(client, clock):
    for _ in range(5):
        assert login(client, "alice@x.uz").status_code == 401
    blocked = login(client, **ALICE)
    assert blocked.status_code == 429 and int(blocked.headers["Retry-After"]) > 0

    clock.now += 15 * 60 + 1  # oyna o'tdi (IP bucket ham to'ldi)
    assert login(client, **ALICE).status_code == 200


def test_lockout_counts_unknown_emails_too(client):
    # Aks holda "5 xatodan keyin 429 bo'ldimi?" savoli email borligini aytib qo'yardi
    codes = [login(client, "nobody@x.uz").status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]


def test_ip_limit_not_bypassed_by_x_forwarded_for(client):
    # Password spray: har urinishda boshqa email (akkaunt bloki ishlamaydi) va soxta IP header
    codes = [login(client, f"user{i}@x.uz", **{"X-Forwarded-For": f"10.0.0.{i}"}).status_code
             for i in range(11)]
    assert codes == [401] * 10 + [429]


# --- Sessiya va cookie -----------------------------------------------------------
def test_session_cookie_flags(client):
    cookie = login(client, **ALICE).headers["set-cookie"]
    for flag in ("HttpOnly", "Secure", "SameSite=strict", "Max-Age=604800", "Path=/"):
        assert flag in cookie
    session_id = cookie.split(";")[0].split("=", 1)[1]
    assert len(session_id) >= 43  # 32 bayt base64 = 43 belgi


def test_secure_cookie_is_not_sent_over_plain_http(clock):
    http_client = TestClient(create_app(clock), base_url="http://testserver")
    assert login(http_client, **ALICE).status_code == 200
    assert http_client.get("/v1/me").status_code == 401  # brauzer cookie'ni HTTP'da yubormadi


def test_logout_revokes_session_immediately(client):
    as_user(client, ALICE)
    stolen = client.cookies.get("session")
    assert client.post("/v1/logout").status_code == 204
    # Hujumchi eski sessiya ID'sini qayta ishlatadi
    client.cookies.set("session", stolen)
    assert client.get("/v1/me").status_code == 401


# --- Avtorizatsiya ---------------------------------------------------------------
def test_bola_other_users_invoice_is_404_like_missing_one(client):
    as_user(client, ALICE)
    assert client.get("/v1/invoices/10").json() == {"id": 10, "amount": 500}
    other, missing = client.get("/v1/invoices/11"), client.get("/v1/invoices/999")
    assert (other.status_code, other.json()) == (missing.status_code, missing.json()) == (404, {"detail": "not found"})


def test_bfla_admin_route_requires_admin_role(client):
    assert client.get("/v1/admin/users").status_code == 401
    as_user(client, ALICE)
    assert client.get("/v1/admin/users").status_code == 403
    as_user(client, {"email": "admin@x.uz", "password": "admin-pass-1"})
    response = client.get("/v1/admin/users")
    assert response.status_code == 200
    assert all("password_hash" not in u for u in response.json())


# --- Kirish va header'lar --------------------------------------------------------
def test_password_over_72_bytes_is_422_not_500(client):
    password = "ш" * 40  # 40 belgi, lekin 80 bayt
    assert len(password) < 72 < len(password.encode())
    assert login(client, "alice@x.uz", password).status_code == 422


@pytest.mark.parametrize("path", ["/v1/me", "/v1/invoices/10", "/nowhere"])
def test_security_headers_on_error_responses_too(client, path):
    response = client.get(path)
    for name, value in SECURITY_HEADERS.items():
        assert response.headers[name] == value
