#
#  raw_shutdown.py
#  16-graceful-shutdown
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
16 xom: SIGTERM kelganda server nima qiladi? Haqiqiy jarayon, haqiqiy signal.

Ikki server bir xil, farqi faqat signal handler'da:
- naive:    signal handler yo'q. SIGTERM jarayonni darhol o'ldiradi.
- graceful: yangi ulanishni qabul qilmaydi, boshlangan ishni tugatadi,
            resurslarni teskari tartibda yopadi, 0 kodi bilan chiqadi.

Ishga tushirish: python raw_shutdown.py
(Ichida o'zini "serve" rejimida alohida jarayon qilib ishga tushiradi.)
"""

import os
import signal
import socket
import subprocess
import sys
import threading
import time

WORK_SECONDS = 1.0     # har so'rov 1 soniya ishlaydi (to'lov kabi)
DRAIN_DEADLINE = 5.0   # hamma ish shu vaqt ichida tugashi kerak


# ---------------------------------------------------------------------------
# Server rejimi
# ---------------------------------------------------------------------------
def serve(mode, port):
    resources = []  # olingan tartibda; teskari tartibda yopiladi

    def acquire(name):
        resources.append(name)
        print(f"open {name}", flush=True)

    for name in ("redis", "db", "http"):
        acquire(name)

    listener = socket.socket()
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", port))
    listener.listen()
    in_flight = []
    stopping = threading.Event()

    def handle(conn):
        with conn:
            conn.recv(1024)
            time.sleep(WORK_SECONDS)  # ish davom etmoqda
            conn.sendall(b"done")

    def on_signal(signum, _frame):
        if stopping.is_set():
            return  # 2-signal: allaqachon to'xtayapmiz (idempotent)
        print(f"got {signal.Signals(signum).name}", flush=True)
        stopping.set()
        listener.close()  # 1) yangi ulanish yo'q

    if mode == "graceful":
        signal.signal(signal.SIGTERM, on_signal)
        signal.signal(signal.SIGINT, on_signal)  # Ctrl+C ham xuddi shunday

    print("ready", flush=True)
    while not stopping.is_set():
        try:
            conn, _ = listener.accept()
        except OSError:
            break  # listener yopildi
        t = threading.Thread(target=handle, args=(conn,))
        t.start()
        in_flight.append(t)

    # 2) boshlangan ishni tugatish, lekin cheksiz emas: BITTA umumiy muddat
    deadline = time.monotonic() + DRAIN_DEADLINE
    for t in in_flight:
        t.join(timeout=max(0, deadline - time.monotonic()))
    print(f"drained {sum(not t.is_alive() for t in in_flight)}/{len(in_flight)}", flush=True)

    # 3) resurslarni olingan tartibga TESKARI yopish: http -> db -> redis
    for name in reversed(resources):
        print(f"close {name}", flush=True)
    sys.exit(0)


# ---------------------------------------------------------------------------
# Namoyish (haydovchi)
# ---------------------------------------------------------------------------
def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(mode):
    port = free_port()
    proc = subprocess.Popen([sys.executable, __file__, "serve", mode, str(port)],
                            stdout=subprocess.PIPE, text=True)
    while proc.stdout.readline().strip() != "ready":
        pass
    return proc, port


def request_during_signal(mode, sig):
    """So'rov yuboradi, ish o'rtasida signal beradi. (javob, server chiqishi, exit kodi)."""
    proc, port = start_server(mode)
    client = socket.create_connection(("127.0.0.1", port))
    client.sendall(b"pay")
    time.sleep(0.2)  # server ishni boshladi
    os.kill(proc.pid, sig)
    try:
        reply = client.recv(1024).decode()
    except ConnectionResetError:
        reply = ""
    client.close()

    time.sleep(0.1)
    try:
        socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
        new_connection = "qabul qilindi"
    except OSError:
        new_connection = "rad etildi"

    out, _ = proc.communicate(timeout=10)
    return reply, new_connection, [l for l in out.splitlines() if l], proc.returncode


def show(title, mode, sig):
    reply, new_conn, log, code = request_during_signal(mode, sig)
    print(f"\n{title}")
    print(f"   mijoz javobi:   {reply or '(ulanish uzildi)'}")
    print(f"   yangi ulanish:  {new_conn}")
    print(f"   server logi:    {log or '(hech narsa)'}")
    print(f"   exit kodi:      {code}")
    return reply, new_conn, log, code


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "serve":
        serve(sys.argv[2], int(sys.argv[3]))

    reply, _, log, code = show("1) naive server + SIGTERM", "naive", signal.SIGTERM)
    assert reply == "" and "close db" not in log and code == -signal.SIGTERM

    reply, new_conn, log, code = show("2) graceful server + SIGTERM", "graceful", signal.SIGTERM)
    assert reply == "done" and new_conn == "rad etildi" and code == 0
    assert log[-3:] == ["close http", "close db", "close redis"]  # teskari tartib

    reply, _, log, code = show("3) graceful server + SIGKILL (kill -9)", "graceful", signal.SIGKILL)
    assert reply == "" and "close db" not in log and code == -signal.SIGKILL
    print("   SIGKILL ni ushlab bo'lmaydi: graceful kod umuman ishlamadi.")

    print("\nHamma qoida tasdiqlandi.")
