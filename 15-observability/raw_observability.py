#
#  raw_observability.py
#  15-observability
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
15 xom: log, metrika va trace'ni kutubxonasiz qurish.
Maqsad: Prometheus, OpenTelemetry ichida nima borligini ko'rish.

Ishga tushirish: python raw_observability.py
Har bo'lim oxirida assert bor: qoida buzilsa skript yiqiladi.
"""

import bisect
import json
import re
import secrets
from datetime import datetime, timezone

# ---------------------------------------------------------------------------
# 1. Matnli log vs strukturali (JSON) log
# ---------------------------------------------------------------------------
LEVELS = {"debug": 10, "info": 20, "warning": 30, "error": 40}
SENSITIVE = {"password", "token", "authorization", "card_number", "secret"}


def redact(value):
    """Sir kalitlarni ichma-ich qidirib yashiradi."""
    if isinstance(value, dict):
        return {k: "***" if k.lower() in SENSITIVE else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


class JsonLogger:
    def __init__(self, service, min_level="info"):
        self.service = service
        self.min_level = LEVELS[min_level]
        self.lines = []  # realda stdout; bu yerda tekshirish uchun yig'amiz

    def log(self, level, message, **fields):
        if LEVELS[level] < self.min_level:
            return  # daraja past: yozilmaydi, pul va disk tejaladi
        record = {"timestamp": datetime.now(timezone.utc).isoformat(), "level": level,
                  "message": message, "service": self.service, **redact(fields)}
        self.lines.append(json.dumps(record, ensure_ascii=False))


def demo_structured():
    print("\n1) Bir xil hodisa: matn vs JSON")
    text = "User 42 failed login from 10.0.0.1 after 3 attempts"
    print(f"   matn: {text}")
    log = JsonLogger("auth-api")
    log.log("warning", "login_failed", user_id=42, ip="10.0.0.1", attempts=3)
    print(f"   JSON: {log.lines[0]}")
    # Matndan sonni olish uchun regex kerak va format o'zgarsa buziladi. JSON'da maydon bor.
    attempts_from_text = int(re.search(r"after (\d+) attempts", text).group(1))
    assert attempts_from_text == json.loads(log.lines[0])["attempts"] == 3


def demo_levels_and_redaction():
    print("\n2) Daraja filtri va sirni yashirish")
    prod = JsonLogger("auth-api", min_level="info")
    prod.log("debug", "sql_query", query="SELECT * FROM users")
    prod.log("info", "login_ok", user_id=42, body={"email": "a@mail.uz", "password": "12345"})
    print(f"   production'da debug yozilmadi: {len(prod.lines)} qator")
    print(f"   {prod.lines[0]}")
    assert len(prod.lines) == 1 and "12345" not in prod.lines[0]


# ---------------------------------------------------------------------------
# 2. Metrika: counter (faqat o'sadi) va histogram (taqsimot)
# ---------------------------------------------------------------------------
class Counter:
    def __init__(self):
        self.series = {}  # label'lar to'plami -> qiymat

    def inc(self, **labels):
        key = tuple(sorted(labels.items()))
        self.series[key] = self.series.get(key, 0) + 1


class Histogram:
    """Har bir kuzatuvni saqlamaydi, faqat 'nechtasi X dan kichik' ni sanaydi."""

    def __init__(self, buckets):
        self.buckets = buckets
        self.counts = [0] * (len(buckets) + 1)  # oxirgisi: +Inf
        self.total = 0

    def observe(self, seconds):
        self.counts[bisect.bisect_left(self.buckets, seconds)] += 1
        self.total += 1

    def quantile(self, q):
        """Taxminiy: qaysi bucket'ga tushganini aytadi, aniq qiymatni emas."""
        target, running = q * self.total, 0
        for i, c in enumerate(self.counts):
            running += c
            if running >= target:
                return self.buckets[i] if i < len(self.buckets) else float("inf")


def demo_metrics():
    print("\n3) Histogram: o'rtacha yolg'on gapiradi, p99 rost")
    h = Histogram([0.05, 0.1, 0.25, 0.5, 1, 2.5])
    for _ in range(98):
        h.observe(0.04)  # 98 so'rov tez
    h.observe(2.0)
    h.observe(2.2)       # 2 so'rov juda sekin
    avg = (98 * 0.04 + 2.0 + 2.2) / 100
    print(f"   o'rtacha = {avg:.3f}s (hammasi yaxshi ko'rinadi)")
    print(f"   p50 <= {h.quantile(0.5)}s, p99 <= {h.quantile(0.99)}s (har 100 kishidan 1-2 tasi 2s kutdi)")
    assert avg < 0.1 and h.quantile(0.99) == 2.5

    print("\n4) Label kardinalligi: xom path vs route shabloni")
    raw, template = Counter(), Counter()
    for order_id in range(1000):
        raw.inc(method="GET", path=f"/v1/orders/{order_id}", status="200")
        template.inc(method="GET", path="/v1/orders/{order_id}", status="200")
    print(f"   xom path: {len(raw.series)} ta seriya (Prometheus xotirasi to'ladi)")
    print(f"   shablon:  {len(template.series)} ta seriya, qiymati {list(template.series.values())[0]}")
    assert len(raw.series) == 1000 and len(template.series) == 1


# ---------------------------------------------------------------------------
# 3. Trace: W3C traceparent va span daraxti
#    Format: 00-<32 hex trace_id>-<16 hex span_id>-<2 hex flags>
# ---------------------------------------------------------------------------
TRACEPARENT = re.compile(r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")


def parse_traceparent(header):
    m = TRACEPARENT.match(header or "")
    if not m or m.group(1) == "0" * 32:
        return None  # buzuq: yangi trace boshlanadi, xato emas
    return m.group(1), m.group(2)


def new_span(trace_id=None, parent_id=None, name=""):
    return {"trace_id": trace_id or secrets.token_hex(16), "span_id": secrets.token_hex(8),
            "parent_id": parent_id, "name": name}


def traceparent(span):
    return f"00-{span['trace_id']}-{span['span_id']}-01"


def demo_tracing():
    print("\n5) Bitta so'rov 3 servisdan o'tadi")
    gateway = new_span(name="GET /v1/orders/42")
    header = traceparent(gateway)  # keyingi servisga HTTP header bo'lib boradi
    trace_id, parent = parse_traceparent(header)
    orders = new_span(trace_id, parent, name="OrderService.get")
    db = new_span(orders["trace_id"], orders["span_id"], name="SELECT orders")
    for s, indent in ((gateway, 0), (orders, 1), (db, 2)):
        print(f"   {'  ' * indent}{s['name']:<20} trace={s['trace_id'][:8]} span={s['span_id'][:6]}"
              f" parent={(s['parent_id'] or '-')[:6]}")
    assert gateway["trace_id"] == orders["trace_id"] == db["trace_id"]
    assert parse_traceparent("00-abc123-span001-01") is None  # saytdagi misol format bo'yicha yaroqsiz


if __name__ == "__main__":
    demo_structured()
    demo_levels_and_redaction()
    demo_metrics()
    demo_tracing()
    print("\nHamma qoida tasdiqlandi.")
