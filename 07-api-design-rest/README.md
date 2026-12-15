# 07-Mavzu: API Design (REST)

Manba: [07 API Design (REST)](https://backend-from-first-principle.vercel.app/07-api-design-rest/)

## 0. 5 qatorda mohiyat
1. URL = **ot** (resurs): `/v1/organizations/42`. Fe'l emas: `/getOrganization` yo'q.
2. Metod = **fe'l**: GET o'qiydi, POST yaratadi, PATCH qisman o'zgartiradi, PUT to'liq almashtiradi, DELETE o'chiradi.
3. Status kod = **natija**: 2xx bo'ldi, 4xx mijoz xatosi, 5xx server xatosi.
4. Hamma xato **bitta shaklda** qaytadi. Mijoz bitta parser yozadi.
5. API — bu shartnoma. Uni buzsangiz, yangi versiya (`/v2`) ochasiz.

Mobil dasturchi sifatida siz bu qoidalarni **iste'molchi** tomondan ko'rgansiz. Endi **ishlab chiqaruvchi** tomonda turasiz: har bir qaror ilovadagi kodga ta'sir qiladi.

---

## 1. URL qoidalari
| Qoida | To'g'ri | Noto'g'ri |
|---|---|---|
| Ko'plik ot | `/books/123` | `/book/123` |
| Kichik harf, defis | `/books/harry-potter` | `/books/Harry_Potter` |
| Ierarxiya slash bilan | `/organizations/5/projects` | `/projectsOfOrganization?id=5` |
| Versiya yo'lda | `/v1/books` | versiyasiz |

## 2. Metodlar va idempotentlik
**Idempotent** = 2 marta chaqirsang ham serverdagi natija bir xil. Javob har xil bo'lishi mumkin.

| Metod | Ma'nosi | Idempotent? | Muvaffaqiyat |
|---|---|---|---|
| GET | o'qish | ha (xavfsiz ham) | 200 |
| POST | yaratish | **yo'q** | 201 + `Location` |
| PUT | to'liq almashtirish | ha | 200 |
| PATCH | qisman o'zgartirish | odatda ha | 200 |
| DELETE | o'chirish | ha | 204 |

Nega muhim: mobil tarmoq uziladi va ilova so'rovni qayta yuboradi.
- DELETE qayta kelsa, xavf yo'q: 1-safar `204`, 2-safar `404`, natija bir xil.
- POST qayta kelsa, **2 ta buyurtma** yaratiladi. Yechim: mijoz `Idempotency-Key: <uuid>` yuboradi. Server shu kalitni eslab, eski natijani qaytaradi.

### PUT vs PATCH: ma'lumot yo'qotishning 1-sababi
- PUT `{"city": "Samarqand"}` yuborsangiz, `name` va `email` **o'chadi**. PUT to'liq obyekt kutadi.
- PATCH faqat yuborilgan maydonni o'zgartiradi.
- `raw_rest.py` 3-bo'limida buni ko'z bilan ko'rasiz.

### Custom action: CRUD ga sig'maydigan ish
`POST /v1/organizations/5/archive`. Nega `PATCH {status: archived}` emas?
- Arxivlash faqat bitta maydon emas. Loyihalar, vazifalar, ruxsatlar ham o'zgaradi.
- Bu **jarayon**, shuning uchun alohida endpoint.
- Javob `200`, `201` emas: yangi resurs yaratilmadi. "POST = 201" deb o'ylamang.

## 3. Status kodlar: eng ko'p adashiladigan joylar
| Holat | Kod | Nega |
|---|---|---|
| `GET /users/999` — yo'q | `404` | aniq resurs so'raldi, u yo'q |
| `GET /users?name=Zack` — hech kim topilmadi | `200` + `[]` | qidiruv ishladi, natija bo'sh |
| JSON buzuq yoki query param noto'g'ri | `400` | so'rovning o'zi buzuq |
| JSON to'g'ri, lekin qoida buzildi | `422` | masalan, nom 1 harf |
| Dublikat, unique to'qnashuv | `409` | holat ziddiyati |
| Eski ETag bilan yozish | `412` | boshqa odam oldin o'zgartirgan |
| Token yo'q yoki eskirgan | `401` | "sen kimsan?" |
| Token bor, ruxsat yo'q | `403` | "senga mumkin emas" |

## 4. Ro'yxat API: sahifa, tartib, filtr
```
GET /v1/organizations?status=active&name=acme&sortBy=name&sortOrder=asc&page=2&limit=10
```
```json
{"data": [...], "total": 23, "page": 2, "limit": 10, "totalPages": 3}
```
- **Default shart:** param yuborilmasa yiqilmaydi. `page=1`, `limit=10`, `sortBy=createdAt`, `sortOrder=desc`.
- **`limit` chegarasi (100):** `limit=1000000` bitta so'rov bilan DB ni yiqitadi.
- **`sortBy` allow-list:** faqat ruxsat etilgan maydonlar. Aks holda `sortBy=password` maxfiy maydon haqida ma'lumot sizdiradi.
- **Oxiridan o'tgan sahifa:** `200` + `[]`, xato emas.

## 5. Xato shakli (yagona)
```json
{
  "error": {
    "code": "validation_failed",
    "message": "Ba'zi maydonlar noto'g'ri.",
    "details": [{"field": "name", "issue": "String should have at least 2 characters"}],
    "requestId": "req_9f2a3c"
  }
}
```
- `code` — mashina uchun, o'zgarmaydi. Mobil ilova `if code == "conflict"` deb tekshiradi.
- `message` — inson uchun.
- `requestId` — foydalanuvchi shikoyat qilsa, logdan aynan shu so'rovni topasiz.
- Stack trace, SQL xatosi, fayl yo'li **hech qachon** tashqariga chiqmaydi.

## 6. ETag: bir vaqtda tahrirlash
1. `GET` javobida `ETag: "v3"` keladi.
2. Mijoz o'zgartirishda `If-Match: "v3"` yuboradi.
3. Agar orada boshqa odam o'zgartirgan bo'lsa (endi `v4`), server `412` qaytaradi. Ikkinchi odamning o'zgarishi birinchinikini jim o'chirmaydi.

Bonus: `If-None-Match: "v3"` bilan GET. O'zgarmagan bo'lsa `304`, body yo'q, trafik tejaladi.

## 7. Versiyalash
- **Versiya oshadi** (breaking change): maydonni o'chirish yoki nomini o'zgartirish, tipini o'zgartirish, ixtiyoriy maydonni majburiy qilish, endpointni o'chirish.
- **Versiya oshmaydi** (qo'shimcha): yangi ixtiyoriy maydon, yangi endpoint.
- Eski versiyani birdan o'chirmang: `Deprecation` va `Sunset` header bilan muddat e'lon qiling. App Store'dagi eski ilova versiyalari yana bir necha oy eski API'ni chaqiradi.

---

## 8. Arxitektura (`fastapi_rest.py`)
```
HTTP so'rov
   │
Controller  ── URL, status kod, header, DTO, ETag. Domen xatosini HTTP ga aylantiradi.
   │
Service     ── qoidalar: dublikat nom, versiya mosligi, arxiv. HTTP ni bilmaydi.
   │
Repository  ── saqlash. Qoida bilmaydi.
```
- Service `NotFound`, `Conflict`, `StaleVersion` ko'taradi. Qaysi status kodga aylanishini faqat Controller biladi (`STATUS_BY_ERROR`). Bu Dependency Inversion: biznes qoida HTTP'ga bog'liq emas.
- Service `If-Match` header'ini ko'rmaydi, faqat `expected_version: int` oladi. Ertaga gRPC yoki CLI qo'shilsa, Service o'zgarmaydi.
- Interfeys (`Protocol`) yozilmadi: Repository'ning bitta implementatsiyasi bor. 08-bobda SQL repo paydo bo'lganda qo'shiladi.

## 9. Saytdagi nomuvofiqliklar (tanqid)
Sayt o'zi bir nechta joyda o'ziga zid. Biz bittasini tanladik:

| Masala | Saytda | Biz tanladik |
|---|---|---|
| `sortOrder` qiymati | 07-bo'limda `ascending/descending`, 15-bo'limda `asc/desc` | `asc/desc` (qisqa, keng tarqalgan) |
| Tartiblash sintaksisi | 14-bo'limda `?sort=-created_at` | `sortBy` + `sortOrder` |
| Ro'yxat shakli | 07-bo'limda tekis, 15-bo'limda `pagination` obyekti ichida | tekis + `limit` |
| Xato shakli | 12-bo'limda to'liq konvert, 15-bo'limda `{"error": "matn"}` | to'liq konvert |
| `limit` chegarasi | faqat TypeScript misolida | hamma joyda 100 |

Sayt **cursor pagination**ni tushuntirmaydi. Offset (`page`) katta jadvalda sekinlashadi: `OFFSET 1000000` 1 mln qatorni o'qib tashlaydi. Lenta va chat kabi cheksiz ro'yxatlar uchun cursor (`?after=org_9f2a`) ishlatiladi. Bu 08-bobda (DB) ko'riladi.

## 10. Fayllar
1. `raw_rest.py` — freymvorksiz: POST takrori, PUT/DELETE idempotentligi, PUT vs PATCH, 404 vs `[]`, ETag. `python raw_rest.py`
2. `fastapi_rest.py` — Organization API, 3 qatlam. `uvicorn fastapi_rest:app --reload`, keyin `http://127.0.0.1:8000/docs`
3. `test_breaks.py` — 16 test: idempotency, mass assignment, sahifa chegarasi, `sortBy` allow-list, 412, 304, 409. `python -m pytest -q test_breaks.py`

## 11. O'zingni tekshir
1. DELETE 2-safar `404` qaytaradi. Nega u baribir idempotent?
2. Foydalanuvchi "To'lash" tugmasini 2 marta bosdi. Server qanday qilib 1 marta yechadi?
3. `GET /orders?status=paid` hech narsa topmadi. Qaysi kod qaytadi va nega?
4. `user.name` maydonini `fullName` deb qayta nomlamoqchisiz. Nima qilasiz?
5. Nega `limit` ga chegara kerak, axir mijoz o'zimizniki-ku?
