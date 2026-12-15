"""
Topic 07: Database Fundamentals, ACID Transactions, and Connection Pooling
Demonstrates:
1. ACID Transaction (Rollback on mid-transfer failure).
2. Connection Pool simulation (Acquisition, queueing, and release).
"""

import sqlite3
import threading
import time
from queue import Empty, Queue


# ============================================================================
# 1. ACID TRANSACTIONS (ROLLBACK ON CRASH DEMO)
# ============================================================================

def run_acid_transaction_demo():
    print("=" * 65)
    print("🏦 1. ACID TRANSAKSIYA VA ROLLBACK SINOBI")
    print("=" * 65)

    # In-memory SQLite database
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()

    # Create bank accounts table
    cursor.execute("""
        CREATE TABLE accounts (
            id INTEGER PRIMARY KEY,
            owner TEXT NOT NULL,
            balance REAL NOT NULL
        )
    """)
    cursor.execute("INSERT INTO accounts VALUES (1, 'Abdurahim', 1000000.0)")
    cursor.execute("INSERT INTO accounts VALUES (2, 'Bobur', 200000.0)")
    conn.commit()

    print("📊 Boshlang'ich Balanslar:")
    print("  • Abdurahim: 1,000,000 so'm | Bobur: 200,000 so'm\n")

    # --- Simulating a transfer with a crash ---
    transfer_amount = 300_000.0
    print(f"💸 Abdurahimdan Boburga {transfer_amount:,.0f} so'm o'tkazilmoqda...")

    try:
        # Step 1: Deduct money from Abdurahim
        cursor.execute("UPDATE accounts SET balance = balance - ? WHERE id = ?", (transfer_amount, 1))
        print("  ✅ 1-Qadam: Abdurahimdan 300,000 so'm yechildi.")

        # Simulate a sudden server crash / network outage
        print("  💥 KUTILMAGAN XATOLIK: Serverda chiroq o'chdi yoki dastur quladi!")
        raise RuntimeError("Elektr toki uzildi!")

        # Step 2: (This never runs because of the crash!)
        cursor.execute("UPDATE accounts SET balance = balance + ? WHERE id = ?", (transfer_amount, 2))
        conn.commit()

    except Exception as e:
        print(f"  🚨 Xatolik ushlandi: {e}")
        print("  🛡️ BAZA HIMOYASI (ACID ATOMICITY): ROLLBACK ISHGA TUSHDI!")
        conn.rollback()  # Reverts all changes in this transaction!

    # Check balances after rollback
    cursor.execute("SELECT owner, balance FROM accounts")
    rows = cursor.fetchall()
    print("\n📊 Rollback'dan Keyingi Balanslar:")
    for owner, bal in rows:
        print(f"  • {owner}: {bal:,.0f} so'm")

    print("  ✨ E'tibor bering: Abdurahimning bir tiyin puli ham yo'qolmadi!\n")
    conn.close()


# ============================================================================
# 2. CONNECTION POOL SIMULATION
# ============================================================================

class MockConnectionPool:
    def __init__(self, max_connections: int = 3):
        self.max_connections = max_connections
        self.pool = Queue(maxsize=max_connections)
        
        # Pre-populate pool with open connections
        for i in range(1, max_connections + 1):
            self.pool.put(f"DB_Connection_#{i}")

    def acquire(self, timeout: float = 2.0):
        try:
            conn = self.pool.get(timeout=timeout)
            return conn
        except Empty:
            raise TimeoutError("🚨 POOL TIMEOUT: Connection Pool to'ldi! Bo'sh ulanish topilmadi (ilova 503 qaytaradi).")

    def release(self, conn):
        self.pool.put(conn)


def simulate_client_request(pool: MockConnectionPool, client_id: int):
    try:
        t0 = time.perf_counter()
        conn = pool.acquire(timeout=1.5)
        acquire_time = (time.perf_counter() - t0) * 1000
        print(f"  📥 Mijoz-{client_id} ulandi: [{conn}] (Kutish vaqti: {acquire_time:.1f}ms)")
        
        # Simulate query execution (0.4 seconds)
        time.sleep(0.4)
        
        # Release back to pool
        pool.release(conn)
        print(f"  📤 Mijoz-{client_id} ishini tugatdi va [{conn}] hovuzga qaytarildi.")
    except TimeoutError as e:
        print(f"  ❌ Mijoz-{client_id} XATOLIK: {e}")


def run_connection_pool_demo():
    print("=" * 65)
    print("🏊‍♂️ 2. CONNECTION POOL (ULANISHLAR HOVUZI) VA POOL TIMEOUT")
    print("=" * 65)
    print("Hovuz hajmi: 3 ta ulanish. Bir vaqtda 5 ta mijoz kelmoqda...\n")

    pool = MockConnectionPool(max_connections=3)
    threads = []

    for i in range(1, 6):
        t = threading.Thread(target=simulate_client_request, args=(pool, i))
        threads.append(t)
        t.start()
        time.sleep(0.05)

    for t in threads:
        t.join()

    print("\n" + "=" * 65)


if __name__ == "__main__":
    run_acid_transaction_demo()
    run_connection_pool_demo()
