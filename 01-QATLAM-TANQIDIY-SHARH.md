# 1-Qatlam Tanqidiy Sharh (01-08): Tushuntir + Qayta Tushuntir

> 1-qatlam = ishga olishadigan baza. Har mavzuda: Tushuntir (mexanizm) + Tanqid (qayerda o'ladi) + Qayta tushuntir (bir jumlada).

## 01 HTTP/CORS — ✅ md ko'tarildi, bug tuzatildi
- Tushuntir: HTTP = TCP dagi matn. `\r\n\r\n` = header tugadi. CORS = brauzer qoidasi, server emas.
- Tanqid: `["*"]+credentials=True` o'lik edi, tuzatildi. Xom serverda `recv(4096)` kesadi, keep-alive yo'q.
- Qayta: brauzer so'raydi, server ruxsat beradi, `curl` da CORS yo'q.

## 02 Routing — ✅ md ko'tarildi
- Tushuntir: router = path->handler. Regex O(N), radix O(K).
- Tanqid: `/new` vs `/:id` to'qnashuv, slash, 404/405/422 farqi. `total_amount: 149.99` float bug.
- Qayta: exact birinchi, param keyin; route ko'paysa daraxt shart.

## 03 Serializatsiya — ✅ tayyor (andoza)
- Tushuntir: dict->bayt. JSON verbose, binary ixcham (41B vs 8B).
- Tanqid: str-id coercion (`StrictInt` bilan yopildi), float pul, dup-key, pickle RCE.
- Qayta: tashqariga JSON+schema, ichkariga binary.

## 04 Auth — keyingi
- Tushuntir: auth = kimсан, authz = nima mumkin. Session (server xotira) vs JWT (imzoli qog'oz).
- Tanqid: JWT ni sessiondek revoke qilib bo'lmaydi; `alg=none`, secret leak, refresh aylanishi. Parol = argon2, hech qachon plain/log da yo'q.
- Qayta: kirish = imzo tekshir, ruxsat = RBAC tekshir, har so'rovda.

## 05 Validatsiya
- Tushuntir: DTO = eshikdagi qo'riqchi. Yomon so'rov biznesga kirmaydi, 422 eshikda.
- Tanqid: lax coercion, `422 vs 400` chalkashligi, clientga stack-trace qaytarish (info leak).
- Qayta: iflosni erta qaytar, tozani ichkariga uzat.

## 06 Arxitektura (Controller-Service-Repo)
- Tushuntir: controller=HTTP, service=qoida, repo=DB. Bog'liqlik pastga.
- Tanqid: hamma mantiqni controllerга tiqish, service da HTTP status, repo da biznes. Fat-controller o'limi.
- Qayta: HTTP yuqorida, SQL pastda, qoida o'rtada.

## 07 DB + Pool
- Tushuntir: disk = persistence, B-Tree = tez qidiruv, pool = tayyor ulanishlar.
- Tanqid: pool tugasa 504, N+1 query, `SELECT *`, indexsiz LIKE `%x%`, transaction ochiq qolishi (lock).
- Qayta: sekin so'rovni EXPLAIN qil, poolni o'lcha, N+1 ni join/batch qil.

## 08 Redis
- Tushuntir: tez xotira oldida. Aside: avval cache, yo'qsa DB->cache.
- Tanqid: stampede (10k so'rov bir vaqtda DB ga), TTL yo'q (eski narx), cache+DB nomuvofiqligi, hot key.
- Qayta: TTL qo'y, hot keyni lock/singleflight bilan to'ldir, write da invalidate.

---
## Senior savollari (o'zingni sinа)
1. `*` + credential nega ishlamaydi? 2. `405` ko'paysa nima bo'lyapti? 3. Pul nega int? 4. JWT ni qanday o'ldirasan? 5. Pool 20 da 504 chiqsa birinchi nima qaraysan? 6. Stampede ni qanday to'xtatasan?

Keyingi qadam: 04-auth ni 03 andozasida (md + xom hmac + FastAPI + buzish testi) ochamiz.
