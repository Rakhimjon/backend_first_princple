#
#  test_breaks.py
#  16-graceful-shutdown
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
16 buzish testlari: haqiqiy uvicorn jarayoni, haqiqiy SIGTERM/SIGINT.
Har test serverni alohida jarayonda ishga tushiradi, shuning uchun bir necha soniya oladi.
Ishga tushirish: python -m pytest -q test_breaks.py
"""

import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pytest

HERE = Path(__file__).parent


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class Server:
    def __init__(self, tmp_path, timeout_graceful=5, **env):
        self.port = free_port()
        self.broker_file = tmp_path / "broker.json"
        self.lines = []
        self.proc = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "fastapi_shutdown:app", "--port", str(self.port),
             "--timeout-graceful-shutdown", str(timeout_graceful)],
            cwd=HERE, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            env={**os.environ, "BROKER_FILE": str(self.broker_file), **env})
        threading.Thread(target=self._read, daemon=True).start()
        self.wait_for("ready", timeout=10)

    def _read(self):
        for line in self.proc.stdout:
            self.lines.append(line.rstrip())

    def events(self):
        return [json.loads(l) for l in self.lines if l.startswith("{")]

    def wait_for(self, kind, timeout):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if any(e["event"] == kind for e in self.events()):
                return
            if self.proc.poll() is not None:
                break
            time.sleep(0.05)
        raise AssertionError(f"'{kind}' kelmadi. Server logi:\n" + "\n".join(self.lines))

    def post(self, path):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method="POST")
        return json.loads(urllib.request.urlopen(req, timeout=15).read())

    def post_in_background(self, path):
        result = {}

        def run():
            try:
                result["body"] = self.post(path)
            except Exception as e:  # ulanish uzilsa
                result["error"] = repr(e)

        t = threading.Thread(target=run)
        t.start()
        return t, result

    def can_connect(self):
        try:
            socket.create_connection(("127.0.0.1", self.port), timeout=0.5).close()
            return True
        except OSError:
            return False

    def signal(self, sig):
        self.proc.send_signal(sig)

    def wait_exit(self, timeout=15):
        code = self.proc.wait(timeout=timeout)
        time.sleep(0.1)  # o'quvchi oqim oxirgi qatorlarni yig'sin
        return code

    def kinds(self):
        return [e["event"] for e in self.events()]


@pytest.fixture
def server_factory(tmp_path):
    servers = []

    def make(**kwargs):
        s = Server(tmp_path, **kwargs)
        servers.append(s)
        return s

    yield make
    for s in servers:  # test yiqilsa ham jarayon osilib qolmasin
        if s.proc.poll() is None:
            s.proc.kill()
            s.proc.wait()


def test_in_flight_request_finishes_and_new_ones_are_refused(server_factory):
    s = server_factory()
    t, result = s.post_in_background("/v1/payments?seconds=1")
    time.sleep(0.3)
    s.signal(signal.SIGTERM)
    time.sleep(0.2)
    assert not s.can_connect()  # 1) yangi ulanish yo'q
    t.join(timeout=10)
    assert result == {"body": {"status": "charged"}}  # 2) boshlangan to'lov tugadi
    assert s.wait_exit() == -signal.SIGTERM  # uvicorn tozalab bo'lgach signalni qayta ko'taradi (shell'da 143)


def test_resources_close_in_reverse_order(server_factory):
    s = server_factory()
    s.signal(signal.SIGTERM)
    s.wait_exit()
    kinds = [k if k != "close" else f"close:{e['name']}" for k, e in zip(s.kinds(), s.events())]
    assert kinds.index("worker_stopped") < kinds.index("close:db") < kinds.index("close:redis")
    assert kinds[-1] == "shutdown_complete"


def test_jobs_are_not_lost(server_factory):
    s = server_factory(JOB_SECONDS="0.3")
    queued = s.post("/v1/jobs?count=10")["queued"]
    time.sleep(0.4)
    s.signal(signal.SIGTERM)
    s.wait_exit()
    done = [e["id"] for e in s.events() if e["event"] == "job_done"]
    pending = [j["id"] for j in json.loads(s.broker_file.read_text())]
    assert done and pending  # biri bajarildi, qolgani kutmoqda
    assert sorted(done + pending) == sorted(queued)  # hech biri yo'qolmadi, hech biri 2 marta emas


def test_job_longer_than_budget_is_requeued_not_lost(server_factory):
    s = server_factory(JOB_SECONDS="10", SHUTDOWN_BUDGET="1.5")
    queued = s.post("/v1/jobs?count=1")["queued"]
    time.sleep(0.3)  # worker ishni oldi
    s.signal(signal.SIGTERM)
    assert s.wait_exit() == -signal.SIGTERM  # uvicorn tozalab bo'lgach signalni qayta ko'taradi (shell'da 143)
    assert "job_requeued" in s.kinds()
    assert [j["id"] for j in json.loads(s.broker_file.read_text())] == queued


def test_request_longer_than_grace_period_is_cut_but_cleanup_runs(server_factory):
    s = server_factory(timeout_graceful=1)
    t, result = s.post_in_background("/v1/payments?seconds=10")
    time.sleep(0.3)
    s.signal(signal.SIGTERM)
    t.join(timeout=10)
    s.wait_exit()
    assert "error" in result  # muddat cheksiz emas: 10s lik so'rov uzildi
    assert "payment_charged" not in s.kinds()
    assert "shutdown_complete" in s.kinds()  # lekin resurslar baribir yopildi


def test_second_ctrl_c_forces_exit_and_drops_in_flight(server_factory):
    # uvicorn xatti-harakati: 2-SIGINT = "majburan chiqish". Ish uzilishini bilish kerak.
    s = server_factory()
    t, result = s.post_in_background("/v1/payments?seconds=5")
    time.sleep(0.3)
    s.signal(signal.SIGINT)
    time.sleep(0.2)
    s.signal(signal.SIGINT)
    t.join(timeout=10)
    # Jarayonning o'zi qanday chiqishi bu test mavzusi emas; fixture uni o'ldiradi.
    assert "error" in result and "payment_charged" not in s.kinds()
