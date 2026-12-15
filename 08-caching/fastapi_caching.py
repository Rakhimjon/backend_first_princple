"""
08 production: FastAPI + TTL cache + X-Cache + invalidate.
Realda TinyCache o'rniga Redis bo'ladi, qoida bir xil.
"""

import time
from typing import Dict, Optional, Tuple
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="08-caching-production")

DB: Dict[int, dict] = {42: {"id": 42, "name": "Noutbuk", "price_cents": 199900}}
CACHE: Dict[str, Tuple[dict, float]] = {}
TTL = 60


def cache_get(key: str) -> Optional[dict]:
    item = CACHE.get(key)
    if not item:
        return None
    val, exp = item
    if exp < time.time():
        CACHE.pop(key, None)
        return None
    return val


class PriceIn(BaseModel):
    price_cents: int


@app.get("/products/{pid}")
def get_product(pid: int):
    key = f"product:{pid}"
    hit = cache_get(key)
    if hit is not None:
        from fastapi.responses import JSONResponse
        return JSONResponse(content=hit, headers={"X-Cache": "HIT"})
    prod = DB.get(pid)
    if not prod:
        from fastapi import HTTPException
        raise HTTPException(404, "topilmadi")
    CACHE[key] = (prod, time.time() + TTL)
    from fastapi.responses import JSONResponse
    return JSONResponse(content=prod, headers={"X-Cache": "MISS"})


@app.put("/products/{pid}")
def update_price(pid: int, body: PriceIn):
    if pid not in DB:
        from fastapi import HTTPException
        raise HTTPException(404, "topilmadi")
    DB[pid]["price_cents"] = body.price_cents
    CACHE.pop(f"product:{pid}", None)  # TANQIDIY: yozganda o'chir, bo'lmasa eski narx sotasan
    return DB[pid]


@app.get("/health")
def health():
    return {"status": "ok"}
