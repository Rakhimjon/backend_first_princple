"""
11: Xato tub mohiyatidan — stdlib only.
O'xshatish: kasalxona saralashi (triage).
- Yengil (422/404/409): darhol javob, qayta urinma.
- Vaqtincha (503, timeout): dori ber, kuttir, qayta urun (backoff+jitter).
- Og'ir (5 marta yiqilsa): eshikni yop (circuit OPEN), hammani kiritma, dam ber.

5 sinf:
1. Validatsiya 422 — mijoz xatosi, retry yo'q.
2. Auth 401/403 — kirish/ruxsat, retry yo'q.
3. Topilmadi 404 / Band 409 — holat xatosi, retry yo'q.
4. Vaqtincha 503/timeout — retry bor.
5. Ichki 500 — sir, tashqariga tafsilot chiqmaydi.
"""

import random
import time
from typing import Callable, Dict


class TransientError(Exception):
    pass  # qayta uriniladi: 503, timeout


class PermanentError(Exception):
    pass  # qayta urinilmaydi: 422, 404


def call_with_retry(fn: Callable, max_retries: int = 3) -> str:
    last = None
    for attempt in range(1, max_retries + 1):
        try:
            return fn()
        except PermanentError:
            raise  # darhol to'xtat
        except TransientError as e:
            last = e
            # backoff + jitter: 0.05*2^attempt + tasodif
            time.sleep(0.05 * (2 ** attempt) + random.uniform(0, 0.02))
    raise last


class CircuitBreaker:
    """3 marta yiqilsa OPEN (30 soniya kiritmaydi), keyin HALF (bitta sinaydi)."""

    def __init__(self, fail_limit: int = 3, open_sec: float = 30.0):
        self.fail_limit = fail_limit
        self.open_sec = open_sec
        self.fails = 0
        self.opened_at: float = 0.0

    def state(self) -> str:
        if self.opened_at and (time.time() - self.opened_at) < self.open_sec:
            return "OPEN"
        if self.opened_at:
            return "HALF"
        return "CLOSED"

    def call(self, fn: Callable) -> str:
        st = self.state()
        if st == "OPEN":
            raise TransientError("circuit OPEN: dam olinmoqda, keyin urin")
        try:
            out = fn()
        except TransientError:
            self.fails += 1
            if self.fails >= self.fail_limit:
                self.opened_at = time.time()
            raise
        # muvaffaqiyat: hisobni tozalaymiz
        self.fails = 0
        self.opened_at = 0.0
        return out


def demo():
    print("--- 1. Permanent: 1 urinishda to'xtaydi ---")
    n = {"c": 0}

    def bad_req():
        n["c"] += 1
        raise PermanentError("422: format xato")

    try:
        call_with_retry(bad_req)
    except PermanentError:
        print(f"urinishlar: {n['c']} (1 shart — bekor urinilmadi)")

    print("\n--- 2. Transient: 2 yiqilib 3-chida turadi ---")
    m = {"c": 0}

    def flaky():
        m["c"] += 1
        if m["c"] < 3:
            raise TransientError("503: hozir band")
        return "tuzaldi"

    print(call_with_retry(flaky), f"(urinish {m['c']})")

    print("\n--- 3. Circuit: 3 yiqilgach eshik yopiladi ---")
    cb = CircuitBreaker(fail_limit=3, open_sec=60)

    def dead():
        raise TransientError("DB o'lik")

    for i in range(4):
        try:
            cb.call(dead)
        except TransientError as e:
            print(f"{i+1}: {cb.state()} — {e}")
    print("4-urinish DB ga bormadi, eshikdan qaytdi (tez fail = yaxshilik).")


if __name__ == "__main__":
    random.seed(1)
    demo()
    print("\nOK: retry + circuit ko'rindi")
