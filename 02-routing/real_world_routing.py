"""
Topic 02: Real-World Production Routing Pattern
All functions, parameters, and classes are written in standard professional English.
"""

from typing import Optional
from fastapi import APIRouter, FastAPI, HTTPException, Query, status

app = FastAPI(title="Real-World Routing Service")

# Dedicated router for Users module with prefix and tags for Swagger Docs
users_router = APIRouter(prefix="/users", tags=["Users"])

# Simulated database records
DATABASE = {
    1: {"id": 1, "username": "alex", "email": "alex@company.com", "role": "admin"},
    2: {"id": 2, "username": "sara", "email": "sara@company.com", "role": "member"},
}


# ============================================================================
# 1. STATIC PATHS (MUST BE REGISTERED BEFORE DYNAMIC PATHS)
# ============================================================================

@users_router.get(
    "/me",
    summary="Get current authenticated user profile",
    status_code=status.HTTP_200_OK,
)
def get_current_user_profile():
    """
    Simulates fetching the profile of the currently logged-in user.
    In a real app, this extracts user information from the JWT token.
    """
    return {
        "authenticated": True,
        "user": {"id": 1, "username": "alex", "email": "alex@company.com"},
    }


@users_router.get(
    "/search",
    summary="Search users with query parameters and pagination",
    status_code=status.HTTP_200_OK,
)
def search_users(
    query: Optional[str] = Query(default=None, min_length=2, max_length=50, description="Search keyword"),
    limit: int = Query(default=10, ge=1, le=100, description="Items per page"),
    offset: int = Query(default=0, ge=0, description="Skip items"),
):
    """
    Search endpoint with query parameters:
    Example: GET /users/search?query=alex&limit=5&offset=0
    """
    results = list(DATABASE.values())
    if query:
        results = [u for u in results if query.lower() in u["username"].lower()]
    return {
        "total": len(results),
        "limit": limit,
        "offset": offset,
        "items": results[offset : offset + limit],
    }


# ============================================================================
# 2. DYNAMIC PARAMETRIC PATHS (PLACED AFTER STATIC PATHS)
# ============================================================================

@users_router.get(
    "/{user_id}",
    summary="Get a single user by integer ID",
    status_code=status.HTTP_200_OK,
)
def get_user_by_id(user_id: int):
    """
    Fetch a user by numeric ID.
    If client sends non-integer (e.g., /users/abc), FastAPI returns 422 automatically.
    If user is not found, returns 404.
    """
    user = DATABASE.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} was not found",
        )
    return user


# Mount router to main application
app.include_router(users_router, prefix="/api/v1")


if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Server on http://127.0.0.1:8000")
    print("📖 Swagger UI Docs available at: http://127.0.0.1:8000/docs")
    uvicorn.run("real_world_routing:app", host="127.0.0.1", port=8000, reload=True)
