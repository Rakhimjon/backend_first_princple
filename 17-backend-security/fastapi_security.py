#
#  fastapi_security.py
#  17-backend-security
#
#  Created by Rakhim Abdullayev on 16.12.2026.
#
"""
17 production: xavfsiz login, sessiya, rate limiting, BOLA/BFLA, security header'lar.

Qatlamlar:
- Repository: faqat parametrli SQL. Egalik tekshiruvi WHERE ichida (BOLA).
- Service:    login qoidalari: doimiy vaqt (dummy hash), umumiy xato matni,
              akkaunt bo'yicha bloklash. HTTP'ni bilmaydi.
- Controller: IP bo'yicha rate limit, cookie flag'lari, rol tekshiruvi (BFLA),
              xatoni HTTP kodga aylantirish, security header'lar.

Ishga tushirish: uvicorn fastapi_security:app
Demo foydalanuvchilar: alice@x.uz / alice-pass-1, bob@x.uz / bob-pass-1, admin@x.uz / admin-pass-1
Lokal HTTP'da cookie ishlashi uchun: COOKIE_SECURE=0 uvicorn fastapi_security:app
"""

import os
import secrets
import sqlite3
import threading
import time
from typing import Callable, Dict, List, Optional

import bcrypt
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))     # ~250 ms. Testda 4.
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1") == "1"     # faqat HTTPS orqali yuboriladi
SESSION_TTL = 7 * 24 * 3600
COOKIE_NAME = "session"

SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains",
}


# =============================================================================
# Xatolar (Service tilida, HTTP kodsiz)
# =============================================================================
class InvalidCredentials(Exception):
    pass


class AccountLocked(Exception):
    def __init__(self, retry_after: int):
        self.retry_after = retry_after


class NotFound(Exception):
    pass


# =============================================================================
# Repository: faqat parametrli so'rov. Hech qayerda f-string SQL yo'q.
# =============================================================================
class Database:
    def __init__(self):
        # sqlite3 ulanishi thread'lar orasida xavfsiz emas: FastAPI sync endpoint'lari
        # threadpool'da ishlaydi, shuning uchun har so'rov qulf ostida.
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.lock = threading.Lock()
        self.conn.executescript("""
            CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT UNIQUE, password_hash BLOB, role TEXT);
            CREATE TABLE invoices (id INTEGER PRIMARY KEY, user_id INTEGER, amount INTEGER);
        """)

    def query(self, sql: str, params: tuple = ()) -> List[tuple]:
        with self.lock:
            rows = self.conn.execute(sql, params).fetchall()
            self.conn.commit()
            return rows


class UserRepo:
    def __init__(self, db: Database):
        self.db = db

    def add(self, email: str, password_hash: bytes, role: str) -> int:
        self.db.query("INSERT INTO users (email, password_hash, role) VALUES (?, ?, ?)",
                      (email, password_hash, role))
        return self.db.query("SELECT id FROM users WHERE email = ?", (email,))[0][0]

    def find_by_email(self, email: str) -> Optional[dict]:
        rows = self.db.query("SELECT id, email, password_hash, role FROM users WHERE email = ?", (email,))
        return dict(zip(("id", "email", "password_hash", "role"), rows[0])) if rows else None

    def find_by_id(self, user_id: int) -> Optional[dict]:
        rows = self.db.query("SELECT id, email, role FROM users WHERE id = ?", (user_id,))
        return dict(zip(("id", "email", "role"), rows[0])) if rows else None

    def list_all(self) -> List[dict]:
        rows = self.db.query("SELECT id, email, role FROM users ORDER BY id")
        return [dict(zip(("id", "email", "role"), r)) for r in rows]


class InvoiceRepo:
    def __init__(self, db: Database):
        self.db = db

    def add(self, invoice_id: int, user_id: int, amount: int) -> None:
        self.db.query("INSERT INTO invoices VALUES (?, ?, ?)", (invoice_id, user_id, amount))

    def get_owned(self, invoice_id: int, user_id: int) -> Optional[dict]:
        # BOLA himoyasi: egalik WHERE ichida. "Topib, keyin tekshirish" emas.
        rows = self.db.query("SELECT id, amount FROM invoices WHERE id = ? AND user_id = ?",
                             (invoice_id, user_id))
        return {"id": rows[0][0], "amount": rows[0][1]} if rows else None


