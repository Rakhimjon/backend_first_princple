#
#  fastapi_observability.py
#  15-observability
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
15 production: JSON log + request_id/trace_id + Prometheus metrika.

- Log: stdlib logging + JSON formatter. Har qatorda request_id va trace_id bor.
- Kontekst: contextvars. Service logga yozganda request_id ni qo'lda uzatmaydi.
- Trace: W3C traceparent qabul qilinadi va keyingi servisga uzatiladi.
- Metrika: prometheus_client. Label'da xom path emas, route shabloni.
- Qatlamlar: Service biznes hodisani logga yozadi, HTTP haqida bilmaydi.

Ishga tushirish: uvicorn fastapi_observability:app
Metrika: http://127.0.0.1:8000/metrics
"""

import json
import logging
import os
import re
import secrets
import time
import traceback
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Dict, Optional

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest
from pydantic import BaseModel, ConfigDict, Field

SERVICE = "orders-api"
ENVIRONMENT = os.getenv("APP_ENV", "development")
SENSITIVE = {"password", "token", "authorization", "card_number", "secret", "cookie"}

request_id_var: ContextVar[str] = ContextVar("request_id", default="-")
trace_id_var: ContextVar[str] = ContextVar("trace_id", default="-")
span_id_var: ContextVar[str] = ContextVar("span_id", default="-")


# =============================================================================
# Log: JSON formatter
# =============================================================================
def redact(value):
    if isinstance(value, dict):
        return {k: "***" if k.lower() in SENSITIVE else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "message": record.getMessage(),
            "service": SERVICE,
            "environment": ENVIRONMENT,
            "request_id": request_id_var.get(),
            "trace_id": trace_id_var.get(),
            "span_id": span_id_var.get(),
            **redact(getattr(record, "fields", {})),
        }
        if record.exc_info:
            entry["stack"] = "".join(traceback.format_exception(*record.exc_info))
        return json.dumps(entry, ensure_ascii=False, default=str)


def setup_logging() -> logging.Logger:
    logger = logging.getLogger(SERVICE)
    default_level = "INFO" if ENVIRONMENT == "production" else "DEBUG"
    logger.setLevel(os.getenv("LOG_LEVEL", default_level).upper())
    if not logger.handlers:
        handler = logging.StreamHandler()  # stdout: konteynerda log yig'uvchi shu yerdan oladi
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    logger.propagate = False
    return logger


log = setup_logging()


def log_event(level: int, message: str, **fields) -> None:
    """Maydonlar alohida JSON kalit bo'lib tushadi, matn ichiga yopishtirilmaydi."""
    log.log(level, message, extra={"fields": fields})


# =============================================================================
# Metrika. O'z registry: testda qayta import qilinganda dublikat bo'lmaydi.
# =============================================================================
registry = CollectorRegistry()
REQUESTS = Counter("http_requests_total", "HTTP so'rovlar soni",
                   ["method", "route", "status"], registry=registry)
LATENCY = Histogram("http_request_duration_seconds", "HTTP so'rov davomiyligi",
                    ["method", "route"], registry=registry,
                    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5))
ORDERS_CREATED = Counter("orders_created_total", "Yaratilgan buyurtmalar", registry=registry)


# =============================================================================
# Repository + Service
# =============================================================================
class NotFound(Exception):
    pass


class OrderRepo:
    def __init__(self):
        self.rows: Dict[str, dict] = {}

    def add(self, row: dict) -> dict:
        self.rows[row["id"]] = row
        return row

    def get(self, order_id: str) -> Optional[dict]:
        return self.rows.get(order_id)


class OrderService:
    def __init__(self, repo: OrderRepo):
        self.repo = repo

    def create(self, product_id: str, quantity: int, card_number: str) -> dict:
        order = self.repo.add({"id": "ord_" + uuid.uuid4().hex[:8], "product_id": product_id,
                               "quantity": quantity, "status": "pending"})
        # Biznes hodisa: kim, nima, qancha. Karta raqami logga tushmaydi.
        log_event(logging.INFO, "order_created", order_id=order["id"], product_id=product_id,
                  quantity=quantity, card_number=card_number)
        ORDERS_CREATED.inc()
        return order

    def get(self, order_id: str) -> dict:
        order = self.repo.get(order_id)
        if not order:
            log_event(logging.DEBUG, "order_lookup_miss", order_id=order_id)
            raise NotFound(order_id)
        return order


repo = OrderRepo()
service = OrderService(repo)
app = FastAPI(title="15-observability-production")


# =============================================================================
# Middleware: request_id, trace, kirish/chiqish logi, metrika
# =============================================================================
TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")


@app.middleware("http")
async def observe(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or "req_" + uuid.uuid4().hex[:12]
    match = TRACEPARENT.match(request.headers.get("traceparent", ""))
    trace_id = match.group(1) if match and match.group(1) != "0" * 32 else secrets.token_hex(16)
    span_id = secrets.token_hex(8)  # bu servisning o'z span'i
    tokens = [request_id_var.set(request_id), trace_id_var.set(trace_id), span_id_var.set(span_id)]

    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception as exc:
        # Shu yerda ushlaymiz: request_id hali kontekstda. Exception handler middleware'dan
        # tashqarida ishlaydi va u yerda request_id allaqachon yo'q bo'ladi.
        log.error("unhandled_exception", exc_info=exc, extra={"fields": {"error": type(exc).__name__}})
        response = JSONResponse(status_code=500, content={"error": {
            "code": "internal_error", "message": "Ichki xato", "requestId": request_id}})
    finally:
        duration = time.perf_counter() - start
        route = getattr(request.scope.get("route"), "path", "unmatched")
        status = response.status_code if "response" in locals() else 500
        if route != "/metrics":
            REQUESTS.labels(request.method, route, str(status)).inc()
            LATENCY.labels(request.method, route).observe(duration)
            log_event(logging.ERROR if status >= 500 else logging.INFO, "request_completed",
                      method=request.method, route=route, status=status,
                      duration_ms=round(duration * 1000, 2))
        for var, token in zip((request_id_var, trace_id_var, span_id_var), tokens):
            var.reset(token)

    response.headers["X-Request-ID"] = request_id
    response.headers["traceparent"] = f"00-{trace_id}-{span_id}-01"
    return response


@app.exception_handler(NotFound)
async def not_found(request: Request, exc: NotFound):
    return JSONResponse(status_code=404, content={"error": {
        "code": "not_found", "message": "Buyurtma topilmadi", "requestId": request_id_var.get()}})


# =============================================================================
# Endpointlar
# =============================================================================
class OrderIn(BaseModel):
    model_config = ConfigDict(alias_generator=lambda s: "".join(
        w if i == 0 else w.title() for i, w in enumerate(s.split("_"))), extra="forbid")
    product_id: str = Field(min_length=1)
    quantity: int = Field(ge=1, le=100)
    card_number: str = Field(pattern=r"^\d{16}$")


@app.post("/v1/orders", status_code=201)
def create_order(body: OrderIn):
    order = service.create(body.product_id, body.quantity, body.card_number)
    return {"id": order["id"], "status": order["status"]}


@app.get("/v1/orders/{order_id}")
def get_order(order_id: str):
    order = service.get(order_id)
    return {"id": order["id"], "status": order["status"]}


@app.get("/v1/boom")
def boom():
    raise RuntimeError("DB ulanishi uzildi")  # 500 holatini ko'rish uchun


@app.get("/metrics")
def metrics():
    return Response(generate_latest(registry), media_type=CONTENT_TYPE_LATEST)
