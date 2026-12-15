"""
11 production: FastAPI + global handler + deep health + circuit.
Qoida: ichki sir (500) tashqariga chiqmaydi, health yuzaki emas chuqur.
"""

import time
from typing import Dict, Optional
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from raw_errors import CircuitBreaker, TransientError

app = FastAPI(title="11-error-production")

# Soxta pastki tizimlar (realda DB/Redis)
DOWNSTREAM_OK = {"db": True}
cb = CircuitBreaker(fail_limit=3, open_sec=60)


@app.exception_handler(Exception)
async def hide_internals(request: Request, exc: Exception):
    # TANQIDIY: 500 da stack-trace qaytmaydi. Logga yoziladi (print o'rniga logger).
    print(f"[500] {request.url.path} request_id=? error={type(exc).__name__}")
    return JSONResponse(status_code=500, content={"detail": "ichki xato"})


def downstream_call() -> str:
    if not DOWNSTREAM_OK["db"]:
        raise TransientError("DB ulanmayapti")
    return "db-ok"


@app.get("/fragile")
def fragile():
    # Circuit orqali: o'lik bo'lsa tez 503, osilib qolmaydi
    try:
        return {"ok": cb.call(downstream_call)}
    except TransientError as e:
        from fastapi import HTTPException
        raise HTTPException(503, str(e))


@app.get("/health/live")
def live():
    return {"status": "ok"}  # protsess tirikmi?


@app.get("/health/deep")
def deep():
    # Chuqur: DB ga real tegadi. Yuzaki "ok" yolg'on bo'lmasligi uchun.
    checks: Dict[str, str] = {}
    try:
        downstream_call()
        checks["db"] = "ok"
    except TransientError:
        checks["db"] = "down"
    code = 200 if all(v == "ok" for v in checks.values()) else 503
    return JSONResponse(status_code=code, content={"status": "ok" if code == 200 else "degraded", "checks": checks})


@app.get("/boom")
def boom():
    raise RuntimeError("kutilmagan nosozlik (sir saqlanishi shart)")


@app.get("/health")
def health():
    return {"status": "ok"}
