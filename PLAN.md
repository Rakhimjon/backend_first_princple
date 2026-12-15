# Backend Dasturlash Asoslari (First Principles): O'quv Rejasi (PLAN)

> **Falsafa**: Freymvorklar (FastAPI, Express, Django, Spring) vaqt o'tishi bilan o'zgaradi yoki eskiradi. Lekin ularning ostidagi fundamental tushunchalar — **HTTP, TCP soketlar, concurrency (parallelizm), ma'lumotlar tuzilmasi, kesh strategiyalari va taqsimlangan tizimlar** o'zgarmaydi. "First Principles" (Tub mohiyatidan) o'rganish — bu mashinani shunchaki haydash emas, uning dvigateli qanday ishlashini tushunish demakdir.

---

## 🎯 3 Bosqichli O'rganish Metodikasi

Har bir mavzuda quyidagi 3 qadamni bajaramiz:
1. **1-Qadam — "Nima uchun?" va Xom Mexanizm (Hech qanday freymvorksiz)**: Biz Sof Python kutubxonalari (masalan, `socket`, xom baytlar, matn parse qilish) orqali tarmoqda baytlar qanday oqishini qo'lda yozamiz.
2. **2-Qadam — Ishlab chiqarish (Production) standarti**: Sanoatda qabul qilingan toza arxitektura va freymvork (FastAPI, Pydantic, SQLAlchemy/asyncpg) orqali realizatsiya qilamiz.
3. **3-Qadam — Production'da nima buziladi va uni qanday tuzatamiz**: Yuqori yuklama (High Concurrency), sekin so'rovlar, xotira to'lishi (Memory leak) va poyga holatlarini (Race condition) simulyatsiya qilamiz.

---

## 🗺️ 6 ta Bosqich va 26 ta Asosiy Mavzu

### 1-Bosqich: Tarmoq Asoslari va Protokollar (01 – 05)
* **01. HTTP va CORS**:
  - HTTP/1.1 va HTTP/2 baytlar oqimi.
  - Xom TCP soketlar orqali HTTP so'rovlarni qabul qilish.
  - Nega Flutter/Mobile dasturlarda CORS xatosi chiqmaydi-yu, brauzerda chiqadi?
  - Preflight `OPTIONS` so'rovlari va `Access-Control-Allow-*` sarlavhalari (headers).
* **02. Backendda Routing (Marshrutlash)**:
  - Nega oddiy Regex ro'yxati O(N) bo'lib, katta loyihalarda sekinlashadi?
  - Radix Tree (Prefix Trie) algoritmi asosida O(K) tezlikdagi shaxsiy routerni yaratish (`/users/:id`).
* **03. Serializatsiya va Deserializatsiya**:
  - Matnli JSON vs Ikkilik (Binary) Protocol Buffers (Protobuf).
  - Bayt o'lchami, xotira sarfi va CPU parse qilish tezligini solishtirish.
* **04. Autentifikatsiya va Avtorizatsiya**:
  - Sessiyalar (Cookies) vs Stateless JWT (JSON Web Tokens).
  - Parollarni xavfsiz xeshlash (Bcrypt, Argon2id, Salt va Cost factor).
  - RBAC (Ruxsatlar tizimi) va OAuth 2.0 PKCE mexanizmi.
* **05. Validatsiya va DTO (Data Transfer Objects)**:
  - Ma'lumotlar yaxlitligi va sanitizatsiya.
  - Noto'g'ri so'rovlarni biznes logikaga yetmasdanoq `422 Unprocessable Entity` orqali to'xtatish.

---

### 2-Bosqich: Arxitektura va Ma'lumotlar Bazasi (06 – 10)
* **06. Qatlamli Arxitektura (Controller-Service-Repository)**:
  - HTTP qatlami (Controller), Biznes logika (Service) va Ma'lumotlar bazasi (Repository)ni ajratish.
