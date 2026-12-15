"""
Test Client: Inspecting HTTP and CORS at the Byte Level
This script tests both raw TCP socket requests and requests library.
"""

import socket
import sys
import time
import requests

SERVER_HOST = "127.0.0.1"
RAW_PORT = 8080
FASTAPI_PORT = 8000


def test_raw_socket_request():
    print("=" * 60)
    print("TEST 1: Sending RAW TCP BYTES to http://127.0.0.1:8080/api/data")
    print("=" * 60)

    # 1. Create a raw TCP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((SERVER_HOST, RAW_PORT))
    except ConnectionRefusedError:
        print(f"❌ Could not connect to raw server on port {RAW_PORT}. Make sure raw_http_server.py is running!")
        return

    # 2. Craft literal HTTP/1.1 byte stream
    raw_http_message = (
        "GET /api/data HTTP/1.1\r\n"
        f"Host: {SERVER_HOST}:{RAW_PORT}\r\n"
        "User-Agent: RawSocketClient/1.0\r\n"
        "Origin: https://myfrontend.com\r\n"
        "Accept: application/json\r\n"
        "\r\n"
    )

    print("📤 [Client Sent Raw Bytes]:")
    print(raw_http_message)

    # 3. Transmit bytes through socket
    sock.sendall(raw_http_message.encode("utf-8"))

    # 4. Receive raw response bytes
    raw_response = sock.recv(4096).decode("utf-8", errors="ignore")
    print("📥 [Server Responded With Raw Bytes]:")
    print(raw_response)
    sock.close()


def test_cors_preflight_request():
    print("=" * 60)
    print("TEST 2: Simulating Browser CORS Preflight (OPTIONS request)")
    print("=" * 60)

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.connect((SERVER_HOST, RAW_PORT))
    except ConnectionRefusedError:
        return

    # When a browser sees a cross-origin request with custom headers, it sends OPTIONS first:
    preflight_message = (
        "OPTIONS /api/data HTTP/1.1\r\n"
        f"Host: {SERVER_HOST}:{RAW_PORT}\r\n"
        "Origin: https://myfrontend.com\r\n"
        "Access-Control-Request-Method: POST\r\n"
        "Access-Control-Request-Headers: Content-Type, Authorization\r\n"
        "\r\n"
    )

    print("📤 [Browser sends Preflight OPTIONS]:")
    print(preflight_message)

    sock.sendall(preflight_message.encode("utf-8"))
    raw_response = sock.recv(4096).decode("utf-8", errors="ignore")
    print("📥 [Server Preflight Response (Status 204)]: ")
    print(raw_response)
    sock.close()


if __name__ == "__main__":
    test_raw_socket_request()
    time.sleep(1)
    test_cors_preflight_request()
