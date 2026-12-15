"""
09: Navbat tub mohiyatidan — stdlib only (queue + threading).
O'xshatish: navbat = oshxonadagi buyurtma lentasi.
- Prodyuser (ofitsiant) qog'ozni lentaga qo'yadi, kutmaydi -> 202.
- Consumer (oshpaz) lentadan olib pishiradi, sekin bo'lsa ham mijoz kutmaydi.
- Qayta urinish: pech o'chsa tashlamaydi, 2,4,8 soniyadan keyin urinadi (backoff).
- Idempotent: bir xil qog'oz 2 marta kelsa 1 marta pishiradi (task_id).
- DLQ: 3 marta kuygan ovqat axlatga (o'lik xatlar qutisi), lentani to'xtatmaydi.
"""

import queue
import threading
import time
import uuid
from typing import Dict

ATTEMPTS: Dict[str, int] = {}  # task necha marta urindi
DONE: Dict[str, str] = {}  # idempotent xotira: task_id -> natija
DLQ = []  # o'lganlar
FAIL_PLAN: Dict[str, int] = {}  # task_id: necha marta ataylab yiqil


def do_work(task_id: str, payload: str) -> str:
    n = ATTEMPTS.get(task_id, 0) + 1
    ATTEMPTS[task_id] = n
    need_fail = FAIL_PLAN.get(task_id, 0)
    if n <= need_fail:
        raise RuntimeError(f"vaqtincha xato (urinish {n})")
    time.sleep(0.05)
    return f"pishdi:{payload}"


def worker(q: "queue.Queue", stop: threading.Event):
    while not stop.is_set():
        try:
            task = q.get(timeout=0.1)
        except queue.Empty:
            continue
        tid = task["task_id"]
        if tid in DONE:  # idempotent: allaqachon pishgan
            q.task_done()
            continue
        max_retries = 3
        for attempt in range(1, max_retries + 1):
            try:
                DONE[tid] = do_work(tid, task["payload"])
                break
            except RuntimeError as e:
                if attempt == max_retries:
                    DLQ.append({"task_id": tid, "error": str(e)})
                else:
                    time.sleep(0.05 * (2 ** attempt))  # backoff: 0.1, 0.2, ...
        q.task_done()


def demo():
    q: "queue.Queue" = queue.Queue()
    stop = threading.Event()
    t = threading.Thread(target=worker, args=(q, stop), daemon=True)
    t.start()

    print("--- 1. Oddiy + idempotent ---")
    tid = "t-" + uuid.uuid4().hex[:6]
    q.put({"task_id": tid, "payload": "osh"})
    q.put({"task_id": tid, "payload": "osh"})  # dublikat
    q.join()
    print(f"DONE: {DONE.get(tid)}, urinishlar: {ATTEMPTS.get(tid)} (1 bo'lishi shart, 2 emas)")

    print("\n--- 2. Retry: 2 marta yiqilib 3-chida turadi ---")
    tid2 = "t-" + uuid.uuid4().hex[:6]
    FAIL_PLAN[tid2] = 2
    q.put({"task_id": tid2, "payload": "mastava"})
    q.join()
    print(f"DONE: {DONE.get(tid2)}, urinishlar: {ATTEMPTS.get(tid2)} (3 bo'lishi shart)")

    print("\n--- 3. DLQ: 3 marta yiqilsa axlatga ---")
    tid3 = "t-" + uuid.uuid4().hex[:6]
    FAIL_PLAN[tid3] = 99
    q.put({"task_id": tid3, "payload": "kuygan"})
    q.join()
    print(f"DLQ da bormi? {any(d['task_id']==tid3 for d in DLQ)} (True shart), DONE da yo'q: {tid3 not in DONE}")

    stop.set()
    t.join()


if __name__ == "__main__":
    demo()
    print("\nOK: idempotent + retry + DLQ ko'rindi")
