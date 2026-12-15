"""
08 production: FastAPI + repo + to'g'ri statuslar.
Qoida: SQL repo da, qoida service da, HTTP controller da (06-dars).
"""

from typing import Optional
import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictStr

app = FastAPI(title="08-db-production")

con = sqlite3.connect(":memory:", check_same_thread=False)
con.row_factory = sqlite3.Row
con.execute("PRAGMA foreign_keys=ON")
con.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL)")
con.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
con.commit()


class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    username: StrictStr = Field(min_length=3, max_length=30)


class UserOut(BaseModel):
    id: int
    username: str


@app.post("/users", response_model=UserOut, status_code=201)
def create_user(u: UserIn):
    try:
        cur = con.execute("INSERT INTO users(username) VALUES(?)", (u.username.strip(),))
        con.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(409, "username band")
    row = con.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"id": row["id"], "username": row["username"]}


@app.get("/users/{username}", response_model=UserOut)
def get_user(username: str):
    # index borligi uchun tez (EXPLAIN da SEARCH)
    row = con.execute("SELECT * FROM users WHERE username=?", (username.strip(),)).fetchone()
    if not row:
        raise HTTPException(404, "topilmadi")
    return {"id": row["id"], "username": row["username"]}


@app.get("/users/{username}/explain")
def explain(username: str):
    plan = con.execute("EXPLAIN QUERY PLAN SELECT * FROM users WHERE username=?", (username,)).fetchall()
    return {"plan": [dict(r) for r in plan]}


@app.get("/health")
def health():
    con.execute("SELECT 1")
    return {"status": "ok"}