class SessionStore:
    """Redis o'rnida. Stateful sessiya: o'chirildi = darhol bekor (JWT'da bunday emas)."""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self.rows: Dict[str, tuple] = {}
        self.clock = clock

    def create(self, user_id: int) -> str:
        session_id = secrets.token_urlsafe(32)  # 256 bit CSPRNG. random.random() emas.
        self.rows[session_id] = (user_id, self.clock() + SESSION_TTL)
        return session_id

    def get_user_id(self, session_id: str) -> Optional[int]:
        row = self.rows.get(session_id)
        if not row or row[1] < self.clock():
            self.rows.pop(session_id, None)
            return None
        return row[0]

    def delete(self, session_id: str) -> None:
        self.rows.pop(session_id, None)


# =============================================================================
# Rate limiting
# =============================================================================
class TokenBucket:
    def __init__(self, capacity: int, per_seconds: float, clock: Callable[[], float]):
        self.capacity, self.rate, self.clock = capacity, capacity / per_seconds, clock
        self.tokens, self.updated = float(capacity), clock()

    def take(self) -> float:
        """0 = ruxsat. Aks holda keyingi token uchun kutish soniyasi."""
        now = self.clock()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens >= 1:
            self.tokens -= 1
            return 0.0
        return (1 - self.tokens) / self.rate


class IpRateLimiter:
    """1-qatlam: IP bo'yicha. Xotirada, ya'ni bitta instance uchun. Ko'p instance: Redis (09-bob)."""

    def __init__(self, capacity: int, per_seconds: float, clock: Callable[[], float] = time.monotonic):
        self.capacity, self.per_seconds, self.clock = capacity, per_seconds, clock
        self.buckets: Dict[str, TokenBucket] = {}

    def check(self, ip: str) -> float:
        bucket = self.buckets.setdefault(ip, TokenBucket(self.capacity, self.per_seconds, self.clock))
        return bucket.take()


class AccountLockout:
    """2-qatlam: akkaunt bo'yicha. Oynada max_failures ta xato bo'lsa, akkaunt bloklanadi."""

    def __init__(self, max_failures: int = 5, window: int = 15 * 60, clock: Callable[[], float] = time.monotonic):
        self.max_failures, self.window, self.clock = max_failures, window, clock
        self.failures: Dict[str, List[float]] = {}

    def _recent(self, email: str) -> List[float]:
        cutoff = self.clock() - self.window
        recent = [t for t in self.failures.get(email, []) if t > cutoff]
        self.failures[email] = recent
        return recent

    def retry_after(self, email: str) -> int:
        recent = self._recent(email)
        if len(recent) < self.max_failures:
            return 0
        return int(recent[0] + self.window - self.clock()) + 1

    def record_failure(self, email: str) -> None:
        self._recent(email).append(self.clock())

    def reset(self, email: str) -> None:
        self.failures.pop(email, None)


# =============================================================================
# Service
# =============================================================================
def hash_password(password: str) -> bytes:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(BCRYPT_ROUNDS))


class AuthService:
    def __init__(self, users: UserRepo, sessions: SessionStore, lockout: AccountLockout):
        self.users, self.sessions, self.lockout = users, sessions, lockout
        # Yo'q foydalanuvchi uchun ham bitta bcrypt ishlaydi: javob vaqti email borligini aytmaydi
        self.dummy_hash = hash_password(secrets.token_hex(16))

    def login(self, email: str, password: str) -> str:
        email = email.strip().lower()
        wait = self.lockout.retry_after(email)
        if wait:
            raise AccountLocked(wait)  # to'g'ri parol ham o'tmaydi

        user = self.users.find_by_email(email)
        stored = user["password_hash"] if user else self.dummy_hash
        password_ok = bcrypt.checkpw(password.encode(), stored)  # ichida doimiy vaqtda solishtiradi
        if not (user and password_ok):
            # Yo'q email ham hisoblanadi: aks holda bloklanish email borligini oshkor qiladi
            self.lockout.record_failure(email)
            raise InvalidCredentials()

        self.lockout.reset(email)
        return self.sessions.create(user["id"])

    def user_for_session(self, session_id: Optional[str]) -> Optional[dict]:
        user_id = self.sessions.get_user_id(session_id) if session_id else None
        return self.users.find_by_id(user_id) if user_id else None

    def logout(self, session_id: str) -> None:
        self.sessions.delete(session_id)


class InvoiceService:
    def __init__(self, invoices: InvoiceRepo):
        self.invoices = invoices

    def get(self, invoice_id: int, user_id: int) -> dict:
        invoice = self.invoices.get_owned(invoice_id, user_id)
        if not invoice:
            raise NotFound()  # "boshqaniki" va "yo'q" bir xil javob
        return invoice


