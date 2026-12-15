"""
06: Qatlamli arxitektura xom ko'rinishda.
O'xshatish: oshxona.
- Controller = ofitsiant (mijoz bilan gaplashadi, ovqat pishirmaydi).
- Service = oshpaz (qoida: retsept, tuz miqdori).
- Repository = ombor (masalliq beradi, retsept bilmaydi).

Noto'g'ri: ofitsiant ovqat pishirsa (fat-controller) — tartib buziladi, test yozib bo'lmaydi.
"""

from typing import Dict, Optional, Tuple


class UserRepo:
    """Faqat saqlash. Biznes qoida bilmaydi. Realda bu SQL bo'ladi."""

    def __init__(self):
        self._db: Dict[str, dict] = {}
        self._seq = 0

    def find_by_username(self, username: str) -> Optional[dict]:
        return self._db.get(username.strip().lower())

    def save(self, username: str, email: str) -> dict:
        self._seq += 1
        user = {"id": self._seq, "username": username.strip(), "email": email.strip().lower()}
        self._db[user["username"].lower()] = user
        return user


class UserService:
    """Faqat qoida. HTTP bilmaydi (status, request yo'q). Xatoni so'z bilan beradi."""

    def __init__(self, repo: UserRepo):
        self.repo = repo

    def register(self, username: str, email: str) -> Tuple[Optional[dict], Optional[str]]:
        u = (username or "").strip()
        e = (email or "").strip().lower()
        if not (3 <= len(u) <= 30):
            return None, "username 3-30 belgi"
        if "@" not in e:
            return None, "email xato"
        if self.repo.find_by_username(u):
            return None, "username band"  # 409 bo'lishi controller ishi, bu yerda faqat so'z
        return self.repo.save(u, e), None


def controller_create_user(service: UserService, body: dict) -> Tuple[int, dict]:
    """Controller: HTTP tili (status). Qoida bilmaydi, service ni chaqiradi."""
    user, err = service.register(body.get("username", ""), body.get("email", ""))
    if err == "username band":
        return 409, {"detail": err}
    if err:
        return 422, {"detail": err}
    return 201, user


if __name__ == "__main__":
    repo = UserRepo()
    svc = UserService(repo)

    print(controller_create_user(svc, {"username": "Aziz", "email": "AZIZ@mail.com"}))
    print(controller_create_user(svc, {"username": "aziz", "email": "a@b.uz"}))  # dublikat -> 409
    print(controller_create_user(svc, {"username": "ab", "email": "a@b.uz"}))  # qisqa -> 422

    # Service ni HTTP siz test qilish mumkin — qatlam ajralganining isboti
    assert svc.register("Aziz", "x@y.uz")[1] == "username band"
    print("OK: qatlam ajralgan, service HTTP siz sinaldi")
