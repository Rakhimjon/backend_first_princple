#
#  test_breaks.py
#  07-api-design-rest
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
07 buzish testlari: REST qoidalari qayerda buziladi?
Ishga tushirish: python -m pytest -q test_breaks.py
"""

import pytest
from fastapi.testclient import TestClient

from fastapi_rest import NotFound, OrganizationRepo, OrganizationService, app, repo

client = TestClient(app)
BASE = "/v1/organizations"


@pytest.fixture(autouse=True)
def clean_db():
    repo.clear()


def create(name, **headers):
    return client.post(BASE, json={"name": name}, headers=headers)


# --- POST ---
def test_create_201_location_and_camel_case():
    r = create("Acme")
    assert r.status_code == 201
    body = r.json()
    assert r.headers["Location"] == f"{BASE}/{body['id']}"
    assert "createdAt" in body and "created_at" not in body  # tashqariga camelCase
    assert body["status"] == "active"  # default ni server qo'ydi


def test_retry_with_idempotency_key_creates_once():
    first = create("Acme", **{"Idempotency-Key": "k-1"})
    second = create("Acme", **{"Idempotency-Key": "k-1"})
    assert first.json()["id"] == second.json()["id"]
    assert second.headers["Idempotent-Replayed"] == "true"
    assert client.get(BASE).json()["total"] == 1


def test_duplicate_name_409_with_error_envelope():
    create("Acme")
    r = create("acme")
    assert r.status_code == 409
    err = r.json()["error"]
    assert err["code"] == "conflict" and err["requestId"] == r.headers["X-Request-ID"]


def test_mass_assignment_status_rejected_422():
    # Mijoz o'zi status qo'ya olmaydi: buning uchun /archive bor
    r = client.post(BASE, json={"name": "Acme", "status": "archived"})
    assert r.status_code == 422
    err = r.json()["error"]
    assert err["code"] == "validation_failed"
    assert err["details"][0]["field"] == "status"


# --- GET ro'yxat ---
def test_pagination_and_page_past_end():
    for n in ("Alfa", "Beta", "Gamma"):
        create(n)
    r = client.get(BASE, params={"limit": 2, "page": 2, "sortBy": "name", "sortOrder": "asc"}).json()
    assert [o["name"] for o in r["data"]] == ["Gamma"]
    assert (r["total"], r["totalPages"]) == (3, 2)
    past = client.get(BASE, params={"limit": 2, "page": 9})
    assert past.status_code == 200 and past.json()["data"] == []


def test_empty_filter_is_200_not_404():
    create("Acme")
    r = client.get(BASE, params={"name": "Zack"})
    assert r.status_code == 200 and r.json()["data"] == []


def test_limit_capped_at_100():
    assert client.get(BASE, params={"limit": 1000}).json()["limit"] == 100


def test_unknown_sort_field_400():
    # sortBy=password: allow-list yo'q bo'lsa, maxfiy maydon bo'yicha tartiblash ochiladi
    r = client.get(BASE, params={"sortBy": "password"})
    assert r.status_code == 400 and r.json()["error"]["code"] == "invalid_request"


# --- GET bitta ---
def test_missing_id_404_envelope():
    r = client.get(f"{BASE}/org_yoq")
    assert r.status_code == 404 and r.json()["error"]["code"] == "not_found"


def test_unknown_route_404_same_envelope():
    r = client.get("/v1/yoq-resurs")
    assert r.status_code == 404 and "error" in r.json()


def test_if_none_match_304():
    org = create("Acme")
    r = client.get(org.headers["Location"], headers={"If-None-Match": org.headers["ETag"]})
    assert r.status_code == 304 and r.content == b""


# --- PATCH ---
def test_patch_changes_only_sent_fields():
    org = create("Acme").json()
    client.post(f"{BASE}/{org['id']}/archive")
    r = client.patch(f"{BASE}/{org['id']}", json={"name": "Acme Group"})
    assert r.status_code == 200
    assert r.json()["name"] == "Acme Group" and r.json()["status"] == "archived"


def test_stale_if_match_412():
    org = create("Acme")
    url, old_etag = org.headers["Location"], org.headers["ETag"]
    assert client.patch(url, json={"name": "Birinchi"}, headers={"If-Match": old_etag}).status_code == 200
    r = client.patch(url, json={"name": "Ikkinchi"}, headers={"If-Match": old_etag})
    assert r.status_code == 412
    assert client.get(url).json()["name"] == "Birinchi"  # birinchi o'zgarish yo'qolmadi


# --- DELETE va custom action ---
def test_delete_is_idempotent_204_then_404():
    url = create("Acme").headers["Location"]
    assert client.delete(url).status_code == 204
    assert client.delete(url).status_code == 404


def test_archive_200_then_409():
    url = create("Acme").headers["Location"]
    first = client.post(f"{url}/archive")
    assert first.status_code == 200 and first.json()["status"] == "archived"
    assert client.post(f"{url}/archive").status_code == 409


# --- Qatlam: Service HTTP siz ishlaydi ---
def test_service_works_without_http():
    service = OrganizationService(OrganizationRepo())
    with pytest.raises(NotFound):
        service.get("org_yoq")
