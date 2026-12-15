# 12-Mavzu: Xato — Kasalxona Saralashi (sekin, sodda)

## 1. Bir jumlada
Hamma xato bir xil emas. Ba'zisi kutadi (503), ba'zisi kutmaydi (422). 3 marta yiqilsa eshik yopiladi (circuit).

## 2. 5 sinf (adashma)
1. `422` format — mijoz xatosi. Qayta urinma.
2. `401/403` kirish — qayta urinma, login qil.
3. `404/409` holat — qayta urinma.
4. `503/timeout` vaqtincha — qayta urun (backoff+jitter).
   `429` (juda ko'p so'rov) ham shu sinf: `Retry-After` header'da aytilgan vaqtdan keyin urin.
5. `500` ichki — sir. Tashqariga `{"detail":"ichki xato"}`, tafsilot faqat logga.

## 3. Ko'z bilan ko'rgan (`raw_errors.py`)
- Permanent 1 urinishda to'xtadi (bekor 3 marta urinilmadi).
- Flaky 3-urinishda tuzaldi.
- 3 yiqilgach `OPEN`: 4-urinish DB ga bormadi, eshikdan qaytdi. Bu yaxshilik — osilib qolmadik.

## 4. Production (`fastapi_errors.py`)
- Global handler: 500 da stack chiqmaydi.
- `/health/live` (tirikmi?) va `/health/deep` (DB tegadimi?) alohida. Yuzaki `ok` yolg'on.
- `/fragile` circuit orqali: o'lik bo'lsa tez `503`.

## 5. Fayllar
1. `raw_errors.py` — retry + circuit.
2. `fastapi_errors.py` — handler + health + fragile.
3. `test_breaks.py` — 5 test PASS.

## 6. Qayta tushuntir (eslab qol)
Yengilni qaytar, og'irni kuttir, o'likni kiritma, sirni aytma.

Verify savoli: `422` ni 3 marta qayta urinsang nima bo'ladi? (javob: foydasiz yuk + mijoz kutishi. Urinma.)
