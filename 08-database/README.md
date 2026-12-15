# 08-Mavzu: Ma'lumotlar Bazalari va Connection Pooling (ACID, Indekslar, Ulanishlar Hovuzi)

> **Falsafa**: "Operativ xotira (RAM) — tez, ammo bevafo. Disk (SSD) — sekinroq, ammo sodiq". 
> Backend dasturchining asosiy vazifalaridan biri — xotiradagi o'tkinchi ma'lumotlarni xavfsiz, yaxlit va chaqmoqdek tezlikda doimiy omborga (ma'lumotlar bazasiga) saqlashdir.

---

## 1. RAM vs Disk: Nega Ma'lumotlar Bazasi Kerak?

| Xususiyat | RAM (Operativ Xotira) | Disk (SSD / Ma'lumotlar Bazasi) |
|---|---|---|
| **Elektr toki o'chsa** | Barcha ma'lumotlar 100% yo'qoladi | Barcha ma'lumotlar xavfsiz saqlanib qoladi |
| **Tezlik** | Nanosekundlarda (Juda tez) | Millisekundlarda |
| **Ko'p foydalanuvchi** | Bir vaqtda bir nechta oqim yozsa, ma'lumot buziladi | ACID qonunlari orqali bir-biriga xalaqit bermaydi |

---

## 2. ACID Qonunlari (Ma'lumotlar Bazasining 4 Ustuni)

```mermaid
flowchart TD
    subgraph ACID [ACID Tamoyillari]
        A["A - Atomicity (Yaxlitlik)"]
        C["C - Consistency (Muvofiqlik)"]
        I["I - Isolation (Alohidalik)"]
        D["D - Durability (Mustahkamlik)"]
    end
    A --> A_DESC["Yo hammasi bajariladi, yoki hech biri bajarilmaydi (Rollback)"]
    C --> C_DESC["Bazadagi barcha qoidalar va cheklovlar buzilmasligi shart"]
    I --> I_DESC["Bir vaqtda minglab so'rovlar bir-biriga xalaqit bermasdan bajariladi"]
    D --> D_DESC["Commit bo'lgan ma'lumot hatto server portlab ketsa ham o'chmaydi"]
```

### Amaliy Misol (Bank O'tkazmasi):
- **1-Qadam:** Abdurahim hisobidan 100 ming so'm yechildi.
- **2-Qadam:** Serverda to'satdan xatolik yuz berdi yoki chiroq o'chdi.
- **Natija:** Baza avtomatik ravishda **`ROLLBACK`** qiladi! Abdurahimning 100 ming so'mi o'z hisobiga qaytadi. Hech qachon pul havoda yo'qolib qolmaydi.

---

## 3. Connection Pooling (Ulanishlar Hovuzi) Nima?

Backend dasturingiz (FastAPI) va Ma'lumotlar bazasi (PostgreSQL) — bu alohida ikkita kompyuter yoki ikkita alohida dasturdir.

FastAPI bazadan ma'lumot olishi uchun har safar yangi TCP ulanish ochishi kerak:
1. TCP Handshake (Salomlashuv);
2. SSL Shifrlash ulanishi;
3. Login va Parolni tekshirish;
4. Baza xotirasida yangi jarayon (Process) ochish.

> ⚠️ **Muammo:** Bitta yangi ulanish ochish **50–100 millisekund** vaqt oladi va bazaning xotirasini yeb qo'yadi. Agar bir vaqtda 1,000 ta Flutter foydalanuvchisi kirsa, baza: *"Ulanishlar soni to'ldi!"* deb qulab tushadi.

---

### 🏊‍♂️ Hovuz (Pool) Yechimi:

FastAPI serveri ishga tushgandayoq, oldindan tayyorlab **20 ta doimiy ochiq ulanish** (hovuz) qilib qo'yadi.

```text
[Flutter So'rovi] ➡️ [FastAPI] ➡️ Hovuzdan bitta bo'sh ulanishni oladi (0.1ms)
                                ➡️ SQL so'rovni bajaradi
                                ➡️ Ulanishni yopmaydi, hovuzga qaytarib qo'yadi!
```

### 🚨 Eng Katta Falokat: Connection Leak (Ulanishlar Oqishi)
Agar dasturchi koddagi xatolik sababli ulanishni hovuzga qaytarishni unutsa:
- 1-so'rov keldi: 1 ta ulanish band bo'ldi.
- 20-so'rov keldi: Barcha 20 ta ulanish tugadi!
- 21-so'rov kelganda hovuzda joy yo'q. So'rov pool timeout tugaguncha kutadi, keyin ilova xato beradi (odatda `503` yoki `500`).
- Agar ilova oldida Nginx kabi proxy turgan bo'lsa va u ilovadan oldin kutishdan charchasa, mijoz **`504 Gateway Timeout`** ko'radi. `504` ni ilova emas, proxy beradi.

---

## 4. Indekslar (B-Tree) Nima? (10,000x Tezlik Sirlari)

Tasavvur qiling, 1,000 betlik qalin lug'at kitobi bor. Undan "Zebuniso" degan so'zni qidiryapsiz:
* **Indekssiz (Sequential Scan):** 1-betdan boshlab 1,000-betgacha bittalab o'qib chiqasiz. (Millionlab qatorli bazada bu 10 soniya vaqt oladi!).
* **Indeksli (B-Tree Index):** Kitobning mundarijasidan "Z" harfini topasiz-da, darhol 980-betga ochasiz. (Bor-yo'g'i 0.001 soniya!).

---

## 5. Ushbu Papkadagi Fayllar:
1. `connection_pool_demo.py`: Connection Pool qanday ishlashini, ulanishlar tugab qolganda nima bo'lishini va SQLite'da ACID tranzaksiya (Rollback)ni ko'rsatuvchi jonli skript.
2. `raw_db.py`: SQLite bilan indeks (`EXPLAIN`), N+1 vs JOIN, tranzaksiya va oddiy pool.
3. `fastapi_db.py`: Controller -> Service -> Repository qatlamli FastAPI + SQLite.
4. `test_breaks.py`: 5 ta buzish testi.

> Cheklov: bu bobda PostgreSQL emas, SQLite ishlatilgan. Pool ham o'zimiz yozgan `queue.Queue`. Haqiqiy loyihada SQLAlchemy yoki asyncpg pool ishlatiladi.
