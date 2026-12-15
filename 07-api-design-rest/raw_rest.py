#
#  raw_rest.py
#  07-api-design-rest
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
07 xom: REST qoidalarini freymvorksiz, oddiy dict bilan ko'rish.
HTTP yo'q, server yo'q. Faqat "server ichida nima o'zgaradi?" degan savol.

Ishga tushirish: python raw_rest.py
Har bo'lim oxirida assert bor: qoida buzilsa skript yiqiladi.
"""

import uuid

# Server xotirasi: id -> yozuv
db = {}


def reset():
    db.clear()


# ---------------------------------------------------------------------------
# 1. POST idempotent emas. Idempotency-Key uni xavfsiz qiladi.
# ---------------------------------------------------------------------------
idempotency_keys = {}  # kalit -> yaratilgan id


def post_order(body, idempotency_key=None):
    if idempotency_key and idempotency_key in idempotency_keys:
        return 201, db[idempotency_keys[idempotency_key]]  # eski natijani qaytaramiz
    order_id = "ord_" + uuid.uuid4().hex[:6]
    db[order_id] = {"id": order_id, **body}
    if idempotency_key:
        idempotency_keys[idempotency_key] = order_id
    return 201, db[order_id]


def demo_post():
    print("\n1) POST: tarmoq uzilib, mijoz qayta yubordi")
    reset()
    post_order({"productId": "sku_42", "quantity": 2})
    post_order({"productId": "sku_42", "quantity": 2})
    print(f"   kalitsiz:  {len(db)} ta buyurtma (pul 2 marta yechildi)")
    assert len(db) == 2

    reset()
    key = str(uuid.uuid4())
    post_order({"productId": "sku_42", "quantity": 2}, key)
    post_order({"productId": "sku_42", "quantity": 2}, key)
    print(f"   kalit bilan: {len(db)} ta buyurtma")
    assert len(db) == 1


# ---------------------------------------------------------------------------
# 2. PUT va DELETE idempotent: 2 marta chaqirsang ham holat bir xil.
#    Idempotentlik = javob bir xil emas, serverdagi NATIJA bir xil.
# ---------------------------------------------------------------------------
def put_user(user_id, body):
    created = user_id not in db
    db[user_id] = {"id": user_id, **body}  # to'liq almashtirish
    return (201 if created else 200), db[user_id]


def delete_user(user_id):
    if user_id not in db:
        return 404
    del db[user_id]
    return 204


def demo_put_delete():
    print("\n2) PUT va DELETE ni 2 martadan chaqiramiz")
    reset()
    s1, _ = put_user("u1", {"name": "Aziz", "city": "Toshkent"})
    snapshot = dict(db)
    s2, _ = put_user("u1", {"name": "Aziz", "city": "Toshkent"})
    print(f"   PUT:    {s1}, {s2}  holat o'zgarmadi: {db == snapshot}")
    assert db == snapshot

    d1, d2 = delete_user("u1"), delete_user("u1")
    print(f"   DELETE: {d1}, {d2}  javob har xil, lekin holat bir xil (yo'q)")
    assert (d1, d2) == (204, 404) and "u1" not in db


# ---------------------------------------------------------------------------
# 3. PUT vs PATCH: PUT da yozilmagan maydon O'CHADI.
# ---------------------------------------------------------------------------
def patch_user(user_id, changes):
    db[user_id].update(changes)  # faqat kelgan maydonlar
    return 200, db[user_id]


def demo_put_vs_patch():
    print("\n3) Faqat shaharni o'zgartirmoqchimiz")
    reset()
    put_user("u1", {"name": "Aziz", "email": "a@mail.uz", "city": "Toshkent"})
    put_user("u1", {"city": "Samarqand"})
    print(f"   PUT   {{city}} -> {db['u1']}  (name, email yo'qoldi!)")
    assert "email" not in db["u1"]

    put_user("u1", {"name": "Aziz", "email": "a@mail.uz", "city": "Toshkent"})
    patch_user("u1", {"city": "Samarqand"})
    print(f"   PATCH {{city}} -> {db['u1']}")
    assert db["u1"]["email"] == "a@mail.uz"


# ---------------------------------------------------------------------------
# 4. Ro'yxat bo'sh = 200 + [].  Bitta aniq id yo'q = 404.
# ---------------------------------------------------------------------------
def list_users(name):
    return 200, [u for u in db.values() if name.lower() in u["name"].lower()]


def get_user(user_id):
    return (200, db[user_id]) if user_id in db else (404, None)


def demo_status_codes():
    print("\n4) Topilmadi: qachon 404, qachon 200 []?")
    reset()
    print(f"   GET /users?name=Zack -> {list_users('Zack')}  (qidiruv ishladi, natija bo'sh)")
    print(f"   GET /users/999       -> {get_user('999')}  (aniq resurs yo'q)")
    assert list_users("Zack") == (200, []) and get_user("999")[0] == 404


# ---------------------------------------------------------------------------
# 5. ETag: "yo'qolgan yangilanish" (lost update) muammosi.
#    Ikki admin bir vaqtda bitta yozuvni ochdi va ikkalasi saqladi.
# ---------------------------------------------------------------------------
def patch_with_etag(user_id, changes, if_match=None):
    row = db[user_id]
    if if_match is not None and if_match != row["version"]:
        return 412, row  # Precondition Failed: sen eski versiyani o'zgartiryapsan
    row.update(changes)
    row["version"] += 1
    return 200, row


def demo_etag():
    print("\n5) Ikki admin bir vaqtda tahrirlaydi")
    reset()
    db["u1"] = {"id": "u1", "name": "Aziz", "city": "Toshkent", "version": 1}

    a_version = b_version = db["u1"]["version"]  # ikkalasi v1 ni o'qidi
    patch_with_etag("u1", {"city": "Samarqand"})
    patch_with_etag("u1", {"city": "Buxoro"})
    print(f"   If-Match siz: shahar = {db['u1']['city']}  (A ning o'zgarishi jim yo'qoldi)")

    db["u1"] = {"id": "u1", "name": "Aziz", "city": "Toshkent", "version": 1}
    s_a, _ = patch_with_etag("u1", {"city": "Samarqand"}, if_match=a_version)
    s_b, _ = patch_with_etag("u1", {"city": "Buxoro"}, if_match=b_version)
    print(f"   If-Match bilan: A={s_a}, B={s_b}  (B qayta o'qib, keyin saqlashi kerak)")
    assert (s_a, s_b) == (200, 412)


if __name__ == "__main__":
    demo_post()
    demo_put_delete()
    demo_put_vs_patch()
    demo_status_codes()
    demo_etag()
    print("\nHamma qoida tasdiqlandi.")
