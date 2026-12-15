# 04-Mavzu: Auth — Kimsan va Nima Mumkin (juda sodda)

## 1. Bir jumlada
- **Authentication (kirish):** sen kimsan? (login)
- **Authorization (ruxsat):** senga nima mumkin? (adminmi, usermi)

O'xshatish:
- **Session = mehmonxona kaliti.** Eshik (server) daftarda tekshiradi. Kalit yo'qolsa daftarni o'chiramiz.
- **JWT = muhrlangan xat.** Qarovul muhrni tekshiradi, daftar kerak emas. Muhr buzilsa xat soxta.

## 2. Parol (eng muhim)
Hech qachon ochiq saqlama. `raw_auth.py` da:
- Har parolga tasodifiy `salt` + 100k takror (PBKDF2). Bir xil parol -> boshqa hash.
- Tekshirishda `hmac.compare_digest` (oddiy `==` vaqt bilan bilinadi).

Noto'g'ri: `db.password == "1234"`, logga yozish, frontendga qaytarish.

## 3. JWT qo'lda (3 qism)
```
header.payload.signature
```
- header: `{"alg":"HS256"}`
- payload: `{"sub":99,"role":"admin","exp":...}` — `exp` shart, bo'lmasa o'lmas token.
- signature: `HMAC(SECRET, header.payload)` — muhr.

3 hujum va himoya (kodda ko'rsatilgan):
1. **Soxta imzo** -> `401`. Bir harf o'zgarsa muhr sinadi.
2. **O'lgan token (`exp`)** -> `401`. Vaqt o'tsa qayta login.
3. **`alg=none`** -> rad et. Server faqat `HS256` qabul qiladi.

## 4. RBAC (rol)
```python
user -> read
admin -> read, delete
```
`require("delete")` eshikda turadi. User kirsa `403`, admin kirsa o'tadi.

## 5. Production qoidalari (`fastapi_auth.py`)
1. Qaysi biri xato ekanini aytma: `login yoki parol xato` (hacker username topolmaydi).
2. `role=admin` ni so'rov bilan berma — `403`. Adminni qo'lda berasan.
3. Token yo'q -> `401`, rol yetmasa -> `403`. Farqni bil.
4. **Darsdagi topilma:** JSON body da `StrictInt` (coercion yopiladi), path da oddiy `int` (path stringdan keladi, Strict 422 beradi).

## 6. Fayllar
1. `raw_auth.py` — hash + JWT qo'lda + session dict + RBAC. Ishga tushir, ko'z bilan ko'r.
2. `fastapi_auth.py` — register/login/me/delete. Tashqi jwt kutubxona yo'q.
3. `test_breaks.py` — 8 test, hammasi PASS (soxta imzo, o'lgan, 403, admin).
4. `jwt_from_scratch.py` — JWT ni faqat `hmac` + `base64` bilan yasash.
5. `fastapi_auth_production.py` — bcrypt + PyJWT + RBAC. Kalit `JWT_SECRET_KEY` env var'dan (14-bob), berilmasa server ishga tushmaydi. Ishga tushirish: `cp .env.example .env`, kalitni almashtiring, `uvicorn fastapi_auth_production:app`.
   - Ro'yxatdan o'tishda `role` maydoni yo'q: hamma `member`. Admin faqat qo'lda beriladi.
   - `test_production.py` — 7 test: kalitsiz/qisqa kalit bilan start yo'q, kalit almashsa eski token 401, kalit javobda yo'q, o'ziga admin berish 422.
6. `jwt_and_bcrypt.md` — bcrypt, session vs JWT, access/refresh token batafsil.

## 7. Qayta tushuntir (eslab qol)
- Kirish = muhr tekshir (401 bo'lmasa).
- Ruxsat = rol tekshir (403 bo'lmasa).
- Parol = hash, token = exp, admin = qo'lda.

Verify savoli: JWT ni server qanday o'ldiradi, agar server hech narsa eslamasa? (javob: qisqa exp + refresh + qora ro'yxat / versiya)
