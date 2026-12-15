"""
08: Kesh tub mohiyatidan — stdlib only.
O'xshatish: kesh = cho'ntakdagi nusxa. Asli (DB) sekin, nusxa tez, lekin eskiradi (TTL).

3 qoida:
- Cache-aside: avval cho'ntak, yo'qsa DB -> cho'ntakka sol.
- TTL: nusxaga yaroqlilik muddati. Bo'lmasa eski narx sotasan.
- Stampede: 100 kishi bir vaqtda "cho'ntakda yo'q" desa, 100 tasi DB ga yuguradi. Qulf (lock) bittasini yugurtiradi.
"""

import threading
import time
from typing import Dict, Optional, Tuple

# Soxta sekin DB
DB = {"product:42": {"id": 42, "price_cents": 199900}}
DB_HITS = 0


def slow_db_get(key: str):
    global DB_HITS
    DB_HITS += 1
    time.sleep(0.05)  # DB 50ms
    return dict(DB.get(key, {}))


class TinyCache:
    def __init__(self):
        self._store: Dict[str, Tuple[dict, float]] = {}
        self._locks: Dict[str, threading.Lock] = {}
        self._meta = threading.Lock()

    def get(self, key: str) -> Optional[dict]:
        item = self._store.get(key)
        if not item:
            return None
        val, exp = item
        if exp < time.time():
            self._store.pop(key, None)  # eskirgan — o'chir
            return None
        return val

    def set(self, key: str, val: dict, ttl: int = 60):
        self._store[key] = (val, time.time() + ttl)

    def invalidate(self, key: str):
        self._store.pop(key, None)

    def _lock_for(self, key: str) -> threading.Lock:
        with self._meta:
            return self._locks.setdefault(key, threading.Lock())

    def aside(self, key: str, ttl: int = 60) -> Tuple[dict, str]:
        hit = self.get(key)
        if hit is not None:
            return hit, "HIT"
        val = slow_db_get(key)
        self.set(key, val, ttl)
        return val, "MISS"

    def aside_singleflight(self, key: str, ttl: int = 60) -> Tuple[dict, str]:
        """Stampede himoyasi: bir kalitga bir vaqtda bitta DB so'rov."""
        hit = self.get(key)
        if hit is not None:
            return hit, "HIT"
        with self._lock_for(key):
            hit2 = self.get(key)  # qulf kutguncha kimdir to'ldirgan bo'lishi mumkin
            if hit2 is not None:
                return hit2, "HIT"
            val = slow_db_get(key)
            self.set(key, val, ttl)
            return val, "MISS"


def demo():
    global DB_HITS
    c = TinyCache()

    print("--- 1. HIT/MISS ---")
    print(c.aside("product:42"))
    print(c.aside("product:42"))  # ikkinchi tez, DB ga bormaydi
    print(f"DB hits: {DB_HITS} (1 bo'lishi shart)")

    print("\n--- 2. TTL eskirish ---")
    c.set("product:42", {"id": 42}, ttl=1)
    time.sleep(1.1)
    print("1.1s dan keyin:", c.get("product:42"), "(None bo'lishi shart)")

    print("\n--- 3. Stampede: 20 thread bir vaqtda ---")
    for name, fn_name in (("qulfsiz", "aside"), ("qulfil", "aside_singleflight")):
        c2 = TinyCache()
        DB_HITS = 0
        fn = getattr(c2, fn_name)
        ts = [threading.Thread(target=lambda: fn("product:42")) for _ in range(20)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        print(f"{name}: DB hits = {DB_HITS} (qulfsiz ~20, qulfil 1)")

    print("\n--- 4. Write da invalidate ---")
    c3 = TinyCache()
    c3.aside("product:42")
    DB["product:42"] = {"id": 42, "price_cents": 999}
    print("invalidate siz:", c3.aside("product:42"), "(eski narx — xato!)")
    c3.invalidate("product:42")
    print("invalidate dan keyin:", c3.aside("product:42"), "(yangi narx)")


if __name__ == "__main__":
    demo()
    print("\nOK: HIT/MISS + TTL + stampede + invalidate ko'rindi")
