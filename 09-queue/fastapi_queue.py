"""
09 production: FastAPI + fon workeri (threading).
- POST /tasks -> 202 + task_id (kutmaydi).
- GET /tasks/{id} -> queued/processing/done/failed.
- Idempotency-Key header bo'lsa bir xil ish 1 marta.
Realda queue o'rniga Redis/Celery, printsip bir xil.
"""

import threading
import time
import uuid
import queue
from typing import Dict, Optional
from fastapi import FastAPI, Header
from pydantic import BaseModel, ConfigDict, Field, StrictStr

app = FastAPI(title="09-queue-production")

Q: "queue.Queue" = queue.Queue()
JOBS: Dict[str, dict] = {}
SEEN_KEY: Dict[str, str] = {}  # Idempotency-Key -> task_id


class TaskIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    payload: StrictStr = Field(min_length=1, max_length=200)
    fail_times: int = Field(default=0, ge=0, le=5)  # demo: necha marta yiqilish


def worker():
    while True:
        task = Q.get()
        tid = task["task_id"]
        JOBS[tid]["status"] = "processing"
        ok = False
        for attempt in range(1, 4):
            try:
                if task["fail_times"] >= attempt:
                    raise RuntimeError(f"yolg'on xato {attempt}")
                time.sleep(0.05)
                JOBS[tid].update(status="done", result=f"pishdi:{task['payload']}", attempts=attempt)
                ok = True
                break
            except RuntimeError:
                JOBS[tid]["attempts"] = attempt
                time.sleep(0.05 * (2 ** attempt))
        if not ok:
            JOBS[tid]["status"] = "failed"
        Q.task_done()


threading.Thread(target=worker, daemon=True).start()


@app.post("/tasks", status_code=202)
def enqueue(t: TaskIn, idempotency_key: Optional[str] = Header(default=None)):
    if idempotency_key and idempotency_key in SEEN_KEY:
        tid = SEEN_KEY[idempotency_key]  # bir xil kalit -> eski ishni qaytar
        return {"task_id": tid, "deduplicated": True}
    tid = "t-" + uuid.uuid4().hex[:8]
    JOBS[tid] = {"status": "queued", "attempts": 0}
    Q.put({"task_id": tid, "payload": t.payload, "fail_times": t.fail_times})
    if idempotency_key:
        SEEN_KEY[idempotency_key] = tid
    return {"task_id": tid, "deduplicated": False}


@app.get("/tasks/{tid}")
def status(tid: str):
    j = JOBS.get(tid)
    if not j:
        from fastapi import HTTPException
        raise HTTPException(404, "topilmadi")
    return {"task_id": tid, **j}


@app.get("/health")
def health():
    return {"status": "ok", "queued": Q.qsize()}
