# 17-Mavzu: Backend xavfsizligi

Manba: [17 Backend Security](https://backend-from-first-principle.vercel.app/17-backend-security/)

## 0. 5 qatorda mohiyat
1. Deyarli har bir hujumning sababi bitta: foydalanuvchidan kelgan ma'lumot **kod** yoki **ishonchli** deb qabul qilinadi.
2. Injection (SQL, shell, HTML): ma'lumot va kodni alohida yuboring. Satrlarni ulamang.
3. Autentifikatsiya: parolni tuz bilan sekin xeshlang, login javobi hech narsani oshkor qilmasin, urinishlar sonini cheklang.
4. Avtorizatsiya: "kirganmi?" tekshiruvi yetmaydi. "Bu obyekt **uniki**mi?" (BOLA) va "bu funksiya **unga ruxsat etilgan**mi?" (BFLA) ham tekshiriladi.
5. Bitta himoya yetmaydi (defence in depth). Har qatlam bitta qatlam buzilgan holat uchun turadi.

Mobil ilovadagi o'xshashi: tokenni `UserDefaults`da emas, `Keychain`da saqlaysiz. Brauzerda bunga `HttpOnly` cookie mos keladi, `localStorage` esa `UserDefaults`ga o'xshaydi: uni sahifadagi har qanday JS o'qiy oladi.

---

## 1. Injection: ma'lumot kod bo'lib qoladi
| Tur | Zaif | Xavfsiz |
|---|---|---|
| SQL | `f"... WHERE email = '{email}'"` | `execute("... WHERE email = ?", (email,))` |
| Shell | `subprocess.run(f"ffmpeg -i {name}", shell=True)` | `subprocess.run(["ffmpeg", "-i", name])` |
| HTML (XSS) | foydalanuvchi matnini HTML'ga xom qo'yish | chiqishda escape (Jinja2, React buni default qiladi) |
| NoSQL | `{"email": body["email"]}`, bu yerga `{"$ne": null}` kelishi mumkin | turini tekshirish (Pydantic `str`) |

`raw_security.py` buni amalda ko'rsatadi: `' OR '1'='1' --` payload'i parolsiz 2 foydalanuvchini qaytardi. `; echo PWNED` esa 2-buyruq bo'lib bajarildi.

Argumentlar ro'yxati shell injection'ni to'xtatadi, lekin **argument injection**ni to'xtatmaydi. `-` bilan boshlangan qiymat dastur uchun flag bo'lib qoladi (`echo -n` demosi). Yechim: fayl nomini tekshiring yoki undan oldin `--` qo'ying.

SQL'da yana bir qatlam bor: ilovaning DB foydalanuvchisiga faqat `SELECT/INSERT/UPDATE/DELETE` huquqini bering. `DROP` va `ALTER` faqat migratsiya foydalanuvchisida bo'lsin.

## 2. Parol saqlash
| Usul | Muammo |
|---|---|
| ochiq matn | baza o'g'irlansa, hamma parol tayyor. Odamlar parolni boshqa saytlarda ham ishlatadi |
| `sha256(parol)` | bir xil parolning xeshi ham bir xil: rainbow table. GPU sekundiga milliardlab xesh hisoblaydi |
| tuz + sekin xesh (argon2id, bcrypt, scrypt, pbkdf2) | har parol alohida buziladi va har urinish qimmat |

O'lchov (`raw_security.py`): 1 ta sha256 ~0.4 mks, pbkdf2 (200k iteratsiya) ~60 ms. Farq ~150 000 marta.

Production'da `bcrypt` ishlatildi, chunki u 04-bobdan beri o'rnatilgan. Yangi loyihada `argon2id` (`argon2-cffi`) afzal. **bcrypt tuzog'i:** parol 72 baytdan uzun bo'lsa, `bcrypt` 5.0 `ValueError` beradi va server 500 qaytaradi. Kirill harfi 2 bayt. Shuning uchun 40 ta "ш" harfi 80 bayt bo'ladi. Pydantic'da tekshiruv bor, natija 422.

## 3. Login javobi hech narsani oshkor qilmasin
Hujumchi avval "qaysi email ro'yxatdan o'tgan?" degan savolga javob izlaydi. Javobni uch joydan olishi mumkin:

| Qayerdan oshkor bo'ladi | Himoya |
|---|---|
| xabar: "foydalanuvchi topilmadi" yoki "parol xato" | bitta matn: `invalid email or password` |
| **vaqt:** yo'q email uchun xesh hisoblanmaydi, javob 1 ms da keladi | yo'q email uchun ham `DUMMY_HASH` tekshiriladi |
| bloklash: faqat bor emaillar 5 xatodan keyin 429 oladi | yo'q email uchun ham xatolar sanaladi |

O'lchov: `login_leaky` funksiyasida bor email 60 ms, yo'q email 0.0 ms. `login_constant`da ikkalasi ham 60 ms.

## 4. Sessiya va cookie
- Sessiya ID: `secrets.token_urlsafe(32)`, ya'ni 256 bit CSPRNG. `random` moduli bashorat qilinadi.
- `HttpOnly`: `document.cookie` uni o'qiy olmaydi. XSS bo'lsa ham sessiya o'g'irlanmaydi.
- `Secure`: cookie faqat HTTPS orqali yuboriladi. **Tuzoq:** lokal `http://localhost`da cookie qaytib kelmaydi va login "ishlamaydi". Lokal ishlashda `COOKIE_SECURE=0` qo'ying. Testda `base_url="https://testserver"` ishlatilgan.
- `SameSite=Strict`: boshqa saytdan kelgan so'rovga cookie qo'shilmaydi. Bu CSRF himoyasi.
- Stateful sessiyaning afzalligi: logout qilinsa, sessiya **darhol** bekor bo'ladi. JWT esa muddati tugaguncha amal qiladi (04-bob, `jwt_and_bcrypt.md`).

## 5. Rate limiting: uch qatlam
| Qatlam | Bizda | Nimani to'xtatadi | Qanday chetlab o'tiladi |
|---|---|---|---|
| IP bo'yicha | 10 urinish/daqiqa, token bucket | bitta mashinadan brute-force | botnet, ko'p IP |
| akkaunt bo'yicha | 15 daqiqada 5 xato bo'lsa, blok | bitta akkauntni buzish | password spray: bitta parol, ko'p akkaunt |
| global | yo'q (README'da) | botnet hujumi | — |

