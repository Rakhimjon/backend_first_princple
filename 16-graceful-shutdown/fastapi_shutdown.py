#
#  fastapi_shutdown.py
#  16-graceful-shutdown
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
16 production: uvicorn + lifespan bilan graceful shutdown.

SIGTERM kelganda tartib:
1. uvicorn yangi ulanishni qabul qilmaydi (listening socket yopiladi).
2. uvicorn boshlangan so'rovlarni kutadi, lekin --timeout-graceful-shutdown dan ortiq emas.
3. lifespan'ning yield'dan keyingi qismi: resurslar TESKARI tartibda yopiladi
   (AsyncExitStack buni o'zi qiladi): worker -> db -> redis.
4. Fon worker'i joriy ishni tugatadi (ack), boshlanmaganlari brokerda qoladi.

Ishga tushirish: uvicorn fastapi_shutdown:app --timeout-graceful-shutdown 30
"""

import asyncio
import json
import os
import time
import uuid
from contextlib import AsyncExitStack, asynccontextmanager
from pathlib import Path
from typing import List, Optional

from fastapi import FastAPI, Query

SHUTDOWN_BUDGET = float(os.getenv("SHUTDOWN_BUDGET", "10"))  # lifespan tozalashining umumiy muddati
JOB_SECONDS = float(os.getenv("JOB_SECONDS", "0.5"))
BROKER_FILE = Path(os.getenv("BROKER_FILE", "broker.json"))


def event(kind: str, **fields) -> None:
    print(json.dumps({"event": kind, **fields}), flush=True)


# =============================================================================
# Resurslar (soxta, lekin hayot sikli haqiqiy)
# =============================================================================
class Resource:
    def __init__(self, name: str):
        self.name = name

    async def __aenter__(self):
        event("open", name=self.name)
        return self

    async def __aexit__(self, *exc):
        await asyncio.sleep(0.05)  # ulanishni yopish ham vaqt oladi
        event("close", name=self.name)


class Broker:
    """RabbitMQ/SQS o'rnida. Ish ack bo'lmaguncha o'chmaydi: jarayon o'lsa ham yo'qolmaydi."""

    def __init__(self, path: Path):
        self.path = path
        self.pending: List[dict] = json.loads(path.read_text()) if path.exists() else []
        self.in_progress: Optional[dict] = None

    def publish(self, job: dict) -> None:
        self.pending.append(job)
        self.save()

    def take(self) -> Optional[dict]:
        if not self.pending:
            return None
        self.in_progress = self.pending.pop(0)
        return self.in_progress

    def ack(self) -> None:
        self.in_progress = None
        self.save()

    def nack(self) -> None:
        """Ish tugamadi: navbat boshiga qaytadi, boshqa worker oladi."""
        if self.in_progress:
            self.pending.insert(0, self.in_progress)
            self.in_progress = None
            self.save()

    def save(self) -> None:
        unfinished = self.pending + ([self.in_progress] if self.in_progress else [])
        self.path.write_text(json.dumps(unfinished))


class Worker:
    def __init__(self, broker: Broker):
        self.broker = broker
        self.stopping = asyncio.Event()
        self.task: Optional[asyncio.Task] = None

    def start(self) -> None:
        self.task = asyncio.create_task(self.run())

    async def run(self) -> None:
        while not self.stopping.is_set():
            job = self.broker.take()
            if not job:
                await asyncio.sleep(0.05)
                continue
            try:
                await asyncio.sleep(JOB_SECONDS)  # ish
                self.broker.ack()
                event("job_done", id=job["id"])
            except asyncio.CancelledError:
                self.broker.nack()  # muddat tugadi: ish yo'qolmasin
                event("job_requeued", id=job["id"])
                raise

    async def stop(self, timeout: float) -> None:
        """Yangi ish olinmaydi. Joriy ish tugashi kutiladi, muddat o'tsa bekor qilinadi."""
        self.stopping.set()
        try:
            await asyncio.wait_for(asyncio.shield(self.task), timeout)
        except asyncio.TimeoutError:
            self.task.cancel()
            await asyncio.gather(self.task, return_exceptions=True)
        event("worker_stopped", pending=len(self.broker.pending))


# =============================================================================
# Lifespan: ochish va yopish bitta joyda
# =============================================================================
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with AsyncExitStack() as stack:
        await stack.enter_async_context(Resource("redis"))
        await stack.enter_async_context(Resource("db"))
        broker = Broker(BROKER_FILE)
        worker = Worker(broker)
        worker.start()
        deadline = {"at": None}

        async def stop_worker():
            # Umumiy muddat: worker + db + redis birga SHUTDOWN_BUDGET ichida
            deadline["at"] = time.monotonic() + SHUTDOWN_BUDGET
            await worker.stop(timeout=max(0.0, deadline["at"] - time.monotonic() - 1.0))

        stack.push_async_callback(stop_worker)  # oxirgi qo'shilgan birinchi chaqiriladi
        app.state.broker = broker
        event("ready")
        yield
        event("shutdown_started")
    event("shutdown_complete")


app = FastAPI(title="16-shutdown-production", lifespan=lifespan)


@app.post("/v1/payments")
async def pay(seconds: float = Query(1.0, ge=0, le=60)):
    await asyncio.sleep(seconds)  # bank bilan gaplashish
    event("payment_charged")
    return {"status": "charged"}


@app.post("/v1/jobs", status_code=202)
def enqueue(count: int = Query(1, ge=1, le=100)):
    ids = []
    for _ in range(count):
        job = {"id": "job_" + uuid.uuid4().hex[:6]}
        app.state.broker.publish(job)
        ids.append(job["id"])
    return {"queued": ids}


@app.get("/healthz")
def health():
    return {"status": "ok"}
