"""
12 production: FastAPI da REST vs RPC ruhi + streaming.
- POST /rpc/GetUser — RPC uslubi (funksiya chaqirish).
- GET /stream/orders — server-streaming (StreamingResponse).
Real gRPC da bular HTTP/2 + binary bo'ladi, qoida bir xil.
"""

import json
import time
from typing import Optional
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field, StrictInt
from raw_grpc import USERS, check_contract

app = FastAPI(title="13-grpc-production")


class GetUserIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: StrictInt = Field(ge=1)


@app.post("/rpc/GetUser")
def rpc_get_user(body: GetUserIn):
    try:
        check_contract("GetUser", {"id": body.id})
    except ValueError as e:
        from fastapi import HTTPException
        raise HTTPException(422, str(e))
    u = USERS.get(body.id)
    if not u:
        from fastapi import HTTPException
        raise HTTPException(404, "topilmadi")
    return u


@app.get("/stream/orders")
def stream_orders(user_id: int = 42):
    def gen():
        for oid in range(1, 4):
            yield json.dumps({"order_id": oid, "user_id": user_id}) + "\n"
            time.sleep(0.01)
    return StreamingResponse(gen(), media_type="application/x-ndjson")


@app.get("/health")
def health():
    return {"status": "ok"}
