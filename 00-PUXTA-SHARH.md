# Puxta Sharh: Sekin, Sodda

> Dam olib o'qish uchun. Har mavzu: o'xshatish + 1 qoida + 1 xato + 1 tekshirish.
> Hamma test yashil (119 ta, 2026-12-15 tekshirildi): 01:7, 03:6, 04:8+7, 05:8, 06:6, 07:16, 08:5, 09:4, 10:6, 11:6, 12:5, 13:7, 14:12, 15:10, 16:6.
> Bob raqamlari saytga teng.

## 01 HTTP/CORS — maktub formati
- O'xshatish: konvert (`METHOD PATH` + header + `\r\n\r\n` + body).
- Qoida: CORS brauzer qoidasi. `curl` da yo'q.
- Xato (tuzatildi): `["*"]+credentials=True` ishlamaydi. Aniq origin yoz.
- Tekshir: `OPTIONS` ga `204` + `Allow-Origin` chiqyaptimi?

## 02 Routing — manzillar kitobi
- O'xshatish: exact manzil birinchi, taxminiy (`:id`) keyin.
- Qoida: route ko'paysa daraxt (O(K)), kam bo'lsa ro'yxat yashaydi.
- Xato: `/new` ni `:id` yutishi; `404` (yo'q) vs `405` (method xato) vs `422` (tip xato).
- Tekshir: benchmark 65x. `DELETE /users` da 405 chiqadimi?

## 03 Serializatsiya — tarjimon
- O'xshatish: dict -> bayt (ketish), bayt -> dict (kelish).
- Qoida: tashqariga JSON+Strict, ichkariga binary. Pul int (cents).
- Xato (tuzatildi): lax `"300"->300` yutilardi, `StrictInt` yopdi. `pickle` = RCE, taqiq.
- Raqam: 41B vs 8B (80%), 20k da 2.4x.
- Tekshir: 127=1B, 128=2B sababi (davom biti)?

## 04 Auth — muhrlangan xat
- O'xshatish: session=kalit (server eslaydi), JWT=muhr (tekshiradi).
- Qoida: 401=kimsan?, 403=mumkin emas. Parol hash+salt.
- Xato: `alg=none`, o'lmas token (`exp` shart), `role=admin` ni so'rov bilan berish.
- Topilma: body da Strict, path da `int` (path stringdan keladi).
- Tekshir: imzoni 1 harf buz — 401 chiqadimi?

## 05 Validatsiya — aeroport tekshiruvi
- Qoida: iflos biznesga kirmaydi, 422 eshikda. Avval strip, keyin tekshir.
- Xato (tuzatildi): `"a@b.uz "` bo'sh joy bilan yiqilardi.
- Xato: `extra=forbid` bo'lmasa `role=admin` kiradi; password javobda qaytmasligi shart.
- Tekshir: `role=admin` yubor — 422 chiqadimi?

## 06 Arxitektura — oshxona
- Ofitsiant (controller) pishirmaydi, oshpaz (service) gaplashmaydi, ombor (repo) retsept bilmaydi.
- Qoida: service HTTP siz sinalishi shart (isbotlandi).
- Xarita: 422 format, 403 taqiq, 404 yo'q, 409 dublikat.
- Middleware = kamera: `X-Request-ID`.
- Tekshir: server yoqmasdan service chaqira olasanmi?

## 07 REST — kutubxona katalogi
- O'xshatish: URL = javon manzili (ot), metod = nima qilasan (fe'l), status = kutubxonachi javobi.
- Qoida: POST takrorlansa 2 ta yozuv. `Idempotency-Key` shart. PUT yozilmagan maydonni o'chiradi, PATCH yo'q.
- Xato: ro'yxat bo'sh bo'lsa 404 qaytarish (to'g'risi `200 []`). `limit` chegarasiz qoldirish.
- Qoida: hamma xato bitta shaklda: `{"error": {code, message, details, requestId}}`.
- Tekshir: eski ETag bilan PATCH yubor — `412` chiqadimi?