**IP qayerdan olinadi?** `X-Forwarded-For` header'ini mijoz o'zi yozadi. Unga ishonsangiz, hujumchi har so'rovda header'ni almashtiradi va limit ishlamaydi. Biz `request.client.host`ni, ya'ni TCP manzilni olamiz. Proxy ortida faqat **o'z** proxy'ingiz qo'ygan qiymatga ishoning: `uvicorn --proxy-headers --forwarded-allow-ips=<proxy IP>`. Bu 18-bob mavzusi.

Limitlar xotirada saqlanadi, shuning uchun faqat bitta instance uchun ishlaydi. 3 ta instance bo'lsa, haqiqiy limit 3 barobar oshadi. Production'da Redis kerak (09-bob).

## 6. Avtorizatsiya: BOLA va BFLA
| | Savol | Xato | Himoya |
|---|---|---|---|
| BOLA (IDOR), gorizontal | bu invoice **uniki**mi? | `/invoices/11` URL'idagi ID o'zgartiriladi | `WHERE id = ? AND user_id = ?`, `user_id` sessiyadan olinadi |
| BFLA, vertikal | bu funksiya **unga ruxsat etilgan**mi? | oddiy foydalanuvchi `/admin/...`ni chaqiradi | rol tekshiruvi router darajasida, default holatda rad |

- BOLA'da 403 emas, **404** qaytariladi. 403 "bunday invoice bor" degan ma'lumotni beradi.
- E'tibor bering: BOLA'ning zaif varianti ham **parametrli so'rov**. Injection himoyasi avtorizatsiya xatosini to'xtatmaydi.
- UUID ID'ni taxmin qilishni qiyinlashtiradi, lekin BOLA'ni tuzatmaydi. ID log, URL va Referer orqali baribir oshkor bo'ladi.

## 7. Security header'lar
| Header | Nima qiladi |
|---|---|
| `Content-Security-Policy` | qaysi manbadan skript yuklanishini cheklaydi. XSS'ga qarshi oxirgi to'siq |
| `X-Frame-Options: DENY` / `frame-ancestors 'none'` | sahifani iframe ichiga joylab bo'lmaydi (clickjacking) |
| `X-Content-Type-Options: nosniff` | brauzer content type'ni taxmin qilmaydi |
| `Strict-Transport-Security` | brauzer saytga 2 yil davomida faqat HTTPS orqali kiradi |
| `Referrer-Policy` | URL boshqa saytga to'liq yuborilmaydi |

Header'lar middleware'da qo'yiladi, shuning uchun 401 va 404 javoblarda ham bor (testda tekshirilgan). HSTS'ga `preload` qo'shilmadi. U brauzerlarga ichki o'rnatiladi va uni olib tashlash bir necha oy oladi. Butun domen va subdomenlar HTTPS'da ekaniga ishonch hosil qilmaguncha uni qo'shmang.

