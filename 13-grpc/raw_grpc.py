"""
12: gRPC ruhi — kutubxonasiz (stdlib only).
O'xshatish:
- REST = pochta manzili (GET /users/42).
- gRPC = telefon qo'ng'irog'i (GetUser(42)).

3 ustun: shartnoma (.proto) + binary + HTTP/2 (multiplex + streaming).
4 shakl: unary, server-stream, client-stream, bidi.
"""

import struct
import time
from typing import Dict, Generator, List


# ---------- 1. Shartnoma (proto o'rniga dict-schema) ----------
# proto bo'lsa: rpc GetUser(GetUserRequest) returns (User);
CONTRACT = {
    "GetUser": {"in": {"id": "int"}, "out": {"id": "int", "name": "str"}},
}

USERS = {42: {"id": 42, "name": "Aziz"}}


def check_contract(method: str, payload: dict):
    schema = CONTRACT.get(method)
    if not schema:
        raise ValueError("noma'lum method (shartnoma buzildi)")
    for k, t in schema["in"].items():
        if k not in payload:
            raise ValueError(f"{k} shart (422 o'rni)")
        if t == "int" and not isinstance(payload[k], int):
            raise ValueError(f"{k} int bo'lishi shart (Strict esingdami?)")


# ---------- 2. Binary framing (gRPC DATA ramkasi soddasi) ----------
# Har xabar: [4 bayt uzunlik][baytlar]. Oquvchi chegarani biladi.
def frame(payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + payload


def unframe(buf: bytes) -> List[bytes]:
    out = []
    i = 0
    while i + 4 <= len(buf):
        (n,) = struct.unpack(">I", buf[i:i + 4])
        i += 4
        out.append(buf[i:i + n])
        i += n
    return out


# ---------- 3. 4 shakl ----------
def get_user_unary(user_id: int) -> dict:
    check_contract("GetUser", {"id": user_id})
    u = USERS.get(user_id)
    if not u:
        raise LookupError("404 o'rni: topilmadi")
    return u


def list_orders_server_stream(user_id: int) -> Generator[dict, None, None]:
    for oid in range(1, 4):  # server bo'lib-bo'lib beradi
        yield {"order_id": oid, "user_id": user_id}


def sum_amounts_client_stream(amounts: List[int]) -> dict:
    return {"count": len(amounts), "total_cents": sum(amounts)}


def chat_bidi(messages: Generator[str, None, None]) -> Generator[str, None, None]:
    for m in messages:
        yield f"echo:{m.strip()}"


# ---------- 4. Deadline + interceptor ----------
class DeadlineExceeded(Exception):
    pass


def call_with_deadline(fn, timeout_sec: float = 1.0):
    t0 = time.time()
    out = fn()
    if time.time() - t0 > timeout_sec:
        raise DeadlineExceeded("deadline oshdi (mijoz kutmaydi)")
    return out


def logging_interceptor(method: str, fn):
    print(f"-> {method} chaqirildi")
    try:
        out = fn()
        print(f"<- {method} ok")
        return out
    except Exception as e:
        print(f"<- {method} xato: {type(e).__name__}")
        raise


def demo():
    print("--- unary ---")
    print(logging_interceptor("GetUser", lambda: get_user_unary(42)))

    print("\n--- framing ---")
    buf = frame(b"salom") + frame(b"olma")
    print(unframe(buf), "(2 xabar ajraldi)")

    print("\n--- server-stream ---")
    for o in list_orders_server_stream(42):
        print(o)

    print("\n--- client-stream ---")
    print(sum_amounts_client_stream([100, 200, 300]))

    print("\n--- bidi ---")
    print(list(chat_bidi(iter(["salom", "qalay"]))))

    print("\n--- deadline ---")
    def slow():
        time.sleep(0.05)
        return "kech"
    try:
        call_with_deadline(slow, timeout_sec=0.01)
    except DeadlineExceeded as e:
        print("ushlandi:", e)

    print("\n--- shartnoma buzilishi ---")
    try:
        get_user_unary("42")  # str emas int
    except ValueError as e:
        print("ushlandi:", e)


if __name__ == "__main__":
    demo()
    print("\nOK: 4 shakl + frame + deadline ko'rindi")
