# 08-Mavzu: Kesh — Cho'ntakdagi Nusxa (juda sodda)

## 1. Bir jumlada
DB sekin (50ms), cho'ntak tez. Avval cho'ntakni qara (HIT), yo'qsa DB dan olib cho'ntakka sol (MISS). Nusxa eskiradi — TTL shart.

## 2. Ko'z bilan ko'rgan raqamlar (`raw_caching.py`)
- 2-chi o'qish DB ga bormadi: `DB hits = 1`.
- TTL 1s dan keyin `None` — eskirgan o'chdi.
- **Stampede:** 20 thread bir vaqtda — qulfsiz `DB hits = 20`, qulfli `DB hits = 1`. Farq 20x.
- Yozganda o'chirmasang eski narx sotasan (ko'rindi).

## 3. Production qoidalari
1. Har keshga TTL qo'y (abadiy nusxa = abadiy yolg'on).
2. Yozganda `invalidate` qil (yoki write-through).
3. Issiq kalitga `singleflight/lock` — stampede himoyasi.
4. `X-Cache: HIT/MISS` header qo'y — monitoringda ko'rinasin.
5. Keshda parol/session sir saqlama, kalit nomini aniq qil (`product:42`).

## 4. Fayllar
1. `raw_caching.py` — HIT/MISS + TTL + stampede + invalidate.
2. `fastapi_caching.py` — GET (HIT/MISS header) + PUT (invalidate).
3. `test_breaks.py` — 4 test PASS. Manfiy narx hujjat-test: prod da `ge=0` kerak.

## 5. Qayta tushuntir
Tezni cho'ntakdan ber, eskini o'chir, olomon bostirsa bittasini yugurtir.

Verify: 2-chi so'rovda `X-Cache: HIT` chiqyaptimi? Narx yangilagach eskisi qoldimi?
