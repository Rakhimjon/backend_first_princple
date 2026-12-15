# Backend Dasturlash Asoslari (First Principles): O'quv Rejasi

> **Falsafa**: Freymvorklar o'zgaradi. Ularning ostidagi tushunchalar o'zgarmaydi: HTTP, TCP soketlar, concurrency, ma'lumotlar tuzilmasi, kesh strategiyalari, taqsimlangan tizimlar.
> Manba: [backend-from-first-principle.vercel.app](https://backend-from-first-principle.vercel.app/). Bob raqamlari saytga teng.

---

## Har bobda 3 qadam

1. **Xom mexanizm** (`raw_*.py`): freymvorksiz, standart kutubxona bilan.
2. **Production** (`fastapi_*.py`): FastAPI, Pydantic, toza arxitektura.
3. **Buzish testi** (`test_breaks.py`): yuklama, poyga holati, noto'g'ri kirish.

Istisno: 21-bobdan keyin (Docker, K8s, Kafka) xom qadam majburiy emas. U yerda nazariya + production + buzish testi yetadi.

## Arxitektura qoidasi

- **Xom fayllar** (`raw_*.py`): bitta mexanizmni ko'rsatadi. Qatlamlarga bo'linmaydi, maqsad o'qish oson bo'lishi.
- **Production fayllar** (`fastapi_*.py`): 06-bobdan boshlab Controller -> Service -> Repository qatlamlariga amal qiladi. Service HTTP bilmaydi, Repository biznes qoidani bilmaydi.
- SOLID qo'llanadi, lekin faqat foyda bersa. Bitta implementatsiyasi bor interfeys yozilmaydi.

## Tayyorgarlik (boshlashdan oldin)

- Terminal: `cd, ls, mkdir, rm, cat, grep, curl`
- Git: `clone, commit, push, pull, branch`
- Python: `venv, pip, dict/list, def/class, async/await`
- HTTP mijozi: `curl -i`, brauzer DevTools -> Network

---

## 1-Bosqich: So'rov yo'li (01–07)

| # | Mavzu | Asosiy savol |
|---|---|---|
| 01 | HTTP va CORS | `\r\n\r\n` nima? Nega CORS brauzerda bor, mobil ilovada yo'q? |
| 02 | Routing | Nega regex ro'yxati O(N), radix daraxt O(K)? |
| 03 | Serializatsiya | JSON vs Protobuf: hajm, tezlik, xavf (`pickle` = RCE) |
| 04 | Autentifikatsiya va Avtorizatsiya | Session vs JWT, parol xeshlash, RBAC |
| 05 | Validatsiya va Transformatsiya | DTO, `422`, mass assignment |
| 06 | Controller, Service, Middleware | Qatlamlarni ajratish, bazasiz test |
| 07 | API Design (REST) | Resurs nomlash, metod semantikasi, pagination, versiyalash |

## 2-Bosqich: Holat va mexanizmlar (08–14)

| # | Mavzu | Asosiy savol |
|---|---|---|
| 08 | Ma'lumotlar bazasi | ACID, indeks, N+1, connection pool |
| 09 | Kesh | Cache-aside, TTL, stampede |
| 10 | Navbatlar va fon ishlari | Retry, backoff, idempotentlik, DLQ |
| 11 | To'liq matnli qidiruv | Inverted index, TF-IDF |
| 12 | Xatolarni boshqarish | Retry qachon, circuit breaker, health check |
| 13 | gRPC | Shartnoma, binary, streaming, deadline |
| 14 | Konfiguratsiya | 12-factor, sirlar env'da |

## 3-Bosqich: Production'da ishlatish (15–20)

| # | Mavzu |
|---|---|
| 15 | Logging va Observability (log, metrika, trace) |
| 16 | Graceful Shutdown (`SIGTERM`) |
| 17 | Backend xavfsizligi (OWASP, rate limiting) |
| 18 | Scaling 1 (reverse proxy, load balancer) |
| 19 | Scaling 2 (replika, sharding, CAP) |
| 20 | Concurrency va Parallelizm (asyncio vs thread, I/O vs CPU) |

## 4-Bosqich: Taqsimlash (21–24)

| # | Mavzu |
|---|---|
| 21 | Docker, K8s, CI/CD |
| 22 | Avtomatlashtirilgan testlash (unit, integration, E2E) |
| 23 | Message broker va Kafka |
| 24 | WebSocket va real vaqt |

## 5-Bosqich: OpenAPI va AI (25–26)

| # | Mavzu |
|---|---|
| 25 | OpenAPI va hujjatlash |
| 26 | AI agentlar va loop engineering |

## 6-Bosqich: Yakuniy loyiha (27)

**27. URL Shortener**: 01–26 boblarda o'rganilganlar bitta app'da birlashadi. Bu yerda to'liq Clean Architecture qo'llanadi: FastAPI + DB + kesh + navbat + Docker.
