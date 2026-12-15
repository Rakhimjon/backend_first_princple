"""
11 buzish testlari — sekin va aniq.
"""

from fastapi.testclient import TestClient

# TestClient handler xatoni ko'tarmasligi uchun raise_server_exceptions=False
from fastapi_errors import DOWNSTREAM_OK, app, cb

client = TestClient(app, raise_server_exceptions=False)
DOWNSTREAM_OK["db"] = True
cb.fails = 0
cb.opened_at = 0.0


def test_live_ok():
    assert client.get("/health/live").status_code == 200


def test_deep_ok_then_degraded():
    assert client.get("/health/deep").status_code == 200
    DOWNSTREAM_OK["db"] = False
    r = client.get("/health/deep")
    assert r.status_code == 503 and r.json()["checks"]["db"] == "down"
    DOWNSTREAM_OK["db"] = True  # qaytaramiz


def test_fragile_503_fast_when_down():
    DOWNSTREAM_OK["db"] = False
    cb.fails = 0
    cb.opened_at = 0.0
    r = client.get("/fragile")
    assert r.status_code == 503
    DOWNSTREAM_OK["db"] = True
    cb.fails = 0
    cb.opened_at = 0.0


def test_500_hides_internals():
    r = client.get("/boom")
    assert r.status_code == 500
    assert "kutilmagan" not in r.text  # sir chiqmadi
    assert r.json()["detail"] == "ichki xato"


def test_raw_retry_classes():
    from raw_errors import PermanentError, TransientError, call_with_retry
    c = {"n": 0}

    def perm():
        c["n"] += 1
        raise PermanentError("422")

    try:
        call_with_retry(perm)
    except PermanentError:
        pass
    assert c["n"] == 1  # permanent qayta urinilmaydi
