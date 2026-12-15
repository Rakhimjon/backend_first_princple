# 15-Mavzu: Logging va Observability

Manba: [15 Logging & Observability](https://backend-from-first-principle.vercel.app/15-logging-and-observability/)

## 0. 5 qatorda mohiyat
1. **Log** — "nima bo'ldi?". Bitta hodisa haqida batafsil yozuv.
2. **Metrika** — "qanchalik tez-tez, qanchalik sekin?". Raqamlar vaqt bo'yicha.
3. **Trace** — "so'rov qayerdan qayerga bordi va qayerda to'xtab qoldi?".
4. Uchalasini bitta `request_id` / `trace_id` bog'laydi. Bu bo'lmasa, 3 ta alohida, foydasiz ma'lumot oqimi qoladi.
5. Kecha soat 2 da, qo'lingizda faqat log bor. Shu holatda muammoni topa olasizmi? O'lchov shu.

Mobil ilovadagi o'xshashi: Crashlytics (xato + stack), Analytics (hodisalar soni), Xcode Instruments (qayerda vaqt ketdi). Backend'da bularning hammasini o'zingiz qurasiz.

---

## 1. Log darajalari
| Daraja | Qachon | Misol |
|---|---|---|
| DEBUG | faqat dev'da, batafsil | SQL so'rov matni, keshda topilmadi |
| INFO | oddiy muvaffaqiyatli ish | `order_created`, `request_completed` |
| WARNING | kutilmagan, lekin ishlayapti | noto'g'ri parol, sekin tashqi API |
| ERROR | ish bajarilmadi, e'tibor kerak | 500, DB ulanishi uzildi |

Production'da daraja INFO, development'da DEBUG. DEBUG production'da yoqilsa: log hajmi 10–100 barobar oshadi (pul), so'rov body'si logga tushadi (xavf).

## 2. Strukturali log (JSON)
```json
{"timestamp": "2026-12-15T11:53:35Z", "level": "info", "message": "order_created",
 "service": "orders-api", "environment": "production",
 "request_id": "req_a1b2c3", "trace_id": "4bf92f35...", "span_id": "00f067aa...",
 "order_id": "ord_9f2a", "quantity": 2, "card_number": "***"}
```
- `message` — qisqa, o'zgarmas hodisa nomi (`order_created`). Unga son yopishtirilmaydi: `"Order 42 created"` emas.
- Qiymatlar alohida maydonlarda turadi. Shunda log tizimida `quantity > 10` deb qidirish mumkin. Matndan sonni regex bilan sug'urib olish format birinchi marta o'zgarganda buziladi.

### Hech qachon logga yozilmaydi
Parol, token, `Authorization` header, cookie, karta raqami, pasport ma'lumoti.

Himoya bir qatorda emas, formatter'da: `redact()` ma'lum kalitlarni har doim `***` qiladi. Dasturchi unutsa ham sir chiqmaydi.

Email va telefon ham shaxsiy ma'lumot (PII). Ularni logga yozish qonun bilan cheklangan bo'lishi mumkin (GDPR). `user_id` yetarli.

## 3. request_id va trace
```
Mobil ilova ──X-Request-ID: req_1──▶ API ──traceparent: 00-<trace>-<span>-01──▶ Payment servis
```
- **request_id**: mijoz yuboradi yoki birinchi server yaratadi. Javob header'ida qaytadi. Foydalanuvchi "xato chiqdi" desa, ilova shu id'ni ko'rsatadi va siz logdan aynan shu qatorni topasiz.
- **traceparent** (W3C standarti): `00-` + 32 hex `trace_id` + `-` + 16 hex `span_id` + `-01`. Har servis `trace_id`ni saqlab qoladi va o'z `span_id`sini yaratadi. Natijada daraxt hosil bo'ladi: qaysi qadam qancha vaqt olgani ko'rinadi.
- **contextvars**: middleware `request_id`ni kontekstga qo'yadi. Service esa uni parametr sifatida olmasdan logga yozadi. Shuning uchun Service HTTP haqida hech narsa bilmaydi.

## 4. Metrika (Prometheus)
| Tur | Ma'nosi | Misol |
|---|---|---|
| Counter | faqat o'sadi | `http_requests_total`, `orders_created_total` |
| Gauge | ko'tariladi va tushadi | `db_connections_open`, navbat uzunligi |
| Histogram | taqsimot (bucket'lar) | `http_request_duration_seconds` |

**O'rtacha qiymat yolg'on gapiradi.** 98 ta so'rov 40ms, 2 tasi 2s bo'lsa, o'rtacha 81ms chiqadi va hammasi yaxshi ko'rinadi. Aslida p99 = 2.5s: har 100 foydalanuvchidan biri 2 soniya kutgan. Shuning uchun histogram va p95/p99 ishlatiladi.

**Kardinallik.** Label'ga xom path qo'yilsa (`/v1/orders/42`, `/v1/orders/43`...), har id uchun yangi seriya ochiladi. 1 mln buyurtma 1 mln seriya degani, Prometheus xotirasi to'ladi. Label'ga route shabloni (`/v1/orders/{order_id}`) qo'yiladi.

## 5. Alert: nimaga signal berish
4 ta oltin signal (Google SRE): **Latency, Traffic, Errors, Saturation**.
- Foydalanuvchi sezadigan narsaga alert qo'yiladi: 5xx ulushi > 5%, p99 > 2s.
- Sabablarga emas: CPU 70% bo'lishi o'z-o'zidan muammo emas.
- Har alert'da runbook havolasi bo'ladi: "bu alert kelsa, nima qilish kerak".

## 6. Arxitektura (`fastapi_observability.py`)
```
so'rov ─▶ middleware: request_id + trace_id -> contextvars, vaqt o'lchash
              │
              ▼
          Controller ─▶ Service: log_event("order_created", ...)  ← request_id avtomatik
              │
              ▼
          middleware: request_completed log + metrika + javob header'lari
              │ istisno bo'lsa: ERROR log + stack (faqat logga), mijozga requestId
```

## 7. Ataylab qilinmagan
- **OpenTelemetry SDK yo'q.** U 6–8 ta paket qo'shadi va ishlashi uchun Collector va Jaeger yoki Tempo kerak. Bu yerda `traceparent` qo'lda o'qiladi va uzatiladi, mexanizm shu. OTel 21-bobda (Docker), haqiqiy collector bilan qo'shiladi.
- **structlog yo'q.** Standart `logging` + 30 qatorlik formatter yetadi.
- **Log sampling va saqlash muddati yo'q.** Bular infratuzilmada sozlanadi (Loki, Datadog).

## 8. Saytdagi xatolar (tanqid)
| Saytda | Muammo |
|---|---|
| "Har bir logda" deb ko'rsatilgan JSON'da `message`, `environment` bor. Kod esa `msg`, `event`, `env` chiqaradi | Hujjat va kod mos emas |
| `request_id` "eng muhim" deyiladi, lekin hech bir middleware uni o'rnatmaydi, header nomi ham yo'q | Asosiy amaliyot ko'rsatilmagan |
| Misol `traceparent: 00-abc123-span001-01` | W3C formati bo'yicha yaroqsiz (32 va 16 hex kerak). `raw_observability.py` buni isbotlaydi |
| "Head sampling 10%" va "xatolarni hech qachon sample qilma" | Zid: head sampling xatolarning ham 90% ini tashlaydi. Faqat tail sampling hammasini saqlaydi |
| Jadvalda label `status_code`, kod va alert'da `status` | Nomuvofiq |
| `db_connections_max` alert'da bor, hech qayerda e'lon qilinmagan | Alert ishlamaydi |
| p99 alert `sum by (le)`siz | Servis bo'yicha bitta p99 emas, har route uchun alohida qator chiqadi |
| Loki misolida `{user_id="42"}` label | Prometheus uchun ogohlantirilgan kardinallik muammosi bu yerda takrorlangan |
| "Prometheus odatda 15s" | Standart qiymat 1 daqiqa. 15s ko'p tarqalgan sozlama, default emas |
| "FATAL logdan keyin jarayon to'xtaydi" | Faqat Go `zap`da. Python `CRITICAL` jarayonni to'xtatmaydi |
| Go misolida `user.id` auth middleware'dan **oldin** o'qiladi | Doim bo'sh qiymat |

Tekshirib ko'rilgan va to'g'ri chiqqan joy: saytdagi Python misoli route shablonini `request.scope["route"]` orqali oladi. Bu FastAPI'da haqiqatan ishlaydi (`/v1/orders/{order_id}` qaytadi).

## 9. Bu bobni yozishda topilgan xato
Birinchi versiyada 500 xatosi `@app.exception_handler(Exception)` bilan ushlangan edi. Test o'tdi, lekin bu test kuchsiz edi.

Sabab: Starlette'da umumiy `Exception` handler middleware'dan **tashqarida** ishlaydi. U ishga tushganda `request_id` kontekstdan allaqachon o'chirilgan bo'ladi. Natijada mijoz `requestId: "-"` olardi va javobda `X-Request-ID` header yo'q edi.

Endi xato middleware ichida ushlanadi. Test aniq qiymatni tekshiradi: `req_shikoyat` header'da ham, javobda ham, logda ham bir xil bo'lishi kerak.

Saboq: test "ikkala tomon teng" deb tekshirsa, ikkala tomon bir xil **noto'g'ri** bo'lishi ham mumkin. Kutilgan aniq qiymatni tekshiring.

## 10. Fayllar
1. `raw_observability.py` — kutubxonasiz: JSON log, daraja filtri, redaction, counter, histogram, p99 va o'rtacha, kardinallik, `traceparent` va span daraxti. `python raw_observability.py`
2. `fastapi_observability.py` — orders API: JSON log, contextvars, `traceparent`, Prometheus `/metrics`. `uvicorn fastapi_observability:app`
3. `test_breaks.py` — 10 test: har qator JSON, `request_id` Service logiga yetadi, trace saqlanadi, buzuq `traceparent` serverni yiqitmaydi, karta raqami logda yo'q, 500 stack faqat logda, DEBUG yashiringan, kardinallik, metrikalar.

## 11. Vazifa
1. Serverni ishga tushiring va `curl -i http://127.0.0.1:8000/v1/boom` yuboring. Javobdagi `X-Request-ID`ni oling va terminaldagi logdan shu qatorni toping.
2. `/v1/orders/1`, `/v1/orders/2`, `/v1/orders/3` ga so'rov yuboring. Keyin `/metrics`ni oching. Nechta `http_requests_total` qatori bor va nega?
3. `OrderService.create`ga `email` parametrini qo'shing va logga yozing. Keyin uni `SENSITIVE`ga qo'shmasdan nima bo'lishini ko'ring. Bu qaror qayerda qabul qilinishi kerak?

## 12. O'zingni tekshir
1. Nega `message` maydoniga `f"Order {id} created"` yozilmaydi?
2. O'rtacha javob vaqti 80ms, lekin foydalanuvchilar sekinlikdan shikoyat qilyapti. Qaysi metrikaga qaraysiz?
3. Nega Prometheus label'ida `user_id` bo'lmaydi?
4. Service `request_id`ni parametr sifatida olmaydi, lekin logda u bor. Qanday?
