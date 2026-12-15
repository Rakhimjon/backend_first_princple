# 02-Mavzu: Backendda Routing (Marshrutlash) Tub Mohiyatidan

## 1. Router (Marshrutlagich) Nima?
Serverga HTTP so'rov kelib tushganda, server qo'lida faqat quyidagi satr bo'ladi:
```
GET /api/v1/users/99/orders/1042
```
**Router'ning** vazifasi:
1. URL yo'lini (path) tegishli kontroller funksiyasi bilan solishtirish.
2. Dinamik parametrlarni ajratib olish (masalan, `user_id = 99`, `order_id = 1042`).
3. HTTP metodini (`GET`, `POST` va h.k.) tekshirish.
4. Agar yo'l topilmasa `404 Not Found`, agar yo'l bor-u metod boshqa bo'lsa `405 Method Not Allowed` qaytarish.

---

## 2. Nega Oddiy Regex Katta Loyihalarda Sekinlashadi? Radix Tree Yechimi

### Qulay, ammo Sekin Usul: Regex Ro'yxati
```python
routes = [
    (r"^/users$", get_users),
    (r"^/users/(?P<id>[^/]+)$", get_user),
    (r"^/users/(?P<id>[^/]+)/orders$", get_user_orders),
    # ... yana 500 ta boshqa yo'llar ...
]
```
Har bir kelgan HTTP so'rov uchun server bu ro'yxatni yuqoridan pastga qarab birma-bir tekshirib chiqadi.
- Murakkablik: **O(N)** (N — ro'yxatdagi jami routelar soni).
- Agar 500 ta route bo'lsa, ro'yxat oxiridagi yo'lga kelgan har bir so'rov 500 marta regex bilan tekshiriladi!

### Birinchi Tamoyil (First Principles): Radix Tree (Prefix Trie)
Yuqori unumdorlikdagi zamonaviy freymvorklar (FastAPI/Starlette, Go Gin/Chi, Node Fastify) routelarni **daraxt (Tree)** ko'rinishida saqlaydi:

```
[ROOT]
  └── "api"
        └── "v1"
              └── "users"  -> GET: list_users(), POST: create_user()
                    └── ":user_id" -> GET: get_user()
                          └── "orders" -> GET: list_orders()
```

- Murakkablik: **O(K)** (K — URL yo'lining chuqurligi / segmentlar soni).
- Loyihada 10 ta route bormi yoki 10,000 ta route bormi — qidirish tezligi o'zgarmaydi! `/users/42/orders` yo'lini topish doim bir xil vaqt oladi.

---

## 3. Ushbu Papkadagi Fayllar:
1. **`radix_router.py`**: Shaxsiy Radix Trie routerimiz (hech qanday tashqi kutubxonalarsiz, sof Python).
2. **`fastapi_routing.py`**: FastAPI'da `APIRouter`, tipli parametrlar (`int`), query parametrlar va avtomatik dokumentatsiya.
3. **`benchmark.py`**: Regex va Radix Tree orasidagi tezlik farqini ko'rsatuvchi test (Radix Tree ~66 baravar tezroq!).
4. **`test_fastapi.py`**: Routelarni va `422 Unprocessable Entity` xatolarini avtomatik test qilish.

---

## 4. Tanqidiy Qatlam

### 4.1. Eng klassik o'lim: static vs param to'qnashuvi
```
/users/new  (static)
/users/{user_id} (param)
```
Qayd tartibi noto'g'ri bo'lsa `new` ni `user_id="new"` deb yutadi. Yechim: static birinchi, param keyin. Bizning `radix_router.py` da exact-match birinchi tekshiriladi — shuning uchun to'g'ri. Regex ro'yxatda tartib xato bo'lsa bug.

### 4.2. `fastapi_routing.py` dagi pul bug'i
```python
"total_amount": 149.99  # XATO: float
```
03-dars qoidasi: pul `int cents` da. `14999`. Float JSONda `149.989999` bo'lib ketishi mumkin.

### 4.3. Slash va 404/405 farqi
- `/users` vs `/users/` — FastAPI redirect qiladi, xom routerda 404. Prod'da `strict_slashes` kelishib olinadi.
- Path bor, method yo'q -> `405`. Path yo'q -> `404`. Monitoringda 405 o'ssa frontend eski method chaqirayotgani belgisi.
- `/{user_id:int}` ga `/abc` kelsa `422` — bu 404 emas, tip xatosi. 03 bilan bog'lanadi.

### 4.4. Qachon nima?
- Route <100 bo'lsa regex ham yashaydi. >500 bo'lsa radix shart (`benchmark.py` dagi 66x).
- Nested `/users/:id/orders/:oid` chuqurlashsa controller bo'linadi, router emas.

Verify: `GET /users/new` ni param yutadimi? `DELETE /users` da 405 chiqadimi?
