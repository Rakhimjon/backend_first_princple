"""
05 production: FastAPI + Pydantic Strict DTO.
Qoida: iflos so'rov service ga kirmaydi — 422 eshikda.
"""

from typing import Optional
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr

app = FastAPI(title="05-validation-production")


class UserCreate(BaseModel):
    # extra="forbid" = mass-assignment himoyasi (role=admin o'tmaydi)
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: StrictStr = Field(min_length=3, max_length=30)
    # EmailStr o'rniga pattern (tashqi dep qo'shmaslik uchun)
    email: StrictStr = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: StrictStr = Field(min_length=8, max_length=72)
    age: Optional[StrictInt] = Field(default=None, ge=0, le=150)


class UserOut(BaseModel):
    username: str
    email: str
    age: Optional[int] = None
    # TANQIDIY: password hech qachon javobda qaytmaydi


@app.post("/users", response_model=UserOut, status_code=201)
def create_user(u: UserCreate):
    # Bu yerga faqat toza DTO keladi. Parolni hash qilish 04-dars ishi.
    return {"username": u.username.strip(), "email": u.email.strip().lower(), "age": u.age}


@app.get("/health")
def health():
    return {"status": "ok"}
