# 05-Mavzu: Validatsiya va DTO (Data Transfer Objects)

> **Falsafa**: "Foydalanuvchi yoki mijoz (frontend) kiritgan har qanday ma'lumot — kiberxavfsizlik nuqtai nazaridan dushmandir". Ma'lumotlar biznes logikaga yoki ma'lumotlar bazasiga yetib bormasidan oldin, eshikning o'zidayoq qat'iy tekshiruvdan (Validation) o'tishi shart.

---

## 1. DTO (Data Transfer Object) Nima?

**DTO (Ma'lumot Uzatish Obyekti)** — bu tizim qatlamlari orasida (masalan, Flutter ilovasi va Backend orasida) ma'lumotlarni xavfsiz olib o'tish uchun mo'ljallangan qat'iy qolip (schema).

```mermaid
flowchart LR
    A["Flutter / Mijoz So'rovi"] --> B["1. Request DTO (Qat'iy Filtr)"]
    B -->|Faqat toza ma'lumot| C["2. Biznes Logika (Service)"]
    C --> D["3. Ma'lumotlar Bazasi (Entity)"]
    C -->|Maxfiy ma'lumotsiz| E["4. Response DTO (Mijozga Javob)"]
```

### Nega bitta umumiy klass ishlatib bo'lmaydi?
Chunki:
- **Request DTO**: Foydalanuvchi kiritishi MUMKIN bo'lgan maydonlar (masalan: `username`, `password`).
- **Database Entity**: Bazada saqlanadigan barcha maydonlar (masalan: `id`, `hashed_password`, `role`, `balance`, `created_at`).
- **Response DTO**: Tashqariga qaytariladigan xavfsiz maydonlar (masalan: `id`, `username`, `role` — lekin `hashed_password`siz!).

---

## 2. To'rtta Katta Xavf va Ularning Yechimi

| Xavf Turi | Tavsifi va Misoli | DTO Qoidasi (Yechim) |
|---|---|---|
| **1. Mass Assignment** | Xaker ro'yxatdan o'tishda `is_admin: true` yuborib, o'zini admin qilib oladi. | `extra='forbid'` yoki faqat kerakli maydonlarni DTO'da e'lon qilish. |
| **2. Logic Exploits** | Do'kondan mahsulot sotib olishda `quantity: -5` (manfiy son) kiritib pul o'g'irlash. | `Field(gt=0)` — Son doimo 0 dan katta bo'lishini majburiy qilish. |
| **3. Memory Exhaustion** | Ism o'rniga 50 Megabaytlik bo'sh matn yuborib, server xotirasini to'ldirish (DoS). | `Field(min_length=2, max_length=50)` — Uzunlikni qat'iy cheklash. |
| **4. XSS & Injection** | Ism o'rniga `<script>alert('xaker')</script>` kabi virusli kodlar jo'natish. | `@field_validator` orqali HTML teglarni tozalash (Sanitization). |

---

## 3. Pydantic Bilan Professional Validatsiya Qoidalari

FastAPI'da DTO'lar Pydantic orqali yoziladi:

```python
class CreateOrderDTO(BaseModel):
    product_id: int = Field(gt=0, description="Mahsulot ID raqami musbat bo'lishi shart")
    quantity: int = Field(ge=1, le=100, description="Bir vaqtda 1 tadan 100 tagacha xarid qilish mumkin")
    customer_phone: str = Field(pattern=r"^\+998\d{9}$", description="O'zbekiston telefon raqami (+998XXXXXXXXX)")
```

Agar mijoz ushbu qoidalardan birortasini buzsa:
Server biznes logikaga ham, ma'lumotlar bazasiga ham tegmasdan, **eshikning o'zidayoq `422 Unprocessable Entity`** xatosi bilan so'rovni to'xtatadi!

---

## 4. Ushbu Papkadagi Fayllar:
1. `mass_assignment_demo.py`: Mass Assignment kiberhujumini simulyatsiya qiluvchi va DTO qanday qilib uni zararsizlantirishini ko'rsatuvchi skript.
2. `fastapi_validation_production.py`: Real loyihalarda qo'llaniladigan DTO'lar, maxsus validatorlar (telefon raqam va XSS tozalash) bilan yozilgan FastAPI serveri.
