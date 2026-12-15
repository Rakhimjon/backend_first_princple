# 03-Mavzu: Serializatsiya va Deserializatsiya (JSON vs Protocol Buffers)

> **Falsafa**: Kompyuter xotirasidagi (RAM) murakkab obyektlarni tarmoq kabeli (sim) orqali to'g'ridan-to'g'ri uzatib bo'lmaydi. Tarmoq faqat **xom baytlar ketma-ketligi**ni taniy oladi. Ushbu bobda ma'lumot qanday qilib baytlarga aylanadi va nega katta tizimlar JSON o'rniga Protobuf ishlatishini o'rganamiz.

---

## 1. Asosiy Tushunchalar

```mermaid
flowchart LR
    A["Python Dict / Dart Model (RAM Xotirasida)"] -->|Serializatsiya (Encode)| B["Baytlar Oqimi (010101... Sim Orqali)"]
    B -->|Deserializatsiya (Decode)| C["Qabul Qiluvchi Obyekti (RAM Xotirasida)"]
```

* **Serializatsiya (Serialization / Marshalling)**:
  Dasturlash tilidagi ichki ma'lumotlar tuzilmasini (Dictionary, Class, Map) tarmoq orqali uzatish yoki faylga saqlash uchun **tekis baytlar oqimiga (Stream of Bytes)** aylantirish.
* **Deserializatsiya (Deserialization / Unmarshalling)**:
  Tarmoqdan kelgan xom baytlarni o'qib, ularni qabul qiluvchi til (masalan Flutterda Dart Class, Backendda Pydantic Model) tushunadigan xotira obyektiga qayta yig'ish.

---

## 2. JSON: Matnli Format (Inson Tushunadigan)

JSON (JavaScript Object Notation) — butun dunyo veb va mobil ilovalarida eng keng tarqalgan format.

### Afzalliklari:
1. **Inson o'qiy oladi**: Dasturchi brauzer yoki Postmanda JSON'ni bemalol ko'rib, xatosini tushunishi mumkin.
2. **Universal**: Deyarli barcha dasturlash tillarida o'rnatilgan `json.loads()` yoki `jsonDecode()` mavjud.

### ⚠️ Tanqidiy Kamchiliklari (Katta Tizimlarda):
1. **Hajm isrofi (Payload Overhead)**:
   - Har bir so'rovda kalit nomlari qayta-qayta yoziladi (`"user_id": 1, "username": "alex"`).
   - 100,000 ta obyektdan iborat ro'yxatda `"user_id"` degan so'zning o'zi 100,000 marta takrorlanadi!
2. **CPU sarfi (Parse qilish og'irligi)**:
   - Matnli JSON'ni o'qish uchun protsessor (CPU) har bir belgi bo'yicha yurib chiqishi, qo'shtirnoqlar, qavslar va nuqtalarni qidirishi kerak.
3. **Tiplar noaniqligi**:
   - JSON'da bor-yo'g'i `string`, `number`, `boolean`, `null`, `array`, `object` bor. Masalan, `int32`, `int64`, `float`, `double` yoki `DateTime` kabi aniq turlar yo'q.

---

## 3. Protocol Buffers (Protobuf): Ikkilik Format (Mashina Tushunadigan)

Google tomonidan yaratilgan **Protocol Buffers (Protobuf)** — gRPC va mikroxizmatlar (microservices) dunyosining asosi hisoblanadi.

### Qanday ishlaydi?
Protobuf kalit nomlarini (`"username"`, `"email"`) tarmoqqa **UMUMAN YUBORMAYDI**!
U kalitlar o'rniga kichik raqamli teglardan (Field Tag) foydalanadi:

```protobuf
message UserProfile {
  int32 id = 1;        // 1-raqamli maydon
  string username = 2; // 2-raqamli maydon
  bool is_admin = 3;   // 3-raqamli maydon
}
```

Tarmoq orqali jo'natilayotganda:
- `"is_admin": true` o'rniga bor-yo'g'i `0x18 0x01` (2 bayt) ketadi!

---

## 4. Qiyosiy Taqqoslash: JSON vs Protobuf

| Xususiyat | JSON | Protocol Buffers (Protobuf) |
|---|---|---|
| **Formati** | Matnli (ASCII/UTF-8) | Ikkilik (Binary bytes) |
| **Hajmi** | Katta (Ortiqcha kalitlar ko'p) | O'rtacha 3x – 6x kichik |
| **Tezligi** | Sekinroq (CPU matn parse qiladi) | Juda tez (To'g'ridan-to'g'ri xotiraga o'qiladi) |
| **Sxema (Schema)** | Ixtiyoriy (Qat'iy emas) | Majburiy (`.proto` fayl orqali) |
| **Qayerda ishlatiladi?** | Frontend/Mobil va Backend orasida | Backendlararo mikroxizmatlarda (gRPC) |

---

## 5. Ushbu Papkadagi Kod Fayllari:
1. `compare_json_vs_protobuf.py`: JSON va Binary protokollar orasidagi hajm va tezlik farqini o'lchovchi test skripti.
2. `fastapi_serialization.py`: FastAPI va Pydantic yordamida professional ma'lumotlarni saralash (masalan, maxfiy parollarni yashirish — `exclude`).
