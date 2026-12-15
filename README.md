# Backend Dasturlash Asoslari (First Principles): To'liq Bosh Qo'llanma

Ushbu hujjat hozirgacha o'rganilgan barcha 6 ta mavzuni, ularning nazariyasini, kiberxavfsizlik qoidalarini va amaliy kodlarini jamlagan **bosh konspekt** hisoblanadi.

---

## 🗺️ Mundarija

1. [Loyiha Haqida va Ishga Tushirish Qo'llanmasi](#1-loyiha-haqida)
2. [01-Mavzu: HTTP va CORS](#2-01-mavzu-http-va-cors)
3. [02-Mavzu: Routing (Marshrutlash) va Radix Tree](#3-02-mavzu-routing-va-radix-tree)
4. [03-Mavzu: Serializatsiya va Deserializatsiya (JSON vs Protobuf)](#4-03-mavzu-serializatsiya-va-deserializatsiya)
5. [04-Mavzu: Autentifikatsiya va Avtorizatsiya (Bcrypt & JWT)](#5-04-mavzu-autentifikatsiya-va-avtorizatsiya)
6. [05-Mavzu: Validatsiya va DTO (Mass Assignment Himoyasi)](#6-05-mavzu-validatsiya-va-dto)
7. [06-Mavzu: Qatlamli Toza Arxitektura (Controller, Service, Repository, Middleware)](#7-06-mavzu-qatlamli-toza-arxitektura)

---

## 1. Loyiha Haqida

* **Loyiha Joylashuvi:** `/Users/abdurahim21kjigmail.com/Development/backend-first-principles`
* **Ishlatilgan Texnologiyalar:** Python 3.9+, FastAPI, Uvicorn, Pydantic, PyJWT, Bcrypt, HTTPX, Requests.
* **Asosiy Falsafa:** Shunchaki freymvorkni ko'r-ko'rona yodlamay, uning ostidagi tub mexanizmlarni (soketlar, daraxt algoritmlari, baytlar oqimi, kriptografiya) tushunish.

### Terminalda Virtual Muhitni Faollashtirish:
```bash
cd /Users/abdurahim21kjigmail.com/Development/backend-first-principles
source .venv/bin/activate
```

---

## 2. 01-Mavzu: HTTP va CORS

📁 **Fayllar:**
* [01-http-and-cors/README.md](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/01-http-and-cors/README.md)
* [01-http-and-cors/raw_http_server.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/01-http-and-cors/raw_http_server.py) — Hech qanday freymvorksiz sof TCP soket server.
* [01-http-and-cors/fastapi_cors_server.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/01-http-and-cors/fastapi_cors_server.py) — FastAPI CORS middleware.

### Asosiy Mohiyat:
1. **HTTP Baytlar Oqimi:** HTTP matn ko'rinishida TCP soket orqali uzatiladi. Har bir so'rov `METHOD PATH HTTP/1.1\r\n` bilan boshlanadi va ikki karra `\r\n\r\n` (CRLF) orqali sarlavhalar tanadan (Body) ajratiladi.
2. **CORS (Cross-Origin Resource Sharing):** 
   - Server emas, **Brauzer** tomonidan boshqariladigan himoya mexanizmi (SOP - Same Origin Policy).
   - Flutter / iOS / Android kabi mobil ilovalar brauzer sandbox ichida ishlamagani uchun CORS xatosiga uchramaydi.
3. **Preflight `OPTIONS` So'rovi:** Brauzer asosiy `POST/PUT` so'rovidan oldin ruxsat so'rab yuboradigan so'rov. Unga hech qachon token talab qilinmaydi, doim `204 No Content` bilan ruxsat berilishi shart.
4. **Production Best Practice:** `allow_origins=["*"]` qilib qo'yish xavfli. Real hayotda faqat o'zimizning rasmiy domenlarimiz yozilgan **Oq Ro'yxat (Whitelist)** ishlatiladi.

---

## 3. 02-Mavzu: Routing va Radix Tree

📁 **Fayllar:**
* [02-routing/README.md](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/02-routing/README.md)
* [02-routing/radix_router.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/02-routing/radix_router.py) — O'zimiz noldan yozgan Radix Trie router.
* [02-routing/benchmark.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/02-routing/benchmark.py) — Radix Tree vs Regex tezlik testi (~66 baravar tezroq!).
* [02-routing/standard_response_pattern.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/02-routing/standard_response_pattern.py) — Sanoat standarti: Yagona Response Qolipi.

### Asosiy Mohiyat:
1. **Linear Regex O(N) Muammosi:** Agar loyihada 500 ta route bo'lsa, har bir so'rovda 500 ta regex tekshiriladi va server qiziydi.
2. **Radix Tree (Prefix Trie) O(K):** Yo'llar segmentlarga bo'linib daraxt qilib saqlanadi. Qidirish tezligi yo'llar soniga emas, faqat URL chuqurligiga bog'liq bo'ladi.
3. **Statik vs Dinamik Yo'llar Qoidasi:** Statik yo'llar (`/users/me`) doimo dinamik yo'llardan (`/users/{user_id}`) TEPADA turishi shart.
4. **Yagona Response Standarti (Unified Envelope):** Flutter uchun barcha javoblar bir xil formatda qaytariladi:
   `{"success": true, "message": "...", "data": {...}, "error": null}`.

---

## 4. 03-Mavzu: Serializatsiya va Deserializatsiya

📁 **Fayllar:**
* [03-serialization/README.md](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/03-serialization/README.md)
* [03-serialization/compare_json_vs_protobuf.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/03-serialization/compare_json_vs_protobuf.py) — 57% hajm tejalishi va 3.1x tezlik isboti.
* [03-serialization/fastapi_serialization.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/03-serialization/fastapi_serialization.py) — Maxfiy ma'lumotlarni yashirish va camelCase konvertatsiyasi.

### Asosiy Mohiyat:
1. **Serializatsiya:** Xotiradagi (RAM) obyektni tarmoq simidan o'tadigan ketma-ket baytlar oqimiga aylantirish.
2. **Deserializatsiya:** Tarmoqdan kelgan baytlarni o'qib, yana tilning o'z obyekti (Class/Model) ko'rinishida tiklash.
3. **JSON vs Protobuf (Binary):**
   - JSON harflardan iborat bo'lgani uchun ortiqcha joy oladi (`"is_admin": true` = 16 bayt).
   - Protobuf kalit nomlarini yubormaydi, faqat raqamli teglarni yuboradi (atigi 2 bayt).
4. **Flutter Integratsiyasi:** Python'dagi `snake_case` maydonlar Pydantic'ning `alias_generator=to_camel` orqali avtomatik Flutterbop `camelCase` qilib beriladi.

---

## 5. 04-Mavzu: Autentifikatsiya va Avtorizatsiya

📁 **Fayllar:**
* [04-auth/README.md](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/04-auth/README.md)
* [04-auth/jwt_from_scratch.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/04-auth/jwt_from_scratch.py) — Sof Python kriptografiyasi orqali noldan yozilgan JWT.
* [04-auth/fastapi_auth_production.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/04-auth/fastapi_auth_production.py) — Bcrypt + JWT + RBAC (Role-based Access Control).

### Asosiy Mohiyat:
1. **AuthN vs AuthZ:**
   - AuthN (Autentifikatsiya): *"Sen kimsan?"* (Login va parol orqali shaxsni aniqlash).
   - AuthZ (Avtorizatsiya): *"Senga ruxsat bormi?"* (Rol: `member` yoki `admin`).
2. **Nega parollar shifrlanmaydi (encrypt qilinmaydi)?**
   - Chunki shifrlash ikki tomonlama bo'lib, kalit o'g'irlansa parollar fosh bo'ladi.
   - Parollar FAQAT bir tomonlama xeshlanadi (**Bcrypt va tasodifiy Salt**).
3. **JWT Anatomiyasi:** `Header.Payload.Signature`.
   - Agar xaker tokendagi rolni `admin` deb o'zgartirsa, HMAC-SHA256 imzosi buziladi va server so'rovni darhol rad etadi.
4. **Token Strategiyasi:** Qisqa muddatli Access Token (15 daqiqa) + Bazada saqlanadigan Refresh Token (30 kun).

---

## 6. 05-Mavzu: Validatsiya va DTO

📁 **Fayllar:**
* [05-validation/README.md](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/05-validation/README.md)
* [05-validation/mass_assignment_demo.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/05-validation/mass_assignment_demo.py) — Mass Assignment hujumi va DTO himoyasi.
* [05-validation/fastapi_validation_production.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/05-validation/fastapi_validation_production.py) — O'zbekiston telefon raqamlari regexi va XSS tozalash.

### Asosiy Mohiyat:
1. **DTO (Data Transfer Object):** Foydalanuvchi kiritishi MUMKIN bo'lgan maydonlarni qat'iy cheklovchi oq ro'yxat.
2. **Mass Assignment Xavfi:** Xaker ro'yxatdan o'tishda `is_admin: true` yoki `balance: 1000000` yuborishi. DTO ishlatilsa, ruxsat etilmagan maydonlar eshikdayoq bloklanadi (`extra="forbid"`).
3. **Mantiqiy Qallobliklar:** Mahsulot soniga `-5` kiritib pul o'g'irlash. Bunga qarshi `Field(gt=0)` shart qo'yiladi.
4. **XSS Tozalash (Sanitization):** Foydalanuvchi kiritgan `<script>` kabi zararli teglarni HTML belgilarga aylantirib zararsizlantirish (`html.escape`).

---

## 7. 06-Mavzu: Qatlamli Toza Arxitektura

📁 **Fayllar:**
* [06-architecture/README.md](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/06-architecture/README.md)
* [06-architecture/layered_bank_example.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/06-architecture/layered_bank_example.py) — Controller, Service, Repository, Middleware bank xizmati.
* [06-architecture/test_without_db.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/06-architecture/test_without_db.py) — Bazasiz 1 millisekundda testlash (Mocking & Dependency Injection).

### Asosiy Mohiyat:
1. **Controller (Eshikbon):** Faqat HTTP so'rovlar, DTO tekshiruvi va status kodlar bilan ishlaydi. SQL yozmaydi!
2. **Service (Mantiq / Aql):** Loyihaning barcha qoidalari va hisob-kitoblari shu yerda yashaydi. HTTP nimaligini bilmaydi!
3. **Repository (Omborchi):** Faqat ma'lumotlar bazasi bilan gaplashadi (`SELECT`, `INSERT`, `UPDATE`).
4. **Middleware (Nazoratchi):** Barcha so'rovlar kelganda va ketayotganda ishlaydigan filtr (masalan: vaqtni o'lchash `X-Response-Time-Ms`).
5. **Dependency Injection Afzalligi:** Qatlamlar ajratilgani tufayli, og'ir ma'lumotlar bazasisiz ham butun biznes mantiqni 1 millisekundda unit test qilib tekshirib olish mumkin.

---

## 8. 07-Mavzu: Ma'lumotlar Bazasi va Connection Pooling

📁 **Fayllar:**
* [07-database/README.md](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/07-database/README.md)
* [07-database/connection_pool_demo.py](file:///Users/abdurahim21kjigmail.com/Development/backend-first-principles/07-database/connection_pool_demo.py) — ACID Tranzaksiya Rollback va Connection Pool sinovi.

### Asosiy Mohiyat:
1. **RAM vs Disk:** RAM tez, ammo bevafo (chiroq o'chsa hammasi yo'qoladi). Disk (PostgreSQL) sekinroq, ammo mustahkam.
2. **ACID Qonunlari:**
   - **Atomicity (Yaxlitlik):** Yo hamma qadam bajariladi, yoki xatolik bo'lsa barchasi orqaga qaytariladi (`ROLLBACK`). Pul havoda yo'qolib qolmaydi.
   - **Consistency:** Bazadagi qoidalar buzilmaydi.
   - **Isolation:** Minglab odamlar bir vaqtda kirsa ham bir-biriga xalaqit bermaydi.
   - **Durability:** Saqlangan ma'lumot server portlab ketsa ham o'chmaydi.
3. **Connection Pooling (Ulanishlar Hovuzi):**
   - Bazaga har safar yangi TCP ulanish ochish sekin (100ms).
   - Oldindan 20 ta ochiq ulanish tayyorlab qo'yiladi (Hovuz).
   - Agar dasturchi ulanishni hovuzga qaytarishni unutsa (Connection Leak), ulanishlar tugab, foydalanuvchiga **`504 Gateway Timeout`** chiqadi!
4. **Indekslar (B-Tree):** 1,000,000 ta qatordan bitta odamni qidirishda, butun jadvalni o'qib chiqish (Sequential Scan) o'rniga, daraxt indeksi orqali **0.001 soniyada** topib beradi.

---

## 🚀 Istalgan Serverni Ishga Tushirish:

Har qanday mavzuni ishga tushirish uchun terminalda quyidagi buyruq beriladi:

```bash
# 02-Mavzu (Standard Response):
python 02-routing/standard_response_pattern.py

# 04-Mavzu (Auth & JWT):
python 04-auth/fastapi_auth_production.py

# 06-Mavzu (Banking Service):
python 06-architecture/layered_bank_example.py

# 07-Mavzu (Database & Pool Demo):
python 07-database/connection_pool_demo.py
```

Har bir server ishga tushgach, interaktiv Swagger hujjatini ochish:
👉 **`http://127.0.0.1:8000/docs`**
