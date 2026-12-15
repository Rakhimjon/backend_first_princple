# 09-Mavzu: Navbat — Og'ir Ishni Fondaga (juda sodda)

## 1. Bir jumlada
Sekin ishni (email, rasm, hisobot) so'rov ichida qilma. Lenta (queue) ga qo'y, `202` qaytar, oshpaz (worker) fonda pishiradi.

## 2. Ko'z bilan ko'rgan raqamlar (`raw_queue.py`)
- Dublikat qog'oz 1 marta pishdi (urinish=1, 2 emas) — idempotent.
- 2 marta yiqilib 3-chida turdi (urinish=3) — retry + backoff (0.1, 0.2...).
- 3 marta kuygani DLQ ga tushdi, lenta to'xtamadi.

## 3. Production qoidalari
1. So'rov tez (`202`), ish sekin (fon). Mijoz kutmaydi.
2. `task_id` + `Idempotency-Key` — 2 marta bosilsa 1 ish.
3. Retry faqat vaqtincha xatoda (tarmoq, 503). `422` ni qayta urinma — baribir yiqiladi.
4. Backoff shart: darhol urinsang DB ni o'ldirasan.
5. Zaharli xabar (poison) ni DLQ ga sol, lentani to'xtatma.
6. Holatni so'ra: `queued -> processing -> done/failed`.

## 4. Fayllar
1. `raw_queue.py` — worker thread + retry + DLQ + idempotent.
2. `fastapi_queue.py` — POST 202 + GET status + Idempotency-Key.
3. `test_breaks.py` — 6 test PASS: 202, deduplikatsiya, retry, poison, 422, 404.

## 5. Qayta tushuntir
Ofitsiant yozadi, oshpaz pishiradi, kuygani axlatga, qog'oz takror bo'lsa 1 marta.

Verify: bir xil `Idempotency-Key` bilan 2 marta POST qil — `task_id` bir xilmi?
