"""
07: DB tub mohiyatidan — sqlite3 bilan (Postgres printsipi bir xil).
O'xshatish:
- DB = ombor daftari (diskda, o'chmaydi).
- Index = kitob mundarijasi (siz 500 sahifa varaqlamaysan).
- Pool = 5 ta kassa. Hamma band bo'lsa navbat -> kutish -> timeout xatosi.
- Transaction = "hammasi yoki hechnarsa" (pul ko'chirishda yarim qolmaydi).
"""

import queue
import sqlite3
import threading
import time

DB = ":memory:"


def make_db():
    con = sqlite3.connect(DB, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("CREATE TABLE users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL)")
    con.execute("CREATE TABLE orders(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), amount_cents INTEGER)")
    return con


def seed(con, n_users=200, orders_per=5):
    for i in range(n_users):
        con.execute("INSERT INTO users(username) VALUES(?)", (f"user{i}",))
    con.commit()
    uids = [r[0] for r in con.execute("SELECT id FROM users")]
    for uid in uids:
        for _ in range(orders_per):
            con.execute("INSERT INTO orders(user_id, amount_cents) VALUES(?,?)", (uid, 1000))
    con.commit()


def show_index_effect(con):
    print("--- EXPLAIN (indexsiz SCAN vs indeksli SEARCH) ---")
    # UNIQUE ustun avtomatik indeksli, shuning uchun farqni oddiy ustunda ko'rsatamiz
    q = "SELECT * FROM orders WHERE amount_cents=1000"
    print("indexsiz:", [tuple(r) for r in con.execute("EXPLAIN QUERY PLAN " + q).fetchall()])
    con.execute("CREATE INDEX IF NOT EXISTS idx_orders_amount ON orders(amount_cents)")
    print("indeksli:", [tuple(r) for r in con.execute("EXPLAIN QUERY PLAN " + q).fetchall()])
    print("UNIQUE ustun (username) avtomatik indeksli — shuning uchun u doim SEARCH edi.")


def show_n_plus_1(con):
    print("\n--- N+1 vs JOIN ---")
    users = con.execute("SELECT id FROM users LIMIT 50").fetchall()
    t0 = time.perf_counter()
    total1 = 0
    for (uid,) in users:  # N+1: 1 + 50 ta so'rov
        total1 += con.execute("SELECT SUM(amount_cents) FROM orders WHERE user_id=?", (uid,)).fetchone()[0]
    t1 = time.perf_counter() - t0
    t0 = time.perf_counter()
    total2 = con.execute(
        "SELECT SUM(o.amount_cents) FROM users u JOIN orders o ON o.user_id=u.id WHERE u.id IN (SELECT id FROM users LIMIT 50)"
    ).fetchone()[0]
    t2 = time.perf_counter() - t0
    print(f"N+1: {t1*1000:.1f}ms | JOIN: {t2*1000:.1f}ms | tengmi? {total1==total2}")
    assert total1 == total2


def show_transaction(con):
    print("\n--- Transaction: yarim ko'chirish yo'q ---")
    con.execute("INSERT INTO users(username) VALUES('ali')")
    try:
        with con:  # with tugasa commit, xato bo'lsa rollback
            con.execute("INSERT INTO orders(user_id, amount_cents) VALUES(999999, 500)")
            con.execute("INSERT INTO orders(user_id, amount_cents) VALUES(999999, 500)")
    except sqlite3.IntegrityError as e:
        print("rollback bo'ldi:", e)
    n = con.execute("SELECT COUNT(*) FROM orders WHERE user_id=999999").fetchone()[0]
    print(f"99-uzatma qoldimi? {n} (0 bo'lishi shart)")
    assert n == 0


class SimplePool:
    """Eng sodda pool: 2 ta ulanish, kutish limiti 1 soniya. Topsa beradi, topmasa timeout xatosi."""

    def __init__(self, size=2):
        self.q = queue.Queue()
        for _ in range(size):
            self.q.put(make_db())

    def acquire(self, timeout=1.0):
        try:
            return self.q.get(timeout=timeout)
        except queue.Empty:
            raise TimeoutError("pool tugadi -> 504 Gateway Timeout (shuni ko'rarding)")


def show_pool_exhaustion():
    print("\n--- Pool tugashi = 504 ---")
    pool = SimplePool(size=2)
    c1 = pool.acquire()
    c2 = pool.acquire()
    try:
        pool.acquire(timeout=0.3)
    except TimeoutError as e:
        print("ushlandi:", e)
    # qaytaramiz
    pool.q.put(c1)
    pool.q.put(c2)
    print("qaytarilgach yana beradi:", pool.acquire() is not None)


if __name__ == "__main__":
    con = make_db()
    seed(con)
    show_index_effect(con)
    show_n_plus_1(con)
    show_transaction(con)
    show_pool_exhaustion()
    print("\nOK: index + N+1 + transaction + pool ko'rindi")