* **07. Ma'lumotlar Bazalari va Connection Pooling**:
  - Connection Pool qanday ishlaydi va u tugasa nega 504 Gateway Timeout yuz beradi?
  - B-Tree indekslar, `EXPLAIN ANALYZE`, ACID tranzaksiyalari, Isolation darajalari.
* **08. Kesh Strategiyalari (Redis)**:
  - Cache-aside, Write-through, Write-behind.
  - TTL, Kesh yo'qotilishi (Cache stampede / Thundering herd) muammosini hal qilish.
* **09. Asinxron Vazifalar va Navbatlar (Task Queues)**:
  - Og'ir ishlarni (email yuborish, fayl qayta ishlash) fonda bajarish (Celery / Background tasks).
  - Retry (qayta urinish), Eksponentsial kutish (Exponential backoff), Idempotentlik.
* **10. To'liq Matnli Qidiruv (Full-Text Search)**:
  - Teskari indeks (Inverted index), Tokenizatsiya, TF-IDF va Elasticsearch asoslari.

---

### 3-Bosqich: Ishonchlilik, Xavfsizlik va Observability (11 – 16)
* **11. Xatolarni Boshqarish va Circuit Breaker**:
  - Bir tizim qulaganda butun server zanjirini saqlab qolish (Fault Tolerance).
* **12. Yuqori Tezlikdagi gRPC**:
  - REST va RPC farqi, HTTP/2 multiplekslash, oqimli (streaming) aloqa.
* **13. Konfiguratsiya Boshqaruvi**:
  - 12-Factor App tamoyillari, `.env` fayllar va maxfiy kalitlarni xavfsiz boshqarish.
* **14. Observability (Kuzatuvchanlik)**:
  - Strukturaviy Loglar (JSON), Metrikalar (Prometheus) va Tarqalgan Kuzatuv (Distributed Tracing).
* **15. Graceful Shutdown va Health Checks**:
  - Server o'chayotganda `SIGTERM` signali, mavjud ulanishlarni uzmasdan toza to'xtatish.
* **16. Backend Xavfsizligi (OWASP Top 10)**:
  - SQL Injection, XSS, CSRF, Rate Limiting (Token Bucket algoritmi).

---

### 4-Bosqich: Kengayish (Scaling) va Concurrency (17 – 19)
* **17. Masshtablash 1-qism**: Reverse Proxy (Nginx) va Load Balancer (Yuk taqsimlagich).
* **18. Masshtablash 2-qism**: Bazani replikatsiya qilish (Read-replicas), Sharding, CAP teoremasi.
* **19. Concurrency (Parallelizm)**:
  - Event Loop (AsyncIO) vs OS Threadlari.
  - I/O-bound (kutishga asoslangan) vs CPU-bound (hisoblashga asoslangan) vazifalar.

---

### 5-Bosqich: Cloud Native va Taqsimlangan Tizimlar (20 – 25)
* **20. Docker**: Konteynerizatsiya, multi-stage build, minimal xavfsiz imidjlar.
* **21. CI/CD**: Avtomatlashtirilgan testlar va ishlab chiqarishga uzluksiz yetkazish.
* **22. Kubernetes (K8s) Asoslari**: Podlar, Servislar, Ingress, `readiness` va `liveness` problari.
* **23. Avtomatlashtirilgan Testlash**: Unit, Integratsion va E2E testlar.
* **24. Xabarlar Brokeri (Message Brokers)**: Kafka vs RabbitMQ, Event-driven arxitektura.
* **25. Haqiqiy Vaqtdagi WebSockets**: Ikki tomonlama ochiq TCP aloqa (chat, bildirishnomalar).

---

### 6-Bosqich: Zamonaviy AI Backend (26)
* **26. AI Agentlar va Backend Integratsiyasi**:
  - LLM Funksiyalarini chaqirish (Tool Calling), cheklangan agent tsikllari (LangGraph), xavfsiz backend muhitida bajarish.
