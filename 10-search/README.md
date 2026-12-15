# 10-Mavzu: Qidiruv — Kitob Ko'rsatgichi (juda sodda)

## 1. Bir jumlada
`LIKE '%olma%'` = kitobni boshdan varaqlash (SCAN, sekin). Teskari indeks = "olma: 1,2,4-bet" ro'yxati (SEARCH, tez).

## 2. Ko'z bilan ko'rgan (`raw_search.py`)
- `index['olma'] = {1:2, 2:1, 4:4}` — qaysi hujjatda necha marta.
- Reyting: 4-doc (4 marta) > 1-doc (2 marta + backend) > 3-doc (faqat backend).
- Formula soddasi: ko'p uchrasa `+` (tf), hamma joyda bo'lsa `-` (idf).
- `bilan` indeksda yo'q — stop-so'z, axlatni indekslamaymiz.

## 3. Production qoidalari
1. Kichikda Postgres-FTS yetadi, katta/kirish xatosi/facet kerak bo'lsa Elasticsearch.
2. Tokenize bir xil bo'lsin (yozishda ham, o'qishda ham lower+stop).
3. Bo'sh so'rov `422`, topilmasa `[]` (404 emas — qidiruvda bo'sh normal).
4. Indeksni yozganda yangila, bo'lmasa yangi hujjat topilmaydi.

## 4. Fayllar
1. `raw_search.py` — tokenize + inverted index + tf-idf.
2. `fastapi_search.py` — POST /docs + GET /search?q=.
3. `test_breaks.py` — 6 test PASS: reyting, case, 422, bo'sh, qo'shib-topish.

## 5. Qayta tushuntir
Yozganda ko'rsatgichga yoz, o'qiganda ko'rsatgichdan top, ko'p uchraganni birinchi ber.

Verify: `?q=OLMA` va `?q=olma` bir xilmi? `?q=` bo'shda 422 chiqadimi?
