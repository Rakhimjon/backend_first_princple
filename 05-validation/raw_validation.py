"""
05: Validatsiya xom qo'lda — nega biznesdan oldin?
O'xshatish: DTO = aeroportdagi tekshiruv. Yomon yuk samolyotga chiqmaydi.

Bu fayl: hech qanday Pydantic siz, qo'lda qoidalar + xatolar ro'yxati.
"""

import re

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def validate_user_create(data: dict):
    """Qaytaradi: (toza_dict, xatolar_list). Xato bo'lsa biznesga kirmaydi."""
    errors = []

    # 1. Kerakli maydonlar bormi?
    for field in ("username", "email", "password"):
        if field not in data or data[field] is None or data[field] == "":
            errors.append(f"{field} shart")

    # 2. Tip qattiq (03-dars): "300" ni 300 demaymiz
    if "username" in data and not isinstance(data.get("username"), str):
        errors.append("username str bo'lishi shart")

    # 3. Uzunlik chegarasi (DB portlashining oldini oladi)
    # Avval strip: "  Aziz  " 9 emas, 4 belgi.
    u = data.get("username", "")
    u_check = u.strip() if isinstance(u, str) else u
    if isinstance(u_check, str) and not (3 <= len(u_check) <= 30):
        errors.append("username 3-30 belgi")

    p = data.get("password", "")
    if isinstance(p, str) and not (8 <= len(p) <= 72):
        errors.append("password 8-72 belgi")

    # 4. Email format (sodda regex, prod da chuqurroq)
    # TANQIDIY tartib: avval strip/lower, keyin tekshir. Bo'lmasa "a@b.uz " xato bo'ladi.
    e = data.get("email", "")
    e_check = e.strip().lower() if isinstance(e, str) else e
    if isinstance(e_check, str) and not EMAIL_RE.match(e_check):
        errors.append("email format xato")

    # 5. Ortiqcha field (mass-assignment himoyasi): role ni mijoz bera olmaydi
    allowed = {"username", "email", "password"}
    extra = set(data.keys()) - allowed
    if extra:
        errors.append(f"ortiqcha field taqiqlangan: {sorted(extra)}")

    if errors:
        return None, errors

    # 6. Sanitizatsiya: bo'sh joylarni tozalaymiz, email ni kichik qilamiz
    clean = {
        "username": data["username"].strip(),
        "email": data["email"].strip().lower(),
        "password": data["password"],  # parolni trim qilma! " 12345678 " parol bo'lishi mumkin
    }
    return clean, []


if __name__ == "__main__":
    good = {"username": "  Aziz  ", "email": "AZIZ@Mail.COM ", "password": "salom12345"}
    print("yaxshi:", validate_user_create(good))

    cases = [
        {},
        {"username": 123, "email": "x", "password": "qisqa"},
        {"username": "aziz", "email": "a@b.uz", "password": "salom12345", "role": "admin"},
        {"username": "ab", "email": "not-email", "password": "salom12345"},
    ]
    for c in cases:
        print("yomon:", c, "->", validate_user_create(c)[1])

    print("OK: qo'lda validatsiya ishladi")