## 8. Faqat nazariya (kod yozilmadi)
- **XSS:** asosiy himoya chiqishda escape qilish (shablon buni o'zi qiladi). HTML qabul qilish kerak bo'lsa, allow-list sanitizer ishlating (`bleach`, `nh3`). O'zingiz sanitizer yozmang.
- **CSRF:** `SameSite` + CORS allow-list (01-bob). Eski form'li tizimlarda CSRF token.
- **OAuth/OIDC:** "Google bilan kirish" = OIDC. Authorization code + PKCE, `state` tekshiruvi, ID token imzosi va `aud` tekshiruvi. Foydalanuvchi email bo'yicha emas, `sub` bo'yicha bog'lanadi. Kodni o'zingiz yozmang, kutubxona ishlating (`authlib`).
- **TLS:** TLS 1.2 va 1.3, sertifikat Let's Encrypt'dan. HTTP'dan HTTPS'ga yo'naltirish proxy'da qilinadi (18-bob).
- **Sirlar:** git tarixiga tushgan sir faylni o'chirish bilan yo'qolmaydi. Uni almashtirish (rotate) kerak. `gitleaks`ni pre-commit va CI'ga qo'shing (14-bob).
- **Log:** parol, token va cookie logga tushmasin (15-bob, `redact`).

## 9. Saytdagi xatolar (tanqid)
| Saytda | Muammo |
|---|---|
| Equifax "SQL Injection" sarlavhasi ostida | Equifax SQL injection emas. Bu Apache Struts'dagi CVE-2017-5638: `Content-Type` header'i orqali masofadan kod bajarish. Matnning o'zi ham shuni aytadi |
| Go va Python login misolida yo'q foydalanuvchi uchun darhol `return` | JS va TS misollari buni timing leak deb ataydi. Bitta bob ichida bir-biriga zid misollar |
| "Akkaunt 5 xatodan keyin 24 soatga bloklanadi" | Hujumchi har qanday akkauntni 5 so'rov bilan 24 soatga bloklashi mumkin (DoS). Qisqa yoki o'sib boruvchi blok yoki CAPTCHA yaxshiroq. Bizda 15 daqiqa |
| "400 ms xesh: buzish asrlar oladi" | Bu bitta yadro uchun hisob. Zaif parol (`qwerty123`) lug'atning boshida turadi va bir necha urinishda topiladi. Sekin xesh kuchli parolni himoya qiladi, zaifini emas |
| "Brauzerlar SameSite'ni default Lax qiladi, CSRF hal qilingan" | Buni faqat Chromium qiladi. Firefox va Safari'da default boshqacha |
| "Saqlashdan oldin sanitize qiling" asosiy himoya sifatida | Asosiy himoya chiqishda escape qilish. Kirishda tozalangan ma'lumot boshqa kontekstda (JSON, SQL, email) yana xavfli bo'lishi mumkin |
| "Shu 3 savol 99% zaiflikdan saqlaydi" | Raqam hech narsaga asoslanmagan |
| CI misolida `securego/gosec@master` | Xavfsizlik bobida action'ni `master`ga bog'lash supply-chain xavfi. Commit SHA'ga bog'lash kerak |
| Mundarija va bo'lim raqamlari (15–19 va 16–20) | Bir-biriga mos kelmaydi |
| Python rate limit misoli (`slowapi`, `get_remote_address`) | Proxy ortida hamma foydalanuvchi bitta IP'ga tushadi. JS misolida bu ogohlantirish bor, Python misolida yo'q |
| bcrypt fallback tavsiya qilingan | 72 bayt chegarasi aytilmagan. bcrypt 5.0 bunda 500 xato beradi |

## 10. Fayllar
1. `raw_security.py`: faqat standart kutubxona. 6 ta hujum va har biriga himoya: SQL injection, command injection, sha256 va tuz bilan pbkdf2, timing leak, token bucket, BOLA. `python raw_security.py`
2. `fastapi_security.py`: Repository (faqat parametrli SQL, egalik WHERE ichida) -> Service (dummy hash, umumiy xato, akkaunt bloki) -> Controller (IP limit, cookie flag'lari, rol router'i, header'lar). `COOKIE_SECURE=0 uvicorn fastapi_security:app`
3. `test_breaks.py`: 15 test. SQL payload, bir xil javob va bir xil vaqt, akkaunt bloki (to'g'ri parol ham o'tmaydi, keyin ochiladi), yo'q email ham bloklanadi, `X-Forwarded-For` bilan aldash, cookie flag'lari, HTTP'da Secure cookie, logout'dan keyin eski sessiya, BOLA 404, BFLA 401/403/200, 72 bayt, xato javoblarda ham header'lar. Har himoya olib tashlanganda aynan o'z testi yiqilishi tekshirilgan.

## 11. Vazifa
1. `COOKIE_SECURE=0 uvicorn fastapi_security:app` ni ishga tushiring. `curl -i -c c.txt -X POST localhost:8000/v1/login -H 'content-type: application/json' -d '{"email":"bob@x.uz","password":"bob-pass-1"}'`, keyin `curl -b c.txt localhost:8000/v1/invoices/10`. Nega 403 emas, 404 keldi?
2. Noto'g'ri parol bilan 6 marta login qiling. 6-javobdagi `Retry-After` nimani bildiradi?
3. `InvoiceRepo.get_owned`dagi `AND user_id = ?` qismini o'chiring va testlarni ishga tushiring. Qaysi test yiqildi?

## 12. O'zingni tekshir
1. Parametrli so'rov SQL injection'ni to'xtatadi. Nega u BOLA'ni to'xtatmaydi?
2. Nega yo'q email uchun ham bcrypt hisoblanadi?
3. `X-Forwarded-For`ga ishonsak, rate limit nima bo'ladi?
4. `HttpOnly`, `Secure`, `SameSite`: har biri qaysi hujumni to'xtatadi?
5. Akkauntni 24 soatga bloklash nega o'zi ham zaiflik bo'lishi mumkin?
