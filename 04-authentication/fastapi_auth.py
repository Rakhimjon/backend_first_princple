"""
04 production: FastAPI + xom JWT (tashqi jwt kutubxonasiz).
Qoida: HTTP faqat eshik, qoida service da, imzo raw_auth da.
"""

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from typing import Optional
from raw_auth import can, create_jwt, hash_password, verify_jwt, verify_password

app = FastAPI(title="04-auth-production")
bearer = HTTPBearer(auto_error=False)

# Demo baza: realda Postgres. Parol HASH saqlanadi, ochig'i yo'q.
USERS: dict[str, dict] = {}


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=72)  # bcrypt limiti 72, odat qilib ol
    role: str = "user"


class LoginIn(BaseModel):
    username: str
    password: str


def current_user(creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer)) -> dict:
    if not creds:
        raise HTTPException(401, "token yo'q: Authorization: Bearer <jwt> bering")
    try:
        return verify_jwt(creds.credentials)
    except ValueError as e:
        raise HTTPException(401, f"token yaroqsiz: {e}")


def require(action: str):
    def dep(u: dict = Depends(current_user)) -> dict:
        if not can(u.get("role", ""), action):
            raise HTTPException(403, "mumkin emas (forbidden): role yetmaydi")
        return u
    return dep


@app.post("/register", status_code=201)
def register(r: RegisterIn):
    if r.username in USERS:
        raise HTTPException(409, "username band")
    if r.role == "admin":
        raise HTTPException(403, "adminni o'zing qo'lda berasan, so'rov bilan emas")
    USERS[r.username] = {"hash": hash_password(r.password), "role": "user", "id": len(USERS) + 1}
    return {"ok": True}


@app.post("/login")
def login(l: LoginIn):
    u = USERS.get(l.username)
    if not u or not verify_password(l.password, u["hash"]):
        # TANQIDIY: qaysi biri xato ekanini aytma (user enum oldini oladi)
        raise HTTPException(401, "login yoki parol xato")
    return {"access_token": create_jwt(u["id"], u["role"]), "token_type": "bearer"}


@app.get("/me")
def me(u: dict = Depends(current_user)):
    return {"sub": u["sub"], "role": u["role"]}


@app.delete("/users/{uid}")
def delete_user(uid: int, u: dict = Depends(require("delete"))):
    return {"deleted": uid, "by": u["sub"]}
