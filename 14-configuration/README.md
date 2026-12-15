# 14-Mavzu: Konfiguratsiya Boshqaruvi

Manba: [14 Configuration Management](https://backend-from-first-principle.vercel.app/14-configuration-management/)

## 0. 5 qatorda mohiyat
1. Kod hamma muhitda **bir xil**. Muhitlar (dev, staging, prod) faqat konfiguratsiya bilan farq qiladi.
2. Sir (parol, API kalit) **hech qachon kodda va git'da** bo'lmaydi.
3. Konfiguratsiya server ishga tushishdan **oldin** tekshiriladi. Xato bo'lsa, server ishga tushmaydi (fail fast).
4. Konfiguratsiya **bitta joyda** o'qiladi. Kodning boshqa joylarida `os.environ` yo'q.
5. Xatoni jim yutib, default qiymat qo'yish taqiqlanadi. `DB_POOL_SIZE=o'n` kelsa, server yiqiladi.

Mobil ilovadagi o'xshashi: Xcode'dagi Debug/Release scheme va `.xcconfig`. Kod bir xil, `API_BASE_URL` har xil.

---

## 1. Konfiguratsiya turlari
| Tur | Misol | Sirmi? | Qachon o'zgaradi |
|---|---|---|---|
| Ilova sozlamasi | `PORT`, `LOG_LEVEL`, timeout | yo'q | kam |
| DB ulanishi | `DB_HOST`, `DB_PASSWORD`, `DB_POOL_SIZE` | parol: ha | kam |
| Tashqi servis | `STRIPE_API_KEY` | ha | rotatsiyada |
| Feature flag | `NEW_CHECKOUT_ENABLED` | yo'q | tez-tez |
| Biznes qoida | `MAX_ORDER_AMOUNT` | yo'q | ba'zan |

## 2. Qayerda saqlanadi
- **Env var**: eng oddiy va hamma joyda ishlaydi. Docker va K8s ham shu orqali beradi.
- **`.env` fayl**: faqat lokal ishlash uchun. **`.gitignore`da bo'lishi shart.** Git'ga faqat `.env.example` tushadi: unda kalit nomlari bor, haqiqiy sir yo'q.
- **Config fayl** (YAML, TOML, JSON): sir bo'lmagan, tuzilmali sozlamalar uchun.
- **Secret manager** (Vault, AWS Parameter Store, GCP Secret Manager): production sirlari uchun. Kirish huquqi, audit, rotatsiya imkonini beradi.

## 3. Ustunlik tartibi
Bir kalit bir nechta manbada bo'lsa, qaysi biri yutadi? Pastdagisi yuqoridagini bosadi:
```
kod default  <  muhitga qarab default  <  .env fayl  <  haqiqiy env var
```
Nega env var eng kuchli? Production'da deploy tizimi (K8s, CI) qiymatni env var orqali beradi. Fayldagi eski qiymat uni bosib qo'ymasligi kerak.

## 4. Muhitga qarab farq
| | development | staging | production |
|---|---|---|---|
| `DB_POOL_SIZE` | 10 | 2 (pul tejash) | 50 |
| `LOG_LEVEL` | debug | info | info (**debug taqiqlangan**) |

Production'da debug log taqiqlangan, chunki debug log so'rov body'sini, ya'ni parol va tokenlarni yozishi mumkin. Bu qoida kodda tekshiriladi: `apply_environment_rules`.

## 5. Sirlar
- `SecretStr`: `print(settings)` qilsangiz `'**********'` chiqadi. Haqiqiy qiymat faqat `.get_secret_value()` bilan olinadi. Bu tasodifiy sizib chiqishdan himoya qiladi.
- **URL ichidagi parol kodlanadi:** `p@ss` bo'lsa, `postgresql://app:p@ss@host` buziladi. `quote()` uni `p%40ss` qiladi.
- **Rotatsiya:** kalit vaqti-vaqti bilan almashtiriladi. Sizib chiqsa, zarar muddati qisqa bo'ladi.
- **Eng kam huquq:** frontend DB parolini bilmaydi. Har servis faqat o'ziga keraklisini oladi.

## 6. Arxitektura (`fastapi_config.py`)
```
.env / env var  ->  Settings (tip + tekshiruv)  ->  get_settings() (bir marta, kesh)
                                                      │
                              lifespan: ishga tushishda tekshiradi (fail fast)
                              endpoint: Depends(get_settings) orqali oladi
```
- Endpoint `Settings`ni o'zi yaratmaydi, tashqaridan oladi (Dependency Injection). Shuning uchun testda boshqa konfiguratsiya berish oson.
- Feature flag: kod ikkala yo'lni ham biladi. Qaysi biri ishlashini `NEW_CHECKOUT_ENABLED` hal qiladi. Yoqish yoki o'chirish uchun deploy kerak emas, faqat restart.

## 7. Saytdagi xatolar va kamchiliklar (tanqid)
| Saytda | Muammo | Biz |
|---|---|---|
| Matnda "env var ustun", rasmda (Fig 3.2) env var **eng oxirgi** | O'ziga zid | Env var eng kuchli, testda isbotlangan |
| Go `getEnvInt` noto'g'ri sonda default qaytaradi | "Fail fast" degan o'z qoidasini buzadi | Noto'g'ri son = xato |
| Izohda "dev=10, staging=2, prod=50", kodda doim 10 | `APP_ENV` hech narsani tanlamaydi | `POOL_SIZE_BY_ENV` haqiqatan ishlaydi |
| `database_url` parolni kodlamaydi | `@` yoki `/` belgisi URL'ni buzadi | `quote()` |
| `.env`ni git'dan chiqarish aytilmagan | Eng ko'p uchraydigan sir sizishi | `.gitignore` + `.env.example` |
| 12-Factor App tilga olinmagan | Mavzuning asosiy manbai | Quyida |
| Feature flag "tez yangilanishi kerak" deyiladi, kodda faqat startda o'qiladi | Va'da va kod mos emas | Ochiq aytamiz: restart kerak. Runtime flag uchun LaunchDarkly yoki Unleash kabi servis kerak |
| Sahifa footer'ida "Chapter 13" | Raqam xato | — |

**12-Factor App, III-qoida:** konfiguratsiya muhitda saqlanadi. Tekshirish usuli: repo'ni hozir ochiq qilsangiz, birorta sir sizib chiqadimi? Agar ha bo'lsa, qoida buzilgan.

## 8. Bu repo'ning o'zida ham shu xato bor
`04-authentication/jwt_from_scratch.py` va `fastapi_auth_production.py` fayllarida `SECRET_KEY` kodga yozilgan va GitHub'ga yuklangan. Bu bob aynan shu xato haqida. Pastdagi 1-vazifa uni tuzatishni so'raydi.

## 9. Fayllar
1. `raw_config.py` — kutubxonasiz: `.env` parse, ustunlik, muhitga qarab default, hamma xatoni birdan aytish, sirni yashirish. `python raw_config.py`
2. `fastapi_config.py` — `pydantic-settings` + `SecretStr` + `lifespan` fail-fast + feature flag.
3. `.env.example` — namuna. `cp .env.example .env`, keyin `uvicorn fastapi_config:app --reload`
4. `test_breaks.py` — 12 test: hamma majburiy maydon birdan, jim default yo'q, muhit qoidalari, ustunlik, sir yashirilgan, URL kodlash, server konfiguratsiyasiz ishga tushmaydi.

## 10. Vazifa (o'zingiz qiling)
1. `04-authentication/fastapi_auth_production.py`dagi `SECRET_KEY`ni env var'ga o'tkazing. Kalit berilmasa, server ishga tushmasin.
2. `.env`siz `uvicorn fastapi_config:app` ni ishga tushiring. Xato xabarini o'qing: qaysi maydonlar yetishmayapti?
3. `.env`da `APP_ENV=production` va `LOG_LEVEL=debug` qo'ying. Nima bo'ladi va nega?

## 11. O'zingni tekshir
1. Nega `.env` git'ga tushmaydi, `.env.example` esa tushadi?
2. `DB_POOL_SIZE=abc` kelsa, default 10 ni qo'yish nega xavfli?
3. `.env`da `PORT=9000`, env var'da `PORT=7000`. Server qaysi portda ochiladi?
4. Feature flag bilan `if` yozish va yangi kod deploy qilish orasidagi farq nima?
