"""
04: Auth tub mohiyatidan — HECH QANDAY kutubxonasiz (faqat stdlib).
O'xshatish:
- Session = mehmonxona kaliti. Kalit eshikda (server xotirada) tekshiriladi.
- JWT = muhrlangan xat. Muhr (imzo) buzilmagan bo'lsa ishonamiz, server eslab qolmaydi.

Bu faylda: parol hash + JWT qo'lda + session + RBAC.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Optional, Tuple

SECRET = b"dev-secret-32-bayt-bo'lishi-shart"  # realda env dan, 32+ bayt


# ---------- 1. Parol: hech qachon ochiq saqlama ----------
def hash_password(password: str, salt: Optional[bytes] = None) -> str:
    """PBKDF2: salt + 100k takror. Bir xil parol -> har safar boshqa hash."""
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)
    return f"{salt.hex()}${dk.hex()}"


def verify_password(password: str, stored: str) -> bool:
    salt_hex, _ = stored.split("$")
    candidate = hash_password(password, bytes.fromhex(salt_hex))
    # hmac.compare_digest — vaqt bo'yicha hujumga qarshi (oddiy == emas)
    return hmac.compare_digest(candidate, stored)


# ---------- 2. JWT qo'lda: header.payload.signature ----------
def _b64url_encode(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def create_jwt(user_id: int, role: str, ttl_sec: int = 3600) -> str:
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64url_encode(json.dumps({
        "sub": user_id, "role": role,
        "exp": int(time.time()) + ttl_sec,  # o'lish vaqti shart!
    }).encode())
    signing_input = f"{header}.{payload}".encode()
    sig = hmac.new(SECRET, signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(sig)}"


def verify_jwt(token: str) -> dict:
    """Xatolarni jim yutmaydi — sababini aytadi. Hammasi 401 ga aylanadi."""
    try:
        header_b, payload_b, sig_b = token.split(".")
    except ValueError:
        raise ValueError("format 3 qism bo'lishi shart")
    header = json.loads(_b64url_decode(header_b))
    # TANQIDIY: alg=none hujumi. Server faqat HS256 qabul qiladi.
    if header.get("alg") != "HS256":
        raise ValueError(f"alg rad etildi: {header.get('alg')}")
    signing_input = f"{header_b}.{payload_b}".encode()
    expected = hmac.new(SECRET, signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(_b64url_decode(sig_b), expected):
        raise ValueError("imzo soxta (tampered)")
    payload = json.loads(_b64url_decode(payload_b))
    if payload.get("exp", 0) < time.time():
        raise ValueError("token o'lgan (expired)")
    return payload


# ---------- 3. Session: server eslab qoladi ----------
sessions: dict[str, dict] = {}  # realda Redis; demo uchun dict


def create_session(user_id: int, role: str) -> str:
    sid = secrets.token_urlsafe(32)
    sessions[sid] = {"sub": user_id, "role": role, "exp": time.time() + 3600}
    return sid


# ---------- 4. RBAC: kim nima qila oladi ----------
PERMISSIONS = {"user": {"read"}, "admin": {"read", "delete"}}


def can(role: str, action: str) -> bool:
    return action in PERMISSIONS.get(role, set())


if __name__ == "__main__":
    # Ko'z bilan ko'rish
    h1 = hash_password("salom123")
    h2 = hash_password("salom123")
    print(f"Bir xil parol, boshqa hash:\n {h1[:40]}...\n {h2[:40]}...")
    assert h1 != h2 and verify_password("salom123", h1) and not verify_password("xato", h1)

    tok = create_jwt(99, "admin")
    print(f"\nJWT: {tok[:60]}...")
    print("verify:", verify_jwt(tok))

    # Buzish urinishlari
    try:
        verify_jwt(tok[:-4] + "xxxx")  # imzo buzildi
    except ValueError as e:
        print("soxta imzo ushlandi:", e)

    old = create_jwt(1, "user", ttl_sec=-10)  # o'lgan token
    try:
        verify_jwt(old)
    except ValueError as e:
        print("o'lgan token ushlandi:", e)

    # alg=none hujumi
    fake_h = _b64url_encode(json.dumps({"alg": "none"}).encode())
    try:
        verify_jwt(f"{fake_h}.x.y")
    except ValueError as e:
        print("alg=none ushlandi:", e)

    print("\nRBAC: admin delete?", can("admin", "delete"), "| user delete?", can("user", "delete"))
    print("OK: hamma xom mexanizm ishladi")
