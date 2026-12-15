# 00 — Backender Bo'lish Yo'li (Bir Boshdan)

> Maqsad: framework yodlash emas, backend mashinasini tushunish.
> Qoida: har mavzuda 3 qadam — 1) xom mexanizm (socket, bayt), 2) production (FastAPI), 3) buzish (load, race, leak).
> Bu fayl `PLAN.md` dagi 26 mavzuni bosqichma-bosqich yo'lga aylantiradi.

## 0-Bosqich: Tayyorgarlik (1 hafta)

Bilmasang backend qiyin bo'ladi. Bularni yop:

- [ ] Terminal: `cd, ls, mkdir, rm, cat, grep, curl`
- [ ] Git: `clone, commit, push, pull, branch`
- [ ] Python: `venv, pip, dict/list, def/class, async/await` asoslari
- [ ] HTTP mijozi: `curl -i`, brauzer DevTools -> Network

Tekshirish: `python --version`, `curl -i http://localhost:8080` ni o'qiy olish.

Bu papkada: `.venv/` bor — har mavzuda shu venv ni ishlat.

## 1-Bosqich: So'rov Yo'li (01-05) — hozir shu yerdasan

Tartib muhim, sakrama.

1. **01-http-and-cors/ (tayyor)** — `raw_http_server.py` ni o'qib, `test_client.py` ni ishga tushir. `CRLF \r\n\r\n` ni qo'lda ko'r.
   Verify: `curl -i` + `OPTIONS` preflight ni tushuntirib bera olish.
2. **02-routing/ (tayyor)** — `radix_router.py` vs regex. `benchmark.py` ni ishga tushir.
   Verify: nega O(N) -> O(K)? `404 vs 405` farqi?
3. **03-serializatsiya** — keyingi qadam. JSON vs Protobuf: bayt o'lchami, parse tezligi.
4. **04-auth** — session vs JWT, bcrypt/argon2, RBAC, OAuth PKCE.
5. **05-validatsiya** — DTO, `422`, biznes logikagacha to'xtatish.

Mini-loyiha: xom socket server + radix router + JSON validatsiya = mini-framework.

## 2-Bosqich: Ma'lumot (06-10)

6. Controller-Service-Repository ajratish.
7. DB + pooling: pool tugasa nega 504? B-Tree, `EXPLAIN ANALYZE`, ACID.
8. Redis: cache-aside, TTL, stampede.
9. Queue: retry, backoff, idempotent.
10. Search: inverted index.

Mini-loyiha: URL qisqartirgich v1 (DB + cache + queue).

## 3-Bosqich: Ishonchlilik (11-16)

11. Circuit breaker. 12. gRPC. 13. Config (12-factor). 14. Log/metric/trace. 15. Graceful shutdown. 16. OWASP Top 10.

Mini-loyiha: shu URL qisqartirgichni docker da o'ldirib-tiriltirib sinash, logdan topish.

## 4-Bosqich: Scaling (17-19)

17. Nginx + LB. 18. Replica/sharding/CAP. 19. AsyncIO vs thread, I/O vs CPU bound.

Mini-loyiha: `wrk / locust` bilan 1000 RPS berib, bottleneck topish.

## 5-Bosqich: Cloud (20-25)

20. Docker multi-stage. 21. CI/CD. 22. K8s probe. 23. Unit/Integration/E2E. 24. Kafka vs RabbitMQ. 25. WebSocket.

Mini-loyiha: chat + K8s da deploy.

## 6-Bosqich: AI (26)

LangGraph tool-calling, bounded loop. Faqat backend pishgandan keyin.

## Qanday davom etamiz?

1. Har papkada: `README.md` + `xom_*.py` + `fastapi_*.py` + `test_*.py`.
2. Men senga keyingi mavzuni shu formatda yozib beraman: avval nazariya (first principle), keyin kod, keyin buzish testi.
3. Sen: o'qib -> ishga tushirib -> bitta savolga javob berasan.

Keyingi qadam: `03-serializatsiya/` ni ochamizmi?
