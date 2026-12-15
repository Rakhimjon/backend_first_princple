#
#  test_breaks.py
#  14-configuration
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
14 buzish testlari: konfiguratsiya qayerda buziladi?
Ishga tushirish: python -m pytest -q test_breaks.py
"""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from fastapi_config import Settings, app, get_settings

REQUIRED = {"db_host": "localhost", "db_user": "app", "db_password": "p@ss:w/rd",
            "db_name": "shop", "stripe_api_key": "sk_test_123"}


@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    # Kompyuterdagi env var va papkadagi .env testga aralashmasin
    monkeypatch.chdir(tmp_path)
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    get_settings.cache_clear()


def make(**overrides):
    return Settings(_env_file=None, **{**REQUIRED, **overrides})


def test_missing_required_lists_all_at_once():
    with pytest.raises(ValidationError) as e:
        Settings(_env_file=None)
    missing = {err["loc"][0] for err in e.value.errors()}
    assert missing == set(REQUIRED)  # birinchisida to'xtamaydi, hammasini aytadi


def test_bad_int_fails_not_silent_default():
    with pytest.raises(ValidationError):
        make(db_pool_size="o'n")


def test_pool_size_per_environment():
    assert make(app_env="development").db_pool_size == 10
    assert make(app_env="staging").db_pool_size == 2
    assert make(app_env="production").db_pool_size == 50
    assert make(app_env="production", db_pool_size=20).db_pool_size == 20  # aniq berilgani ustun


def test_unknown_environment_rejected():
    with pytest.raises(ValidationError):
        make(app_env="prod")


def test_production_debug_log_rejected():
    with pytest.raises(ValidationError, match="debug"):
        make(app_env="production", log_level="debug")


def test_env_var_beats_env_file(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("PORT=9000\n" + "".join(f"{k.upper()}={v}\n" for k, v in REQUIRED.items()))
    monkeypatch.setenv("PORT", "7000")
    s = Settings(_env_file=env_file)
    assert s.port == 7000 and s.db_host == "localhost"  # qolganini .env berdi


def test_secrets_hidden_in_repr_and_json():
    s = make()
    assert "p@ss" not in repr(s) and "sk_test_123" not in repr(s)
    assert "sk_test_123" not in s.model_dump_json()


def test_database_url_escapes_password():
    assert make().database_url == "postgresql://app:p%40ss%3Aw%2Frd@localhost:5432/shop"


def test_flag_accepts_common_true_values():
    # Saytdagi Zod misoli faqat "true"/"false" qabul qiladi. Pydantic "1", "yes", "on" ni ham.
    for raw in ("1", "true", "yes", "on"):
        assert make(new_checkout_enabled=raw).new_checkout_enabled is True


def test_app_refuses_to_start_without_config():
    with pytest.raises(ValidationError):
        with TestClient(app):
            pass


def set_env(monkeypatch, **values):
    for key, value in {**REQUIRED, **values}.items():
        monkeypatch.setenv(key.upper(), str(value))
    get_settings.cache_clear()


def test_feature_flag_switches_flow_without_code_change(monkeypatch):
    for flag, flow in (("false", "old"), ("true", "new")):
        set_env(monkeypatch, new_checkout_enabled=flag)
        with TestClient(app) as client:
            assert client.get("/v1/checkout").json() == {"flow": flow}


def test_health_shows_env_not_secrets(monkeypatch):
    set_env(monkeypatch, app_env="staging")
    with TestClient(app) as client:
        body = client.get("/healthz").text
    assert "staging" in body and "sk_test" not in body
