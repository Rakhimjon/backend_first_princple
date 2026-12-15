"""
Topic 03: Serializatsiya Tub Mohiyatidan — JSON (matn) vs Binary (protobuf printsipi)
Hech qanday tashqi kutubxonasiz. Faqat stdlib: json, struct.

G'oya:
- Xotiradagi dict -> simdagi baytlar (encode) -> yana dict (decode).
- JSON: hamma joyda o'qiladi, lekin verbose + schemasiz.
- Binary: tag + varint + length-prefix. Protobuf ham shu.
"""

import json


# ---------- 1. JSON: qulay, lekin narxi bor ----------

user = {"id": 300, "name": "Aziz", "is_active": True}

json_bytes = json.dumps(user, separators=(",", ":")).encode("utf-8")
print(f"JSON: {json_bytes} ({len(json_bytes)} bayt)")

# JSON tuzoqlari:
# a) tip yo'q: id intmi strmi — server tekshirmasa buziladi
print("str id bilan:", json.dumps({"id": "300"}))  # klient xato yubordi, JSON jim
# b) float pul uchun o'lik: 0.1 + 0.2
print("float tuzoq:", 0.1 + 0.2, "!= 0.3 -> pulni floatda saqlama, cents int da saqla")
# c) bytes/date yo'q: hamma narsa stringga aylanadi
# d) duplicate key jim qabul qilinadi
print("dup key:", json.loads('{"a":1,"a":2}'))


# ---------- 2. Binary first-principle: varint + length-prefix ----------

def encode_varint(n: int) -> bytes:
    """Protobuf varint: kichik son = 1 bayt, katta son = ko'p bayt. 7 bit + 1 continue bit."""
    if n < 0:
        raise ValueError("demo uchun faqat >=0")
    out = bytearray()
    while True:
        bits = n & 0x7F
        n >>= 7
        if n:
            out.append(bits | 0x80)
        else:
            out.append(bits)
            break
    return bytes(out)


def decode_varint(buf: bytes, pos: int) -> tuple[int, int]:
    shift = 0
    result = 0
    while True:
        b = buf[pos]
        pos += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, pos
        shift += 7


def encode_user_binary(user_id: int, name: str, is_active: bool) -> bytes:
    name_b = name.encode("utf-8")
    return (
        encode_varint(user_id)
        + encode_varint(len(name_b))
        + name_b
        + (b"\x01" if is_active else b"\x00")
    )


def decode_user_binary(buf: bytes) -> dict:
    pos = 0
    user_id, pos = decode_varint(buf, pos)
    name_len, pos = decode_varint(buf, pos)
    name = buf[pos:pos + name_len].decode("utf-8")
    pos += name_len
    is_active = buf[pos] == 1
    return {"id": user_id, "name": name, "is_active": is_active}


bin_bytes = encode_user_binary(300, "Aziz", True)
print(f"BINARY: {bin_bytes} ({len(bin_bytes)} bayt)")
print("decode:", decode_user_binary(bin_bytes))

# Tanqidiy xulosa raqami:
print(f"\nXulosa: JSON {len(json_bytes)}B vs Binary {len(bin_bytes)}B "
      f"-> {(1 - len(bin_bytes)/len(json_bytes))*100:.0f}% kichik. "
      "300 soni JSONda 3 bayt ('300'), binary varintda 2 bayt.")

# Binary narxi: schemasiz o'qib bo'lmaydi. Tartib buzilsa hammasi buziladi.
# Shuning uchun protobuf field-number beradi: (field_no << 3 | wire_type).
# Qoida: field raqamini hech qachon qayta ishlatma, o'chirilgan fieldni reserved qil.


if __name__ == "__main__":
    # Self-check: round-trip buzilmasligi shart
    assert decode_user_binary(encode_user_binary(1, "A", False)) == {"id": 1, "name": "A", "is_active": False}
    assert decode_user_binary(encode_user_binary(300, "Aziz Dustim", True))["name"] == "Aziz Dustim"
    # varint chegaralari: 127 -> 1 bayt, 128 -> 2 bayt, 300 -> 2 bayt
    assert len(encode_varint(127)) == 1 and len(encode_varint(128)) == 2 and len(encode_varint(300)) == 2
    print("OK: round-trip + varint chegaralari to'g'ri")
