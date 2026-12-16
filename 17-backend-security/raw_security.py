#
#  raw_security.py
#  17-backend-security
#
#  Created by Rakhim Abdullayev on 16.12.2026.
#
"""
17 xom: hujumlar va himoyalar, faqat standart kutubxona bilan.

Har bo'limda avval hujum ishlaydi, keyin himoya uni to'xtatadi:
1. SQL injection:      satr ulash vs parametrli so'rov (sqlite3)
2. Command injection:  shell=True vs argumentlar ro'yxati (subprocess)
3. Parol saqlash:      sha256 vs tuz + sekin xesh (pbkdf2)
4. Timing leak:        "foydalanuvchi yo'q" javobi tezroq qaytadi
5. Rate limiting:      token bucket
6. BOLA:               egalik tekshiruvi WHERE ichida

Ishga tushirish: python raw_security.py
"""

import hashlib
import hmac
import os
import sqlite3
import subprocess
import time


def db():
    conn = sqlite3.connect(":memory:")
    conn.executescript("""
        CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, password TEXT);
        INSERT INTO users VALUES (1, 'alice@x.uz', 'secret1'), (2, 'bob@x.uz', 'secret2');
        CREATE TABLE invoices (id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER);
        INSERT INTO invoices VALUES (10, 1, 500), (11, 2, 900);
    """)
    return conn


# ---------------------------------------------------------------------------
# 1. SQL injection
# ---------------------------------------------------------------------------
def login_vulnerable(conn, email, password):
    # Foydalanuvchi matni SQL KODI bo'lib qoladi
    sql = f"SELECT id FROM users WHERE email = '{email}' AND password = '{password}'"
    return conn.execute(sql).fetchall()


def login_safe(conn, email, password):
    # Shablon va ma'lumot alohida ketadi. Driver ma'lumotni hech qachon kod deb o'qimaydi.
    sql = "SELECT id FROM users WHERE email = ? AND password = ?"
    return conn.execute(sql, (email, password)).fetchall()


def demo_sql_injection():
    conn = db()
    payload = "' OR '1'='1' --"
    stolen = login_vulnerable(conn, payload, "nimadir")
    print(f"1) SQL injection: email={payload!r}")
    print(f"   zaif:   {len(stolen)} ta foydalanuvchi qaytdi (parolsiz kirdi)")
    assert len(stolen) == 2

    safe = login_safe(conn, payload, "nimadir")
    print(f"   xavfsiz: {len(safe)} ta (payload oddiy matn bo'lib qoldi)")
    assert safe == []

    # executescript() bir nechta buyruqni bajaradi. "; DROP TABLE" shu yerda ishlaydi.
    conn.executescript("SELECT * FROM users WHERE email = 'x'; DROP TABLE invoices; --'")
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    print(f"   '; DROP TABLE' dan keyin jadvallar: {sorted(tables)}")
    assert "invoices" not in tables


# ---------------------------------------------------------------------------
# 2. Command injection
# ---------------------------------------------------------------------------
def demo_command_injection():
    filename = "rasm.jpg; echo PWNED"
    vulnerable = subprocess.run(f"echo processing {filename}", shell=True,
                                capture_output=True, text=True).stdout
    safe = subprocess.run(["echo", "processing", filename],
                          capture_output=True, text=True).stdout
    print(f"\n2) Command injection: filename={filename!r}")
    print(f"   shell=True:  {vulnerable.splitlines()}")
    print(f"   ro'yxat:     {safe.splitlines()}")
    assert vulnerable.splitlines() == ["processing rasm.jpg", "PWNED"]  # 2-buyruq bajarildi
    assert safe.splitlines() == ["processing rasm.jpg; echo PWNED"]    # ";" oddiy belgi

    # Ro'yxat shell'ni o'chiradi, lekin "-" bilan boshlangan argumentni emas
    flag = subprocess.run(["echo", "-n", "x"], capture_output=True, text=True).stdout
    print(f"   argument injection: echo '-n' ni flag deb oldi, natija {flag!r} (yangi qator yo'q)")
    assert flag == "x"


# ---------------------------------------------------------------------------
# 3. Parol saqlash
# ---------------------------------------------------------------------------
ITERATIONS = 200_000  # sekinlik = himoya. OWASP pbkdf2-sha256 uchun 600 000 tavsiya qiladi.


def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return salt + digest


def verify_password(password, stored):
    salt, digest = stored[:16], stored[16:]
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return hmac.compare_digest(candidate, digest)  # doimiy vaqtda solishtirish


