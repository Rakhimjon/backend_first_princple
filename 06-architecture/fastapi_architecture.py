"""
06 production: Controller-Service-Repo + Middleware + Request-ID.
- Controller: HTTP (status, router).
- Service: qoida (409/422 sababi).
- Repo: xotira (realda SQL).
- Middleware: har so'rovga X-Request-ID + vaqt o'lchash.
"""

import time
import uuid
from typing import Dict, Optional
from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, StrictStr
from starlette.middleware.base import BaseHTTPMiddleware

app = FastAPI(title="06-architecture-production")


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        rid = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])
        t0 = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = rid  # iz qoldiramiz: logda shu id bilan topiladi
        response.headers["X-Process-Time-ms"] = str(int((time.perf_counter() - t0) * 1000))
        return response


app.add_middleware(RequestContextMiddleware)


class UserRepo:
    def __init__(self):
        self._db: Dict[str, dict] = {}
        self._seq = 0

    def find(self, username: str) -> Optional[dict]:
        return self._db.get(username.strip().lower())

    def save(self, username: str, email: str) -> dict:
        self._seq += 1
        u = {"id": self._seq, "username": username.strip(), "email": email.strip().lower()}
        self._db[u["username"].lower()] = u
        return u


class UserService:
    def __init__(self, repo: UserRepo):
        self.repo = repo

    def register(self, username: str, email: str):
        if self.repo.find(username):
            return None, "exists"
        return self.repo.save(username, email), None

    def get(self, username: str) -> Optional[dict]:
        return self.repo.find(username)


repo = UserRepo()
service = UserService(repo)


class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    username: StrictStr = Field(min_length=3, max_length=30)
    email: StrictStr = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserOut(BaseModel):
    id: int
    username: str
    email: str


@app.post("/users", response_model=UserOut, status_code=201)
def create_user(u: UserIn):
    user, err = service.register(u.username, u.email)
    if err == "exists":
        from fastapi import HTTPException
        raise HTTPException(409, "username band")
    return user


@app.get("/users/{username}", response_model=UserOut)
def get_user(username: str):
    u = service.get(username)  # controller repo ga to'g'ridan-to'g'ri bormaydi
    if not u:
        from fastapi import HTTPException
        raise HTTPException(404, "topilmadi")
    return u


@app.get("/health")
def health():
    return {"status": "ok"}
