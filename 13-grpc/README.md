# 13-Mavzu: gRPC — Telefon Qo'ng'irog'i (sekin, sodda)

> **Cheklov:** bu bob haqiqiy gRPC emas. `grpcio`, `.proto` fayl va HTTP/2 yo'q. Mexanizm (shartnoma, ramka, 4 shakl, deadline) oddiy Python va FastAPI bilan simulyatsiya qilingan.

## 1. Bir jumlada
REST = manzilga xat (`GET /users/42`). gRPC = funksiyaga qo'ng'iroq (`GetUser(42)`). Ichki servislar uchun tezroq.

## 2. 3 ustun
1. **Shartnoma:** `.proto` da yoziladi, kod generatsiya bo'ladi. `id` str kelsa eshikda yiqiladi (Strict).
2. **Binary:** JSON matn emas, bayt. Chegara uchun `[uzunlik][bayt]` ramka.
3. **HTTP/2:** bir yo'lda ko'p qo'ng'iroq + uzluksiz oqim.

## 3. 4 shakl (ko'rindi)
- unary: 1->1 (`GetUser`).
- server-stream: 1->ko'p (3 order bo'lib-bo'lib).
- client-stream: ko'p->1 (yig'indi).
- bidi: ko'p<->ko'p (chat echo).

## 4. Production qoidalari
1. Deadline shart: mijoz abadiy kutmaydi.
2. Interceptor = middleware (log, auth, metrika).
3. Tashqariga REST/JSON, ichkariga gRPC/binary.
4. mTLS: servislar bir-birini tanishi shart (eslatma).
5. Haqiqiy gRPC HTTP status emas, o'z kodlarini ishlatadi: `NOT_FOUND` (yo'q), `INVALID_ARGUMENT` (shartnoma buzildi), `DEADLINE_EXCEEDED`. Bu simulyatsiyada ular `404`/`422` bilan ko'rsatilgan.

## 5. Fayllar
1. `raw_grpc.py` — shartnoma + frame + 4 shakl + deadline.
2. `fastapi_grpc.py` — RPC endpoint + streaming.
3. `test_breaks.py` — 7 test PASS.

## 6. Qayta tushuntir
Tashqariga pochta, ichkariga telefon. Shartnoma buzilsa qo'ng'iroq ulanmaydi.

Verify: `id:"42"` yubor — 422 chiqadimi? Streamda 3 qator keldimi?
