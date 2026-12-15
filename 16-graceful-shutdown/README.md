# 16-Mavzu: Graceful Shutdown

Manba: [16 Graceful Shutdown](https://backend-from-first-principle.vercel.app/16-graceful-shutdown/)

## 0. 5 qatorda mohiyat
1. Server har deploy'da o'chadi. Savol "o'chadimi?" emas, "qanday o'chadi?".
2. SIGTERM = "iltimos, to'xta". Ushlab olish va tartib bilan to'xtash mumkin.
3. SIGKILL = "hozir o'l". Ushlab bo'lmaydi, hech qanday tozalash ishlamaydi.
4. Tartib: yangi ishni qabul qilma, boshlanganini tugat, resurslarni teskari tartibda yop, chiq.
5. Har qadamning muddati bor. Muddat tugasa, orkestrator (Kubernetes, systemd) SIGKILL yuboradi.

Mobil ilovadagi o'xshashi: `applicationWillTerminate` va `beginBackgroundTask`. iOS ilovaga yakunlash uchun bir necha soniya beradi, keyin uni o'ldiradi.

---

## 1. Signallar
| Signal | Kim yuboradi | Ushlab bo'ladimi |
|---|---|---|
| SIGTERM | Kubernetes, Docker, systemd (`docker stop`, deploy) | ha |
| SIGINT | terminalda Ctrl+C | ha (SIGTERM bilan bir xil ishlanadi) |
| SIGKILL | `kill -9`, muddat tugagach orkestrator | **yo'q** |

Sayt "SIGTERM'ga javob bermasang, OS SIGKILL yuboradi" deydi. Bu noto'g'ri: OS o'zi hech narsa yubormaydi. Muddat tugagach SIGKILL'ni **orkestrator** (Kubernetes, systemd, Docker) yuboradi.

## 2. To'g'ri tartib
```
SIGTERM
  │
  1. yangi ulanishni qabul qilma    (listening socket yopiladi)
  2. boshlangan so'rovni tugat       (lekin muddat bilan)
  3. fon worker'ini to'xtat          (joriy ish: ack; boshlanmaganlari: brokerda qoladi)
  4. resurslarni TESKARI tartibda yop: ochilgani redis -> db -> worker
                                       yopilgani worker -> db -> redis
  5. chiq
```
Nega teskari tartib? Worker DB'dan foydalanadi. DB worker'dan oldin yopilsa, worker'ning oxirgi ishi "connection closed" xatosi bilan yiqiladi.

## 3. Muddatlar
| Qayerda | Qiymat | Default |
|---|---|---|
| Kubernetes `terminationGracePeriodSeconds` | SIGTERM'dan SIGKILL'gacha | 30s |
| uvicorn `--timeout-graceful-shutdown` | so'rovlarni kutish | **yo'q, ya'ni cheksiz kutadi** |
| bizning `SHUTDOWN_BUDGET` | lifespan tozalash | 10s |

uvicorn default holatda so'rovlarni cheksiz kutadi. Kubernetes esa 30s dan keyin SIGKILL yuboradi va tozalash umuman ishlamay qoladi. Qoida: `so'rov kutish + tozalash < terminationGracePeriodSeconds`. Masalan 20s + 5s < 30s.

## 4. Kubernetes poygasi (race)
SIGTERM va "pod'ni load balancer'dan chiqarish" **bir vaqtda** boshlanadi. Shu sababli ular bir-birini kutmaydi.
- Server listening socket'ni yopadi, lekin load balancer bir necha soniya davomida unga trafik yuborishda davom etadi. Natija: `connection refused` va foydalanuvchiga 502.
- Yechim: `preStop` hook'da `sleep 5`. Pod 5 soniya trafik qabul qilishda davom etadi, LB uni ro'yxatdan chiqaradi, keyin SIGTERM keladi.
```yaml
lifecycle:
  preStop:
    exec: {command: ["sleep", "5"]}
terminationGracePeriodSeconds: 30
```
Buni 21-bobda (Docker, K8s) haqiqiy klasterda ko'ramiz.

## 5. Docker: PID 1 tuzog'i
```dockerfile
CMD uvicorn app:app          # shell form: /bin/sh -c ... PID 1 = sh, SIGTERM uvicorn'ga yetmaydi
CMD ["uvicorn", "app:app"]   # exec form: PID 1 = uvicorn, signal to'g'ri yetadi
```
Shell form'da SIGTERM `sh`ga keladi va u signalni uvicorn'ga uzatmaydi. 10s dan keyin Docker SIGKILL yuboradi. Natija: har deploy'da graceful kod **hech qachon** ishlamaydi va buni hech kim sezmaydi. Bu ham 21-bob mavzusi.

## 6. Bu bobda o'lchab topilgan narsalar
Bu topilmalar taxmin emas, ular testda haqiqiy jarayon bilan tekshirildi:
1. **uvicorn chiqish kodi 0 emas, -15 (shell'da 143).** uvicorn tozalashni tugatgach, signalni qayta ko'taradi. Kubernetes buni normal to'xtash deb biladi. "Graceful bo'lsa, 0 kodi bilan chiqadi" degan taxminim noto'g'ri chiqdi.
2. **SIGTERM'dan keyin ham worker yangi ish oladi.** uvicorn signalni o'zi ushlaydi. Ilova bundan faqat so'rovlar tugagandan keyin, lifespan bosqichida xabar topadi. Shu oraliqda fon worker'i brokerdan yangi ishlarni olishda davom etadi va grace muddatini sarflaydi. Shuning uchun production'da worker API ichida emas, **alohida jarayonda** ishlaydi va o'z signal handler'iga ega bo'ladi (10-bob, Celery).
3. **Ikkinchi Ctrl+C majburan chiqaradi.** Boshlangan to'lov uziladi. Birinchi Ctrl+C'dan keyin sabr qilish kerak.
4. **Muddatdan uzun ish yo'qolmaydi.** Worker uni `nack` qiladi va ish brokerga qaytadi. Boshqa worker uni qayta oladi. Shuning uchun ish idempotent bo'lishi shart (10-bob).

## 7. Saytdagi xatolar (tanqid)
| Saytda | Muammo |
|---|---|
| Muddat: "bir necha soniya", "15–20 daqiqa", "30s (ba'zan 60)" | Uch xil raqam, birortasi ham Kubernetes default'i (30s) bilan bog'lanmagan |
| Python misolidagi `stop_accepting_new()`, `wait_for_inflight()` | Bunday API yo'q. Misol psevdokod, lekin bu aytilmagan |
| 30s muddat faqat so'rovlarni kutishga qo'yilgan, `db.close()` va `redis.close()` cheksiz | Muddat butun jarayonni qamrashi kerak |
| "Fayl ochish uchun OS'ga signal yuborasan" | Noto'g'ri: bu `open()` syscall, signal emas |
| "Ulanish uzilsa, deadlock va ma'lumot buzilishi" | Bo'rttirilgan: DB uzilgan ulanishning ochiq tranzaksiyasini avtomatik `ROLLBACK` qiladi |
| Kubernetes `preStop`, PID 1, uvicorn sozlamalari, worker ack/nack | Umuman yo'q, lekin aynan shular production'da buziladi |
| "Beshta tab bir xil 4 ishni qiladi" | Java misoli signalni o'zi ushlamaydi, buni Spring qiladi |

## 8. Fayllar
1. `raw_shutdown.py` — kutubxonasiz: socket server alohida jarayonda. Uch holat solishtiriladi: naive + SIGTERM (to'lov yo'qoldi), graceful + SIGTERM (to'lov tugadi, resurslar teskari tartibda yopildi), graceful + SIGKILL (hech narsa ishlamadi). `python raw_shutdown.py`
2. `fastapi_shutdown.py` — uvicorn + lifespan + `AsyncExitStack` + fon worker + ack/nack qiladigan broker. `uvicorn fastapi_shutdown:app --timeout-graceful-shutdown 30`
3. `test_breaks.py` — 6 test, har biri haqiqiy uvicorn jarayoni va haqiqiy signal bilan: boshlangan so'rov tugaydi va yangisi rad etiladi, teskari tartib, ish yo'qolmaydi, uzun ish brokerga qaytadi, grace muddati so'rovni uzadi, lekin tozalash ishlaydi, ikkinchi Ctrl+C. Ishlashi ~8s oladi.

## 9. Vazifa
1. Serverni ishga tushiring. Boshqa terminalda `curl -X POST "localhost:8000/v1/payments?seconds=5"` yuboring. 1 soniyadan keyin serverda Ctrl+C bosing. To'lov tugadimi?
2. Xuddi shuni qiling, lekin Ctrl+C'ni 2 marta bosing. Nima o'zgardi?
3. `/v1/jobs?count=20` yuboring, keyin Ctrl+C bosing. `broker.json`ni oching: nechta ish qoldi? Server qayta ishga tushsa, ular nima bo'ladi?

## 10. O'zingni tekshir
1. SIGTERM va SIGKILL farqi nima? Nega SIGKILL uchun handler yozib bo'lmaydi?
2. Nega resurslar teskari tartibda yopiladi?
3. uvicorn so'rovlarni cheksiz kutadi, Kubernetes 30s dan keyin SIGKILL yuboradi. Nima buziladi?
4. Worker ishning yarmida o'ldirilsa, ish yo'qolmasligi uchun nima kerak?
