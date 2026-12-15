"""
01 buzish testlari — server yoqmasdan (offline, unit).
Ishga tushirish: venv python -c bilan.
"""

from raw_http_server import build_http_response, parse_http_request


def test_parse_get():
    raw = "GET /api/data HTTP/1.1\r\nHost: x\r\nOrigin: https://a.uz\r\n\r\n"
    m, p, h, b = parse_http_request(raw)
    assert (m, p) == ("GET", "/api/data") and h["origin"] == "https://a.uz" and b == ""


def test_parse_post_body():
    raw = "POST /api/data HTTP/1.1\r\nContent-Length: 7\r\n\r\n{\"a\":1}"
    m, p, h, b = parse_http_request(raw)
    assert m == "POST" and b == '{"a":1}'


def test_parse_empty_returns_none():
    assert parse_http_request("") == (None, None, {}, "")


def test_headers_case_insensitive():
    raw = "GET / HTTP/1.1\r\nORIGIN: https://a.uz\r\n\r\n"
    _, _, h, _ = parse_http_request(raw)
    assert h.get("origin") == "https://a.uz"  # lower qilingani uchun


def test_build_has_crlf_split():
    b = build_http_response(200, "OK", {"Content-Type": "application/json"}, "{}")
    assert b"\r\n\r\n" in b and b.startswith(b"HTTP/1.1 200 OK")


def test_build_204_no_body():
    b = build_http_response(204, "No Content", {"Access-Control-Allow-Origin": "*"})
    assert b"204" in b and b"Access-Control-Allow-Origin" in b


def test_cors_is_browser_rule_doc():
    # Hujjat-test: parse hech qachon bloklamaydi — bloklash brauzer ishi.
    # Server Origin bo'lmasa ham so'rovni o'qiydi (to'smaydi).
    raw = "GET /api/data HTTP/1.1\r\nHost: x\r\n\r\n"
    m, p, h, _ = parse_http_request(raw)
    assert m == "GET" and "origin" not in h  # server o'qiydi, brauzer to'sadi
