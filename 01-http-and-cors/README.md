# 01-Mavzu: HTTP va CORS — Eng Sodda Tilda (0 dan)

## 0. 5 Qatorda Mohiyat (shoshmasdan o'qi)
1. Kompyuterlar bir-biriga **sim (socket)** orqali **harf-bayt** yuboradi.
2. HTTP = shu harflarning **kelishilgan formasi** (konvert qoidasi).
3. So'rov = `nima qil? + qayer? + qo'shimcha + bo'sh qator + yuk`.
4. Javob = `bo'ldimi? + qo'shimcha + bo'sh qator + yuk`.
5. CORS = **brauzerning eshik qo'riqchisi**. Server emas, brauzer to'sadi.

> Tushunmadingmi? Qayta o'qi. Har qator 1 fikr. Keyingi qadamga o'tma.

### Jonli misol (ko'z bilan)
Mijoz yuboradi (harfma-harf):
```
GET /api/data HTTP/1.1\r\n
Host: 127.0.0.1:8080\r\n
Origin: https://a.uz\r\n
\r\n
```
- `GET` = olmoqchiman. `POST` = bermoqchiman. `OPTIONS` = ruxsatmi?
- `/api/data` = qaysi tortma?
- `Host` = qaysi uy?
- `Origin` = qayerdan kelyapman? (brauzer yozadi, curl yozmaydi)
- Oxirgi bo'sh qator = "gaplashdim, endi jimman".

Server qaytaradi:
```
HTTP/1.1 200 OK\r\n
Content-Type: application/json\r\n
Content-Length: 17\r\n
Access-Control-Allow-Origin: *\r\n
\r\n
{"status": "ok"}
```
- `200` = bo'ldi. `404` = yo'q. `422` = xato yozding. `500` = men yiqildim.
- `Content-Length: 17` = yuk 17 harf, shuncha o'qi.
- `Allow-Origin: *` = "hamma olsin". Cookie bo'lsa `*` ishlamaydi — aniq nom kerak.

### CORS hikoya (ikki uy)
- Sen `a.uz` uyida turib `b.uz` uyidan non so'raysan.
- `b.uz` nonni beradi (server bajardi).
- Lekin `a.uz` qo'riqchisi (brauzer) qopni ochib qaraydi: "b.uz ruxsat xati bormi?"
- Xat (`Allow-Origin`) bo'lmasa qopni senga bermaydi. Non bor, lekin qo'lingda yo'q.
- Flutterda qo'riqchi yo'q — shuning uchun xato chiqmaydi. `curl` da ham yo'q.

### Preflight suhbat (OPTIONS)
Xavfli ishdan oldin qo'riqchi telefon qiladi:
1. Brauzer: `OPTIONS /api/data, Origin: a.uz, Method: PUT bormi?`
2. Server: `204, Allow-Origin: a.uz, Allow-Methods: GET,POST,PUT`
3. Brauzer: "ruxsat bor" -> endi haqiqiy `PUT` ketadi.
- Oddiy `GET` da telefon yo'q. `PUT/DELETE + Authorization` da bor.
- Har safar telefon qilmaslik uchun `Max-Age` (1 kun eslab qol).

