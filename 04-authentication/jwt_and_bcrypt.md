# 04-Mavzu (qo'shimcha): JWT, Bcrypt, Access/Refresh

> **Falsafa**: Backend xavfsizligida ikkita oltin qoida bor:
> 1. Hech qachon mijozga (frontend/mobil ilovaga) ko'r-ko'rona ishonma.
> 2. Parollarni hech qachon shifrlama (encrypt qilma) — ularni faqat kuchli tuzlangan (Salted) bir tomonlama xeshlar (Bcrypt/Argon2) orqali saqla.

---

## 1. AuthN vs AuthZ — Aniq Farqi

* **Autentifikatsiya (Authentication - AuthN)**:
  - Savol: *"Sen kimsan?"*
  - Tekshirish: Foydalanuvchi o'z login va parolini yuboradi. Server uni tekshirib, shaxsini tasdiqlaydi.
* **Avtorizatsiya (Authorization - AuthZ)**:
  - Savol: *"Senga bu amalni bajarishga ruxsat bormi?"*
  - Tekshirish: Foydalanuvchi tizimga kirgan, lekin u boshqa birovning profilini o'chira oladimi yoki admin panelga kira oladimi?

---

## 2. Parollarni Xavfsiz Saqlash (Bcrypt va Salt)

```mermaid
flowchart LR
    A["Foydalanuvchi Paroli: 'SecretPass'"] --> B["Tasodifiy Tuz (Salt): 16 bayt"]
    B --> C["Bcrypt Algoritmi (Cost Factor = 12)"]
    C --> D["Bazadagi Xesh: '$2b$12$e8Y...f93kd84...'"]
```

### Nega oddiy MD5 yoki SHA-256 ishlatilmaydi?
1. **GPU Tezligi**: Zamonaviy videokartalar (GPU) sekundiga milliardlab SHA-256 xeshlarni tekshirib, 1 daqiqada parolni topib (Brute-force) oladi.
2. **Rainbow Tables**: Xakerlar tayyor xeshlar ro'yxatiga ega.
3. **Bcrypt Afzalligi**:
   - Har bir parolga avtomatik tasodifiy **Tuz (Salt)** qo'shadi.
   - Ataylab sekin ishlaydi (Cost Factor orqali protsessor yuklamasini boshqarish mumkin). Kuchli parolni topish juda qimmatga tushadi. Lekin `123456` kabi zaif parolni bcrypt ham qutqarmaydi: u lug'atdan tez topiladi.

---

## 3. Sessiyalar (Stateful) vs JWT (Stateless)

| Xususiyat | Sessiyalar (Session Cookies) | JWT (JSON Web Tokens) |
|---|---|---|
| **Holat (State)** | **Stateful** (Server/Redis xotirasida saqlanadi) | **Stateless** (Faqat mijozda saqlanadi) |
| **Tekshirish** | Har bir so'rovda ma'lumotlar bazasiga/Redisga murojaat | Server bazaga bormasdan, faqat imzoni (Signature) tekshiradi |
| **Bekor qilish (Revoke)** | Oson (Bazadagi sessiyani o'chirib yuborish kifoya) | Qiyin (Token muddati tugamaguncha amal qiladi) |
| **Qayerda qulay?** | Veb-saytlar, monolit (mobil ilovada ham ishlaydi) | Mikroxizmatlar, bir nechta servis bitta tokenni tekshirsa |

---

## 4. JWT Anatomiyasi (3 qism)

JWT token doim 2 ta nuqta bilan ajratilgan 3 qismdan iborat bo'ladi:
```text
Header.Payload.Signature
(eyJh...). (eyJu...). (SflK...)
```

1. **Header (Sarlavha)**: Qaysi algoritm ishlatilgan (masalan, `HS256`).
2. **Payload (Yuk / Ma'lumot)**: Foydalanuvchi ID raqami, roli, token muddati (`exp`).
3. **Signature (Raqamli Imzo)**:
   ```python
   HMAC_SHA256(Base64Url(Header) + "." + Base64Url(Payload), SECRET_KEY)
   ```
   Faqat backend biladigan `SECRET_KEY` bilan imzolanadi. Agar xaker token ichidagi `user_id`ni o'zgartirsa, imzo buziladi va server rad etadi!

---

## 5. ⚠️ JWT'dagi Eng Katta Xavf va Best Practice:

> **Xavf**: Agar xaker foydalanuvchining telefonidan tokenni o'g'irlab olsa nima bo'ladi? JWT serverda saqlanmagani uchun, uni osonlikcha bekor qilib bo'lmaydi!

### Sanoat Standarti (Best Practice):
* **Access Token (Qisqa muddatli)**: Bor-yo'g'i **15 daqiqa** yashaydi. Har bir API so'rovda ishlatiladi.
* **Refresh Token (Uzoq muddatli)**: **30 kun** yashaydi. Faqat yangi Access Token olish uchun ishlatiladi va ma'lumotlar bazasida saqlanadi. Foydalanuvchi telefonini yo'qotsa, bazadagi Refresh Token o'chirib tashlanadi!
