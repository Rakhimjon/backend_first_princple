# Backend Dasturlash Asoslari (First Principles)

Bu repo [Backend from First Principles](https://backend-from-first-principle.vercel.app/) kursini bobma-bob o'rganish uchun yozilgan amaliy konspekt.
Har bob alohida papka. Papka raqami saytdagi bob raqamiga teng.

## Har bobda 3 qadam

1. **Xom mexanizm** (`raw_*.py`): freymvorksiz, faqat Python standart kutubxonasi bilan.
2. **Production** (`fastapi_*.py`): FastAPI + Pydantic bilan sanoat usuli.
3. **Buzish testi** (`test_breaks.py`): production'da nima buziladi va qanday himoyalanadi.

## Boblar

| # | Sayt bobi | Papka | Holat |
|---|---|---|---|
| 01 | HTTP & CORS | [01-http-and-cors](01-http-and-cors/) | tayyor |
| 02 | Routing | [02-routing](02-routing/) | tayyor (`test_breaks.py` yo'q) |
| 03 | Serialization | [03-serialization](03-serialization/) | tayyor |
| 04 | Authentication & Authorization | [04-authentication](04-authentication/) | tayyor |
| 05 | Validations & Transformations | [05-validation](05-validation/) | tayyor |
| 06 | Controllers, Services & Middlewares | [06-architecture](06-architecture/) | tayyor |
| 07 | API Design (REST) | [07-api-design-rest](07-api-design-rest/) | tayyor |
| 08 | Databases | [08-database](08-database/) | tayyor |
| 09 | Caching | [09-caching](09-caching/) | tayyor |
| 10 | Task Queues | [10-queue](10-queue/) | tayyor |
| 11 | Full-Text Search | [11-search](11-search/) | tayyor |
| 12 | Error Handling | [12-error-handling](12-error-handling/) | tayyor |
| 13 | gRPC | [13-grpc](13-grpc/) | simulyatsiya (haqiqiy `grpcio` yo'q) |
| 14 | Configuration Management | [14-configuration](14-configuration/) | tayyor |
| 15 | Logging & Observability | [15-observability](15-observability/) | tayyor (OTel SDK yo'q, `traceparent` qo'lda) |
| 16 | Graceful Shutdown | [16-graceful-shutdown](16-graceful-shutdown/) | tayyor (testlar haqiqiy jarayon va signal bilan) |
| 17 | Backend Security | [17-backend-security](17-backend-security/) | tayyor (XSS, CSRF, OAuth, TLS faqat nazariyada) |
| 18–27 | Scaling, Concurrency, Docker/K8s, Testing, Kafka, WebSocket, OpenAPI, AI Agents, URL Shortener | — | yozilmagan |

Yo'l xaritasi: [PLAN.md](PLAN.md). Qisqa takrorlash: [00-PUXTA-SHARH.md](00-PUXTA-SHARH.md).

## O'rnatish

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Testlarni ishga tushirish

Har test o'z papkasidan ishga tushadi (importlar papkaga nisbiy):

```bash
cd 03-serialization && python -m pytest -q test_breaks.py
```

Hammasini bir yo'la:

```bash
for t in */test_breaks.py */test_production.py; do (cd "$(dirname "$t")" && python -m pytest -q "$(basename "$t")"); done
```

## Serverni ishga tushirish

```bash
cd 04-authentication && uvicorn fastapi_auth_production:app --reload
```

Swagger hujjati: http://127.0.0.1:8000/docs
