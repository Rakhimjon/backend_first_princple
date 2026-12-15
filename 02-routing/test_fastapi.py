"""
Test suite for FastAPI routing using Starlette's built-in TestClient.
"""

from fastapi.testclient import TestClient
from fastapi_routing import app

client = TestClient(app)

def test_routes():
    print("=" * 60)
    print("Testing FastAPI Routes & Auto Validation")
    print("=" * 60)

    # 1. Test List Users
    res = client.get("/api/v1/users?limit=2")
    print(f"GET /api/v1/users?limit=2 -> {res.status_code} {res.json()}")

    # 2. Test Get Valid User ID
    res = client.get("/api/v1/users/1")
    print(f"GET /api/v1/users/1 -> {res.status_code} {res.json()}")

    # 3. Test Invalid Type Validation (Path Param type enforcement)
    # Passing 'abc' when 'int' is expected -> should return 422 Unprocessable Entity
    res = client.get("/api/v1/users/abc")
    print(f"GET /api/v1/users/abc (string instead of int) -> {res.status_code}")
    print(f"Validation Error details: {res.json()['detail'][0]['msg']}")

    # 4. Test Nested Path Params
    res = client.get("/api/v1/users/1/orders/ORD-777")
    print(f"GET /api/v1/users/1/orders/ORD-777 -> {res.status_code} {res.json()}")

if __name__ == "__main__":
    test_routes()
