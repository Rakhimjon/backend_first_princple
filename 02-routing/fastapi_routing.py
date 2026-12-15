"""
Topic 02: Production Routing in FastAPI
Demonstrating APIRouter, typed path parameters, query params, and sub-router composition.
"""

from typing import Optional
from fastapi import APIRouter, FastAPI, HTTPException, Query

app = FastAPI(title="Backend First Principles - Topic 02 Routing")

# 1. Create a dedicated router for Users module
users_router = APIRouter(prefix="/users", tags=["Users"])

# Dummy database
FAKE_USERS = {
    1: {"id": 1, "name": "Alice", "role": "admin"},
    2: {"id": 2, "name": "Bob", "role": "member"},
}

# 2. Static Route + Query Parameters
@users_router.get("/")
def list_users(
    limit: int = Query(default=10, ge=1, le=100, description="Pagination limit"),
    role: Optional[str] = Query(default=None, description="Filter by role")
):
    users = list(FAKE_USERS.values())
    if role:
        users = [u for u in users if u["role"] == role]
    return users[:limit]

# 3. Dynamic Path Parameters with Type Validation
# If user passes "/users/abc", FastAPI automatically rejects with 422 Unprocessable Entity!
@users_router.get("/{user_id}")
def get_user(user_id: int):
    user = FAKE_USERS.get(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    return user

# 4. Nested Path Parameters
@users_router.get("/{user_id}/orders/{order_id}")
def get_user_order(user_id: int, order_id: str):
    return {
        "user_id": user_id,
        "order_id": order_id,
        "status": "delivered",
        "total_amount": 149.99
    }

# 5. Mount the sub-router with a common API prefix
app.include_router(users_router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    print("🚀 FastAPI Routing Server ready at http://127.0.0.1:8000/docs")
    uvicorn.run("fastapi_routing:app", host="127.0.0.1", port=8000, reload=True)
