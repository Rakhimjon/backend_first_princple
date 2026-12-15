#
#  fastapi_config.py
#  14-configuration
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
14 production: pydantic-settings bilan tipli, tekshiriladigan konfiguratsiya.

Qoidalar:
- Konfiguratsiya bitta joyda (Settings). Kodning boshqa joyida os.environ YO'Q.
- Server ishga tushishdan OLDIN tekshiriladi (lifespan). Xato bo'lsa port ochilmaydi.
- Sirlar SecretStr: repr, log, JSON da ko'rinmaydi.
- Endpointlar Settings ni Depends orqali oladi: testda oson almashtiriladi.

Ustunlik (pydantic-settings): init argument > env var > .env fayl > default.
Ishga tushirish: cp .env.example .env && uvicorn fastapi_config:app --reload
"""

from contextlib import asynccontextmanager
from enum import Enum
from functools import lru_cache
from typing import Literal, Optional
from urllib.parse import quote

from fastapi import Depends, FastAPI
from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    development = "development"
    staging = "staging"
    production = "production"


# Kod bir xil, muhitga qarab faqat qiymat o'zgaradi.
POOL_SIZE_BY_ENV = {Environment.development: 10, Environment.staging: 2, Environment.production: 50}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: Environment = Environment.development
    port: int = Field(8080, ge=1, le=65535)
    log_level: Literal["debug", "info", "warning", "error"] = "info"

    db_host: str
    db_port: int = Field(5432, ge=1, le=65535)
    db_user: str
    db_password: SecretStr
    db_name: str
    db_pool_size: Optional[int] = Field(None, ge=1, le=500)  # berilmasa muhitdan olinadi

    stripe_api_key: SecretStr
    new_checkout_enabled: bool = False  # feature flag

    @model_validator(mode="after")
    def apply_environment_rules(self):
        if self.db_pool_size is None:
            self.db_pool_size = POOL_SIZE_BY_ENV[self.app_env]
        if self.app_env is Environment.production and self.log_level == "debug":
            raise ValueError("production'da LOG_LEVEL=debug taqiqlangan: sirlar logga tushadi")
        return self

    @property
    def database_url(self) -> str:
        # Parolda @ : / bo'lsa URL buziladi. quote() ularni kodlaydi.
        user = quote(self.db_user, safe="")
        password = quote(self.db_password.get_secret_value(), safe="")
        return f"postgresql://{user}:{password}@{self.db_host}:{self.db_port}/{self.db_name}"


@lru_cache
def get_settings() -> Settings:
    """Bir marta o'qiladi, keyin keshdan. Xato bo'lsa ValidationError."""
    return Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings()  # fail fast: noto'g'ri konfiguratsiya bilan server ishga tushmaydi
    yield


app = FastAPI(title="14-config-production", lifespan=lifespan)


@app.get("/healthz")
def health(settings: Settings = Depends(get_settings)):
    return {"status": "ok", "env": settings.app_env}


@app.get("/v1/checkout")
def checkout(settings: Settings = Depends(get_settings)):
    # Feature flag: kod ikkala yo'lni ham biladi, qaysi biri ishlashini konfiguratsiya hal qiladi.
    return {"flow": "new" if settings.new_checkout_enabled else "old"}