### Lug'at (yodlama, tushun)
- socket = sim. TCP = ishonchli sim (yo'qolmaydi, tartibli).
- bayt = harfning kompyuter ko'rinishi. `\r\n` = yangi qator.
- header = qo'shimcha qog'oz. body = yuk.
- Origin = qayerdan. Referer emas, aynan Origin.

---

## 1. HTTP Aslida Nima?
**HTTP (Hypertext Transfer Protocol)** — bu sehrli narsa emas. Bu oddiy **TCP soket** orqali oqib o'tadigan oddiy matn (baytlar) oqimidir.

Mijoz (brauzer, mobil ilova yoki `curl`) serverga (masalan, `localhost:8080`) ulanganda, u TCP ulanishini ochadi va quyidagi formatdagi baytlarni yuboradi:

```http
METHOD PATH HTTP-VERSIYA\r\n
Header-Nomi-1: Qiymat1\r\n
Header-Nomi-2: Qiymat2\r\n
\r\n
[Ixtiyoriy So'rov Tanasi (Body)]
```

E'tibor bering: `\r\n\r\n` (CRLF — qatorni yangilash va boshiga qaytarish belgisi 2 marta). Bu bo'sh qator serverga quyidagini bildiradi: **"Sarlavhalar (headers) tugadi, agar Content-Length bo'lsa, endi tana (body) boshlanadi"**.

### Serverning Javobi:
Server soket orqali xuddi shunday baytlarni qaytaradi:

```http
HTTP-VERSIYA STATUS-KOD SABAB\r\n
Content-Type: application/json\r\n
Content-Length: 17\r\n
\r\n
{"status": "ok"}
```

---

## 2. CORS Nima va U Nega Kerak?

### Flutter va Mobil Dasturchilar Uchun Muhim Sir
Agar siz Flutter yoki iOS/Android dasturchi bo'lsangiz, o'zingizga savol bergan bo'lishingiz mumkin: **"Nega men Flutterda hech qachon CORS xatosini ko'rmaganman, lekin Web dasturchilar har kuni CORS deb qiynalishadi?"**

> **Asosiy Qoida**: **CORS server tomonidan emas, balki BRAUZER tomonidan tekshiriladi va taqiqlanadi!**
- Backend server aslida so'rovni *qabul qiladi* va ko'pincha uni *bajaradi*.
- Lekin agar brauzer server qaytargan javobda `Access-Control-Allow-Origin` sarlavhasini ko'rmasa, **brauzer xavfsizlik nuqtai nazaridan frontend kodiga javobni o'qishga ruxsat bermaydi**!
- Mobil ilovalar (Flutter, Postman, curl) brauzer ichida ishlamagani uchun, ularga CORS umuman ta'sir qilmaydi.

### Preflight `OPTIONS` So'rovi
Oddiy bo'lmagan so'rovlar (masalan, `PUT`, `DELETE` yoki `Authorization`, `Content-Type: application/json` sarlavhali so'rovlar) yuborilishidan oldin, brauzer serverga avval **OPTIONS** so'rovini yuboradi:
1. Brauzer yuboradi: `OPTIONS /api/data` va `Origin: http://localhost:3000`
2. Server `204 No Content` yoki `200 OK` statusi bilan quyidagilarni qaytarishi shart:
   - `Access-Control-Allow-Origin: http://localhost:3000` (yoki `*`)
   - `Access-Control-Allow-Methods: GET, POST, PUT, DELETE, OPTIONS`
   - `Access-Control-Allow-Headers: Content-Type, Authorization`
3. Faqat server ruxsat bergandagina brauzer haqiqiy `POST` yoki `GET` so'rovini yuboradi!

---

## 3. Ushbu Papkadagi Fayllar:
1. `raw_http_server.py`: Hech qanday freymvorklarsiz, faqat Python'ning `socket` kutubxonasi orqali yozilgan xom HTTP va CORS serveri.
2. `fastapi_cors_server.py`: FastAPI va `CORSMiddleware` orqali sanoat standartidagi ishlab chiqish.
3. `test_client.py`: Server yoqilganda xom bayt + preflight ni ko'z bilan ko'rish (manual).
4. `test_breaks.py`: Server shart emas — 7 offline unit test (parse/build/CORS). Hozir PASS.

### Sekin qadam (puxta)
1. `test_breaks.py` ni yugur: parse/build ni ko'z bilan ko'r (`\r\n\r\n` chegarasi).
2. `raw_http_server.py` ni yoq, `test_client.py` ni yugur: GET baytlari + OPTIONS 204.
3. `curl -i -X OPTIONS http://127.0.0.1:8080/api/data -H "Origin: https://a.uz"` — `Allow-Origin` bormi?
4. Savol: bo'sh so'rovda `(None,None)` qaytdi — realda `400` berish kerakligini tushun.

---

## 4. Tanqidiy Qatlam (03 andozasi)

### 4.1. Biz tuzatgan real bug
`fastapi_cors_server.py` da `allow_origins=["*"] + allow_credentials=True` edi. Bu brauzerda o'lik kombinatsiya:
- Cookie kerak bo'lsa `*` ishlamaydi, brauzer javobni bloklaydi.
- To'g'risi: origin aniq (`https://myapp.com`), method/header minimal.

### 4.2. Xom serverning 3 yolg'oni (bilgan holda)
1. `recv(4096)` — body katta bo'lsa kesiladi. Real server `Content-Length` gacha loopda o'qiydi.
2. `decode(errors="ignore")` — buzilgan bayt jim yo'qoladi. Realda `400`.
3. Har so'rovda `close()` — keep-alive yo'q. Realda connection reuse + timeout shart. Bo'lmasa slow-loris o'ldiradi.

### 4.3. CORS haqida 3 noto'g'ri tushuncha
1. "CORS server himoyasi" — yo'q, bu **brauzer** himoyasi. `curl`/Flutter bypass qiladi. Server o'zi auth tekshirishi shart.
2. "`*` qo'ysam hamma ishlaydi" — credential bilan ishlamaydi (yuqoridagi bug).
3. "Preflight keraksiz" — `PUT/DELETE + Authorization` da brauzer avval `OPTIONS` so'raydi. Kesh uchun `Access-Control-Max-Age` qo'yilmasa har safar 2x so'rov ketadi.

### 4.4. Qachon nima?
- Public API, cookie yo'q -> `allow_origins=["*"]`, `allow_credentials=False`.
- Private + cookie -> origin aniq, `allow_credentials=True`.
- Preflightni kamaytirish -> `max_age=86400`.

Verify: `OPTIONS` ga `204` + `Allow-Origin` qaytyapti mi? `curl -i -X OPTIONS` bilan ko'r.
