#
#  raw_config.py
#  14-configuration
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
14 xom: konfiguratsiyani faqat standart kutubxona bilan yuklash.
Kutubxona yo'q: .env ni o'zimiz o'qiymiz, tipni o'zimiz tekshiramiz.

Ishga tushirish: python raw_config.py
Har bo'lim oxirida assert bor: qoida buzilsa skript yiqiladi.
"""

import os
import tempfile
from urllib.parse import quote


# ---------------------------------------------------------------------------
# 1. .env fayl = oddiy matn. "KALIT=qiymat" qatorlari.
# ---------------------------------------------------------------------------
def parse_env_file(path):
    values = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


# ---------------------------------------------------------------------------
# 2. Ustunlik tartibi (pastdagi yuqoridagini bosadi):
#    kod default < muhitga qarab default < .env fayl < haqiqiy env var
# ---------------------------------------------------------------------------
DEFAULTS = {"PORT": "8080", "LOG_LEVEL": "info", "APP_ENV": "development", "DB_PORT": "5432"}

# Muhitga qarab farq qiladigan default. Kod bir xil, faqat qiymat o'zgaradi.
PER_ENV_DEFAULTS = {
    "development": {"DB_POOL_SIZE": "10", "LOG_LEVEL": "debug"},
    "staging": {"DB_POOL_SIZE": "2"},      # pul tejash
    "production": {"DB_POOL_SIZE": "50"},
}

REQUIRED = ["DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME", "STRIPE_API_KEY"]
SECRETS = {"DB_PASSWORD", "STRIPE_API_KEY"}


def merge_sources(env_file_values, real_env):
    app_env = real_env.get("APP_ENV") or env_file_values.get("APP_ENV") or DEFAULTS["APP_ENV"]
    merged = {}
    merged.update(DEFAULTS)
    merged.update(PER_ENV_DEFAULTS.get(app_env, {}))
    merged.update(env_file_values)
    merged.update({k: v for k, v in real_env.items() if k in DEFAULTS or k in REQUIRED
                   or k in ("DB_POOL_SIZE", "NEW_CHECKOUT")})
    return merged


# ---------------------------------------------------------------------------
# 3. Tekshirish: HAMMA xatoni yig'ib, bir martada aytamiz. Jim default YO'Q.
# ---------------------------------------------------------------------------
class ConfigError(Exception):
    pass


def to_int(raw, name, errors, low, high):
    try:
        value = int(raw)
    except (TypeError, ValueError):
        errors.append(f"{name}: butun son bo'lishi kerak, '{raw}' keldi")
        return None
    if not low <= value <= high:
        errors.append(f"{name}: {low}..{high} oralig'ida bo'lishi kerak, {value} keldi")
    return value


def load_config(env_file_values, real_env):
    raw = merge_sources(env_file_values, real_env)
    errors = []

    missing = [k for k in REQUIRED if not raw.get(k)]
    errors += [f"{k}: majburiy, lekin berilmagan" for k in missing]

    config = {
        "port": to_int(raw["PORT"], "PORT", errors, 1, 65535),
        "db_port": to_int(raw["DB_PORT"], "DB_PORT", errors, 1, 65535),
        "db_pool_size": to_int(raw.get("DB_POOL_SIZE", "10"), "DB_POOL_SIZE", errors, 1, 500),
        "app_env": raw["APP_ENV"],
        "log_level": raw["LOG_LEVEL"],
        "new_checkout": raw.get("NEW_CHECKOUT", "false").lower() in ("1", "true", "yes"),
    }
    if config["app_env"] not in PER_ENV_DEFAULTS:
        errors.append(f"APP_ENV: {list(PER_ENV_DEFAULTS)} dan biri bo'lishi kerak")
    if config["app_env"] == "production" and config["log_level"] == "debug":
        errors.append("LOG_LEVEL: production'da debug taqiqlangan (sirlar logga tushadi)")

    if errors:
        raise ConfigError("Konfiguratsiya xato, server ishga tushmaydi:\n  - " + "\n  - ".join(errors))

    config.update({k.lower(): raw[k] for k in REQUIRED})
    return config


def database_url(cfg):
    # Parolda @ : / bo'lsa URL buziladi. quote() ularni %40 %3A %2F qiladi.
    return (f"postgresql://{quote(cfg['db_user'], safe='')}:{quote(cfg['db_password'], safe='')}"
            f"@{cfg['db_host']}:{cfg['db_port']}/{cfg['db_name']}")


def safe_view(cfg):
    """Logga yoki /health ga chiqarish uchun: sirlar yashiriladi."""
    return {k: ("***" if k.upper() in SECRETS else v) for k, v in cfg.items()}


# ---------------------------------------------------------------------------
# Namoyish
# ---------------------------------------------------------------------------
GOOD_ENV = {"DB_HOST": "localhost", "DB_USER": "app", "DB_PASSWORD": "p@ss:w/rd",
            "DB_NAME": "shop", "STRIPE_API_KEY": "sk_test_123"}


def demo_env_file():
    print("\n1) .env faylni qo'lda o'qish")
    with tempfile.NamedTemporaryFile("w", suffix=".env", delete=False) as f:
        f.write("# izoh\nDB_HOST=db.local\nDB_NAME='shop'\n\nPORT = 9000\n")
    values = parse_env_file(f.name)
    os.unlink(f.name)
    print(f"   {values}")
    assert values == {"DB_HOST": "db.local", "DB_NAME": "shop", "PORT": "9000"}


def demo_precedence():
    print("\n2) Ustunlik: haqiqiy env var .env fayldan kuchli")
    cfg = load_config({**GOOD_ENV, "PORT": "9000"}, {"PORT": "7000"})
    print(f"   .env PORT=9000, env PORT=7000 -> {cfg['port']}")
    assert cfg["port"] == 7000


def demo_per_env():
    print("\n3) Bir xil kod, har xil muhit")
    for env in ("development", "staging", "production"):
        cfg = load_config(GOOD_ENV, {"APP_ENV": env})
        print(f"   {env:12} pool={cfg['db_pool_size']:3} log={cfg['log_level']}")
    assert load_config(GOOD_ENV, {"APP_ENV": "production"})["db_pool_size"] == 50


def demo_fail_fast():
    print("\n4) Xato konfiguratsiya: jim default emas, darhol to'xtash")
    try:
        load_config({"DB_HOST": "localhost"}, {"DB_POOL_SIZE": "o'n", "APP_ENV": "production",
                                               "LOG_LEVEL": "debug"})
    except ConfigError as e:
        print("   " + str(e).replace("\n", "\n   "))
        assert "DB_POOL_SIZE" in str(e) and "DB_USER" in str(e) and "debug" in str(e)
    else:
        raise AssertionError("ConfigError kutilgan edi")


def demo_secrets():
    print("\n5) Sirlar: URL ga xavfsiz qo'yish va logda yashirish")
    cfg = load_config(GOOD_ENV, {})
    url = database_url(cfg)
    print(f"   URL: {url}")
    print(f"   log: {safe_view(cfg)['db_password']}, {safe_view(cfg)['stripe_api_key']}")
    assert "p%40ss%3Aw%2Frd" in url
    assert "p@ss" not in str(safe_view(cfg))


if __name__ == "__main__":
    demo_env_file()
    demo_precedence()
    demo_per_env()
    demo_fail_fast()
    demo_secrets()
    print("\nHamma qoida tasdiqlandi.")