def demo_passwords():
    print("\n3) Parol saqlash")
    a = hashlib.sha256(b"qwerty123").hexdigest()
    b = hashlib.sha256(b"qwerty123").hexdigest()
    print(f"   sha256: ikki foydalanuvchi, bir xil xesh = {a == b}. Rainbow table bitta qidiruvda topadi.")
    assert a == b

    h1, h2 = hash_password("qwerty123"), hash_password("qwerty123")
    print(f"   tuz bilan: bir xil parol, xeshlar har xil = {h1 != h2}")
    assert h1 != h2 and verify_password("qwerty123", h1) and not verify_password("qwerty12", h1)

    start = time.perf_counter()
    for i in range(100_000):
        hashlib.sha256(b"guess%d" % i).digest()
    fast = (time.perf_counter() - start) / 100_000
    start = time.perf_counter()
    hash_password("guess")
    slow = time.perf_counter() - start
    print(f"   1 taxmin: sha256 {fast * 1e6:.2f} mks, pbkdf2 {slow * 1000:.0f} ms (~{slow / fast:,.0f} marta sekin)")
    assert slow / fast > 1000


# ---------------------------------------------------------------------------
# 4. Timing leak: email mavjudligi javob vaqtidan bilinadi
# ---------------------------------------------------------------------------
USERS = {"alice@x.uz": hash_password("secret1")}
DUMMY_HASH = hash_password("dummy")  # yo'q foydalanuvchi uchun ham xesh hisoblanadi


def login_leaky(email, password):
    stored = USERS.get(email)
    if stored is None:
        return False  # darhol qaytdi: xesh hisoblanmadi
    return verify_password(password, stored)


def login_constant(email, password):
    stored = USERS.get(email)
    ok = verify_password(password, stored or DUMMY_HASH)  # har doim bitta xesh
    return ok and stored is not None


def timed(fn, email):
    start = time.perf_counter()
    fn(email, "xato-parol")
    return time.perf_counter() - start


def demo_timing():
    print("\n4) Timing leak (ikkala holatda ham javob 'email yoki parol xato')")
    for fn in (login_leaky, login_constant):
        known = timed(fn, "alice@x.uz")
        unknown = timed(fn, "yoq@x.uz")
        print(f"   {fn.__name__:15} bor email {known * 1000:6.1f} ms, yo'q email {unknown * 1000:6.1f} ms")
        if fn is login_leaky:
            assert unknown < known / 10  # hujumchi qaysi email ro'yxatdan o'tganini biladi
        else:
            assert unknown > known / 2


# ---------------------------------------------------------------------------
# 5. Rate limiting: token bucket
# ---------------------------------------------------------------------------
class TokenBucket:
    """capacity ta token. Har so'rov 1 token oladi. Tokenlar sekundiga rate ta to'ladi."""

    def __init__(self, capacity, rate, clock=time.monotonic):
        self.capacity, self.rate, self.clock = capacity, rate, clock
        self.tokens, self.updated = float(capacity), clock()

    def allow(self):
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


def demo_rate_limit():
    now = [0.0]
    bucket = TokenBucket(capacity=5, rate=5 / 60, clock=lambda: now[0])  # daqiqasiga 5 ta
    burst = [bucket.allow() for _ in range(7)]
    print(f"\n5) Token bucket (5/daqiqa): 7 ta ketma-ket urinish = {burst}")
    assert burst == [True] * 5 + [False] * 2
    now[0] += 12  # 12 soniyada 1 token to'ladi
    after = [bucket.allow(), bucket.allow()]
    print(f"   12 soniyadan keyin: {after}")
    assert after == [True, False]
    print("   parolni brute-force qilish: 10^6 taxmin / 5 daqiqasiga = 200 000 daqiqa = ~139 kun")


# ---------------------------------------------------------------------------
# 6. BOLA: boshqaning invoice'ini ID bilan olish
# ---------------------------------------------------------------------------
def get_invoice_vulnerable(conn, invoice_id, current_user_id):
    return conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()


def get_invoice_safe(conn, invoice_id, current_user_id):
    # current_user_id URL'dan emas, sessiyadan keladi
    return conn.execute("SELECT * FROM invoices WHERE id = ? AND user_id = ?",
                        (invoice_id, current_user_id)).fetchone()


def demo_bola():
    conn = db()
    bob = 2
    print("\n6) BOLA: bob alice'ning invoice'ini (id=10) so'raydi")
    print(f"   zaif:    {get_invoice_vulnerable(conn, 10, bob)}  (parametrli so'rov, lekin baribir teshik)")
    print(f"   xavfsiz: {get_invoice_safe(conn, 10, bob)}  -> 404, xuddi yo'q invoice kabi")
    assert get_invoice_vulnerable(conn, 10, bob) == (10, 1, 500)
    assert get_invoice_safe(conn, 10, bob) is None
    assert get_invoice_safe(conn, 11, bob) == (11, 2, 900)


if __name__ == "__main__":
    demo_sql_injection()
    demo_command_injection()
    demo_passwords()
    demo_timing()
    demo_rate_limit()
    demo_bola()
    print("\nHamma qoida tasdiqlandi.")
