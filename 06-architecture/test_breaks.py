"""
06 buzish testlari: qatlam + middleware.
"""

from fastapi.testclient import TestClient
from fastapi_architecture import app, repo, service

client = TestClient(app)
repo._db.clear()
repo._seq = 0


def test_create_201_and_request_id():
    r = client.post("/users", json={"username": "aziz", "email": "aziz@mail.com"})
    assert r.status_code == 201
    assert "X-Request-ID" in r.headers  # middleware iz qoldirdi
    assert "X-Process-Time-ms" in r.headers


def test_duplicate_409_not_500():
    client.post("/users", json={"username": "vali", "email": "v@mail.com"})
    r = client.post("/users", json={"username": "vali", "email": "v2@mail.com"})
    assert r.status_code == 409


def test_not_found_404():
    assert client.get("/users/yoq-odam").status_code == 404


def test_bad_email_422_at_door():
    assert client.post("/users", json={"username": "aziz2", "email": "xato"}).status_code == 422


def test_role_injection_blocked():
    r = client.post("/users", json={"username": "x3", "email": "x@mail.com", "role": "admin"})
    assert r.status_code == 422


def test_service_without_http():
    # Eng muhim: service ni HTTP siz chaqiramiz. Qatlam ajralgan bo'lsa o'tadi.
    from fastapi_architecture import UserRepo, UserService
    r2 = UserRepo()
    s2 = UserService(r2)
    u, e = s2.register("Bek", "b@mail.com")
    assert u and e is None
    u2, e2 = s2.register("bek", "b2@mail.com")
    assert e2 == "exists"  # katta-kichik farqsiz dublikat ushlandi
