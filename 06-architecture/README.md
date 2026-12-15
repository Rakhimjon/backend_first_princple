# 06-Mavzu: Qatlamli Toza Arxitektura (Controller, Service, Repository, Middleware)

> **Asosiy Qoida**: "Har bir qism faqat o'z ishini qilsin (Single Responsibility Principle)".
> Backend dasturingiz qanchalik katta bo'lib ketmasin, uning tartibi va tuzilishi doimo bitta xonadondek toza va orasta bo'lishi kerak.

---

## 1. Uch Qatlam (3-Tier Layered Pattern)

Tasavvur qiling, katta bir restoranga kirdingiz:
- **Ofitsiant (Controller)**: Sizdan buyurtmani oladi, oshxonaga yetkazadi va tayyor ovqatni sizga olib keladi. Lekin u ovqat pishirmaydi!
- **Oshpaz (Service)**: Taomni qanday tayyorlash sirlarini, reseptini biladi. Lekin u mijozlar oldiga chiqib yurmaydi, ombordan go'sht olib kelish bilan ovora bo'lmaydi.
- **Omborchi (Repository)**: Faqat muzlatkich va mahsulotlar bilan ishlaydi. Oshpaz "go'sht ber" desa beradi, "sabzi olib qo'y" desa joyiga qo'yadi.

Backendda ham xuddi shunday:

```mermaid
flowchart TD
    Client["📱 Mijoz (Flutter / Web)"] -->|HTTP So'rov (JSON)| Controller["1. CONTROLLER (Ofitsiant)"]
    Controller -->|Toza DTO Obyekti| Service["2. SERVICE (Oshpaz / Mantiq)"]
    Service -->|Ma'lumot so'rovi| Repository["3. REPOSITORY (Omborchi)"]
    Repository -->|SQL So'rovlar| DB[("Ma'lumotlar Bazasi")]
```

---

## 2. Har Bir Qatlamning Xijjalab Tushuntirilishi

### 1-Qatlam: Controller (Eshikbon / Ofitsiant)
* **Vazifasi**: Faqat **HTTP** bilan gaplashish.
* **U nima qiladi?**:
  - So'rov to'g'ri keldimi? (DTO orqali tekshiradi).
  - Foydalanuvchi tizimga kirganmi? (Tokenni tekshiradi).
  - Tegishli Service'ni chaqiradi: `transfer_service.execute(...)`.
  - Natijaga qarab HTTP status qaytaradi (`200 OK` yoki `404 Not Found`).
* **U nima QILMAYDI?**:
  - U ma'lumotlar bazasiga SQL yozmaydi!
  - U murakkab hisob-kitoblar qilmaydi.

---

### 2-Qatlam: Service (Miyya / Biznes Mantiq)
* **Vazifasi**: Loyihaning barcha **qonun-qoidalari** shu yerda yashaydi.
* **U nima qiladi?**:
  - "Hisobda pul yetarlimi?"
  - "Foydalanuvchi bloklangan emasmi?"
  - "Yetarli bo'lsa, pulni yech va ikkinchi odamga qo'sh!"
* **U nima QILMAYDI?**:
  - Unda `Request`, `Response`, `HTTPException` degan tushunchalar bo'lmaydi!
  - U ma'lumot qayerdan kelganini (Flutterdanmi, veb-saytdanmi yoki botdanmi) bilmaydi.

---

### 3-Qatlam: Repository (Omborchi / Ma'lumot Qatlami)
* **Vazifasi**: Faqat **ma'lumotlarni saqlash va o'qish**.
* **U nima qiladi?**:
  - `get_account_by_id(account_id)`
  - `save_account(account)`
* **U nima QILMAYDI?**:
  - U biznes qoidalarni bilmaydi. Pul yetadimi-yo'qmi, unga qiziq emas. Unga "saqla" deyilsa saqlaydi, "ber" deyilsa olib beradi.

---

### 4-Tushuncha: Middleware (Yo'l Ustidagi Nazoratchi)
* **Middleware** — barcha so'rovlar Controller'ga yetib borishidan oldin va javob qaytib chiqib ketayotganida ishlaydigan umumiy filtrdir.
* **Misollar**:
  - Har bir so'rov qancha vaqt (necha millisekund) olganini o'lchash.
  - So'rovlar tarixini (Loglarni) yozib borish.
  - Xakerlarning ketma-ket shoshma-shosharlik bilan so'rov yuborishini cheklash (Rate Limiting).

---

## 3. Ushbu Papkadagi Fayllar:
1. `layered_bank_example.py`: Controller, Service, Repository va Middleware qatlamlariga ajratilgan to'liq bank pul o'tkazish tizimi.
2. `test_without_db.py`: Baza o'rnatmasdan, 1 millisekundda butun biznes logikani test qilish (Dependency Injection amaliyoti).