## 08 DB — daftar + mundarija + kassa
- Index=mundarija: SCAN->SEARCH (ko'rindi). UNIQUE avtomatik indeksli.
- N+1=1.2ms vs JOIN=0.1ms (12x).
- Transaction=hammasi yoki hech: 0 qator qoldi.
- Pool 2/2 bandda 3-chi kutadi, timeout bo'lsa xato (`503`). `504` ni ilova emas, oldidagi proxy beradi.
- Qoida: `SELECT *` yo'q, transaction qisqa, pool o'lchov bilan.
- Tekshir: EXPLAIN da SEARCH chiqyaptimi?

## 09 Kesh — cho'ntak nusxasi
- HIT=cho'ntakdan, MISS=DB dan. TTL shart, bo'lmasa eski narx.
- Raqam: 20 thread — qulfsiz 20 hit, qulfli 1 hit (20x).
- Qoida: yozganda invalidate, issiqqa singleflight, `X-Cache` header.
- Hujjat-xato: manfiy narx o'tadi (prod da `ge=0`).
- Tekshir: 2-so'rovda HIT chiqyaptimi?

## 10 Navbat — lenta + oshpaz
- So'rov 202 (kutmaydi), ish fonda.
- Dublikat 1 marta pishdi; 2 yiqilib 3-da turdi; kuygani DLQ, lenta to'xtamadi.
- Qoida: 422 ni qayta urinma, backoff siz urinma.
- Tekshir: bir xil `Idempotency-Key` — `task_id` bir xilmi?

## 11 Qidiruv — ko'rsatgich
- SCAN=varaqlash, INDEX=`olma:{1:2,2:1,4:4}`.
- 4 marta uchragan 1-chi. `bilan` stop-so'z.
- Qoida: kichikda Postgres-FTS, kattada ES. Bo'sh natija `[]`, bo'sh so'rov `422`.
- Tekshir: `OLMA` vs `olma` bir xilmi?

## 12 Xato — saralash
- 422/401/404 kutmaydi (1 urinish), 503 kutadi (backoff+jitter), 3 yiqilsa OPEN.
- 500 sir: `{"detail":"ichki xato"}`, tafsilot logga.
- Health ikki: `live` (tirikmi) + `deep` (DB tegadimi).
- Tekshir: 422 ni 3 marta ursang nima bo'ladi? (javob: foydasiz yuk.)

## 13 gRPC — telefon
- REST=pochta, gRPC=telefon (shartnoma+binary+HTTP/2).
- 4 shakl ko'rindi: 1-1, 1-ko'p, ko'p-1, chat.
- Ramka `[uzunlik][bayt]` ajratdi. Deadline o'lchandi.
- Qoida: tashqariga REST, ichkariga RPC. Deadline shart.
- Tekshir: `id:"42"` da 422 chiqadimi? Streamda 3 qator bormi?

---
## O'zingni sina
1. `*` + credential nega ishlamaydi?
2. `405` ko'paysa nima bo'lyapti?
3. Pul nega int (tiyin)?
4. JWT ni server qanday bekor qiladi, agar u hech narsa eslamasa?
5. Pool to'lib, so'rovlar kutib qolsa, birinchi nimani tekshirasan?
6. Stampede ni qanday to'xtatasan?

## 14 Konfiguratsiya — retsept va masalliq
- O'xshatish: retsept (kod) bir xil, masalliq (config) oshxonaga qarab har xil.
- Qoida: sir kodda emas, env'da. Xato config = server ishga tushmaydi (fail fast).
- Xato: noto'g'ri sonda jim default qo'yish. `.env` ni git'ga yuklash.
- Ustunlik: default < muhit default < `.env` < env var.
- Tekshir: `.env`siz server ishga tushadimi? (javob: yo'q, va bu yaxshi.)

## 15 Observability — samolyot qora qutisi
- O'xshatish: log = qora quti yozuvi, metrika = asboblar paneli, trace = uchish marshruti.
- Qoida: har log JSON, har qatorda `request_id`. Sir formatter'da yashiriladi.
- Xato: o'rtachaga qarash (p99 ga qara). Label'ga xom path yoki `user_id` qo'yish.
- Topilma: `Exception` handler middleware'dan tashqarida ishlaydi, `request_id` yo'qoladi.
- Tekshir: 500 javobidagi `requestId` bilan logdan qatorni topa olasanmi?

## 16 Graceful Shutdown — restoran yopilishi
- O'xshatish: eshikni yop (yangi mehmon yo'q), o'tirganlarni ovqatlantir, oshxonani tozala, chiroqni o'chir.
- Qoida: SIGTERM ushlanadi, SIGKILL yo'q. Resurs teskari tartibda yopiladi. Har qadamga muddat.
- Xato: uvicorn default cheksiz kutadi, K8s 30s da o'ldiradi. Docker shell form signalni yutadi.
- Topilma: uvicorn exit kodi 143; SIGTERM dan keyin API ichidagi worker yangi ish olaveradi.
- Tekshir: ish o'rtasida o'ldirilsa, broker'da qoladimi?

## Keyingi qadam
17-Backend xavfsizligi.
