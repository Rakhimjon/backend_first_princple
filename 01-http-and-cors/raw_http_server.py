"""
Topic 01: Raw HTTP & CORS Server from First Principles
Built using ONLY Python's built-in `socket` library. No frameworks!

This demonstrates:
1. Opening a raw TCP socket and listening for connections.
2. Receiving raw byte streams and parsing HTTP request lines + headers.
3. Handling CORS Preflight (OPTIONS) requests manually.
4. Crafting byte-level HTTP/1.1 response streams with CRLF (\\r\\n).
"""

import json
import socket

HOST = "127.0.0.1"
PORT = 8080


def parse_http_request(raw_data: str):
    """
    Parses a raw HTTP request string into method, path, headers dict, and body.
    """
    # An HTTP message separates headers and body with a double CRLF (\r\n\r\n)
    parts = raw_data.split("\r\n\r\n", 1)
    header_section = parts[0]
    body = parts[1] if len(parts) > 1 else ""

    lines = header_section.split("\r\n")
    if not lines or not lines[0]:
        return None, None, {}, ""

    # Request Line: "GET /api/hello HTTP/1.1"
    request_line = lines[0].split(" ")
    method = request_line[0]
    path = request_line[1] if len(request_line) > 1 else "/"

    # Headers: "Key: Value"
    headers = {}
    for line in lines[1:]:
        if ": " in line:
            key, val = line.split(": ", 1)
            headers[key.lower()] = val

    return method, path, headers, body


def build_http_response(status_code: int, reason: str, headers: dict, body: str = "") -> bytes:
    """
    Constructs a raw HTTP/1.1 byte response conforming to RFC 9112.
    """
    response_lines = [
        f"HTTP/1.1 {status_code} {reason}",
    ]

    for key, value in headers.items():
        response_lines.append(f"{key}: {value}")

    # Headers end with a blank line before the body
    raw_response = "\r\n".join(response_lines) + "\r\n\r\n" + body
    return raw_response.encode("utf-8")


def run_raw_server():
    # AF_INET = IPv4, SOCK_STREAM = TCP
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Allow port reuse immediately without waiting for TIME_WAIT
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    server_socket.bind((HOST, PORT))
    server_socket.listen(5)
    print(f"🚀 [First Principles] Raw TCP HTTP Server listening on http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            client_socket, client_address = server_socket.accept()
            print(f"📡 Connection received from {client_address}")

            # Read up to 4KB of raw data from the TCP stream
            raw_request = client_socket.recv(4096).decode("utf-8", errors="ignore")
            if not raw_request:
                client_socket.close()
                continue

            method, path, headers, body = parse_http_request(raw_request)
            print(f"📥 {method} {path} | Origin: {headers.get('origin', 'None')}")

            # Base CORS Headers
            # In a browser, if Origin is sent, the server must explicitly permit it!
            cors_headers = {
                "Access-Control-Allow-Origin": "*",  # Or echo back headers.get('origin', '*')
                "Access-Control-Allow-Methods": "GET, POST, PUT, DELETE, OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type, Authorization",
            }

            if method == "OPTIONS":
                # --- CORS PREFLIGHT REQUEST ---
                # The browser sends this before actual POST/PUT requests to check permissions!
                response_bytes = build_http_response(
                    status_code=204,
                    reason="No Content",
                    headers=cors_headers,
                    body="",
                )
            elif path == "/api/data":
                payload = json.dumps({"message": "Hello from First Principles Backend!", "method": method})
                response_headers = {
                    "Content-Type": "application/json",
                    "Content-Length": str(len(payload)),
                    **cors_headers,
                }
                response_bytes = build_http_response(
                    status_code=200,
                    reason="OK",
                    headers=response_headers,
                    body=payload,
                )
            else:
                payload = json.dumps({"error": "Not Found", "path": path})
                response_headers = {
                    "Content-Type": "application/json",
                    "Content-Length": str(len(payload)),
                    **cors_headers,
                }
                response_bytes = build_http_response(
                    status_code=404,
                    reason="Not Found",
                    headers=response_headers,
                    body=payload,
                )

            # Send raw bytes through the TCP connection and close
            client_socket.sendall(response_bytes)
            client_socket.close()

    except KeyboardInterrupt:
        print("\nStopping raw server...")
    finally:
        server_socket.close()


if __name__ == "__main__":
    run_raw_server()