# =============================================================================
# Controller (DTO + HTTP)
# =============================================================================
class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def bcrypt_limit(cls, value: str) -> str:
        # bcrypt 72 BAYTdan uzun parolda ValueError beradi (500). Kirill/emoji: 1 belgi = 2-4 bayt.
        if len(value.encode()) > 72:
            raise ValueError("password is longer than 72 bytes")
        return value


def create_app(clock: Callable[[], float] = time.monotonic) -> FastAPI:
    db = Database()
    users = UserRepo(db)
    invoices = InvoiceRepo(db)
    auth = AuthService(users, SessionStore(clock), AccountLockout(clock=clock))
    invoice_service = InvoiceService(invoices)
    ip_limiter = IpRateLimiter(capacity=10, per_seconds=60, clock=clock)

    alice = users.add("alice@x.uz", hash_password("alice-pass-1"), "user")
    bob = users.add("bob@x.uz", hash_password("bob-pass-1"), "user")
    users.add("admin@x.uz", hash_password("admin-pass-1"), "admin")
    invoices.add(10, alice, 500)
    invoices.add(11, bob, 900)

    app = FastAPI(title="17-security-production")
    app.state.auth = auth

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.update(SECURITY_HEADERS)
        return response

    @app.exception_handler(InvalidCredentials)
    async def invalid_credentials(_request, _exc):
        # Bitta matn: "email yo'q" va "parol xato" farqlanmaydi
        return JSONResponse({"detail": "invalid email or password"}, status_code=401)

    @app.exception_handler(AccountLocked)
    async def locked(_request, exc: AccountLocked):
        return JSONResponse({"detail": "too many attempts"}, status_code=429,
                            headers={"Retry-After": str(exc.retry_after)})

    @app.exception_handler(NotFound)
    async def not_found(_request, _exc):
        return JSONResponse({"detail": "not found"}, status_code=404)

    def ip_rate_limit(request: Request) -> None:
        # request.client.host = TCP ulanish manzili. X-Forwarded-For'ga ishonilmaydi:
        # uni mijoz o'zi yozadi. Proxy ortida faqat o'z proxy'ingiz qo'ygan qiymat ishonchli.
        wait = ip_limiter.check(request.client.host)
        if wait:
            raise HTTPException(429, "too many requests", headers={"Retry-After": str(int(wait) + 1)})

    def current_user(request: Request) -> dict:
        user = auth.user_for_session(request.cookies.get(COOKIE_NAME))
        if not user:
            raise HTTPException(401, "not authenticated")
        return user

    def require_role(role: str):
        def check(user: dict = Depends(current_user)) -> dict:
            if user["role"] != role:
                raise HTTPException(403, "forbidden")
            return user
        return check

    @app.post("/v1/login", dependencies=[Depends(ip_rate_limit)])
    def login(body: LoginIn, response: Response):
        session_id = auth.login(body.email, body.password)
        response.set_cookie(COOKIE_NAME, session_id, max_age=SESSION_TTL, path="/",
                            httponly=True,        # JS (document.cookie) o'qiy olmaydi: XSS sessiyani o'g'irlay olmaydi
                            secure=COOKIE_SECURE,  # faqat HTTPS
                            samesite="strict")    # boshqa saytdan kelgan so'rovga qo'shilmaydi: CSRF
        return {"status": "ok"}

    @app.post("/v1/logout", status_code=204)
    def logout(request: Request, response: Response, _user: dict = Depends(current_user)):
        auth.logout(request.cookies[COOKIE_NAME])
        # O'chirishda ham xuddi shu path va flag'lar, aks holda eski cookie qoladi
        response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=COOKIE_SECURE, samesite="strict")

    @app.get("/v1/me")
    def me(user: dict = Depends(current_user)):
        return user

    @app.get("/v1/invoices/{invoice_id}")
    def get_invoice(invoice_id: int, user: dict = Depends(current_user)):
        return invoice_service.get(invoice_id, user["id"])  # user_id URL'dan emas, sessiyadan

    # BFLA: rol tekshiruvi router darajasida. Keyin qo'shilgan admin endpoint uni chetlab o'tolmaydi.
    admin = APIRouter(prefix="/v1/admin", dependencies=[Depends(require_role("admin"))])

    @admin.get("/users")
    def list_users():
        return users.list_all()

    app.include_router(admin)
    return app


app = create_app()
