"""
Topic 03: Production Serialization Best Practices in FastAPI
Demonstrating Response Models, Field Filtering (Hiding Passwords), and CamelCase Aliasing.
"""

from typing import Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr
from pydantic.alias_generators import to_camel

app = FastAPI(title="Serialization Best Practices API")


# ============================================================================
# 1. MODELS: DATA TRANSFER OBJECTS (DTOs)
# ============================================================================

class CamelModel(BaseModel):
    """
    Base model that converts snake_case Python fields into camelCase JSON for Flutter.
    Example: `created_at` in Python becomes `createdAt` in JSON!
    """
    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


class UserInDB(BaseModel):
    """
    The full user object as stored in the database (Contains sensitive data!).
    """
    id: int
    username: str
    email: str
    hashed_password: str  # SECRET: Never expose to frontend!
    is_active: bool
    is_admin: bool


class UserPublicResponse(CamelModel):
    """
    The public response DTO sent across the wire to Flutter.
    Notice: `hashed_password` is completely omitted for security!
    """
    id: int
    username: str
    email: str
    is_active: bool


# Mock database with hashed passwords
DATABASE = {
    1: UserInDB(
        id=1,
        username="alex",
        email="alex@company.com",
        hashed_password="$2b$12$e8YqJmX2b9zU9v...",
        is_active=True,
        is_admin=False,
    ),
    2: UserInDB(
        id=2,
        username="sara",
        email="sara@company.com",
        hashed_password="$2b$12$K8aP1vN4c7wY...",
        is_active=True,
        is_admin=True,
    ),
}


# ============================================================================
# 2. ENDPOINTS WITH SAFE SERIALIZATION
# ============================================================================

@app.get(
    "/api/v1/users/{user_id}",
    response_model=UserPublicResponse,
    summary="Get user profile with safe serialization",
)
def get_user_profile(user_id: int):
    """
    Even though the database record contains `hashed_password`,
    FastAPI serializes ONLY the fields defined in `UserPublicResponse`!
    It also converts keys to camelCase (e.g., isActive) for Flutter frontend.
    """
    user = DATABASE.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} was not found",
        )
    return user


# ============================================================================
# 3. STRICT DTO (bizning 03-dars qoidasi: jim coercion yo'q)
# ============================================================================

class UserIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: StrictInt = Field(ge=1, le=2147483647)
    name: StrictStr = Field(min_length=1, max_length=50)
    is_active: StrictBool = True
    balance_cents: StrictInt = Field(ge=0, default=0)


@app.post("/users", status_code=201)
def create_user(u: UserIn):
    return u.model_dump()


if __name__ == "__main__":
    import uvicorn
    print("🚀 Serialization API running at http://127.0.0.1:8000/docs")
    uvicorn.run("fastapi_serialization:app", host="127.0.0.1", port=8000, reload=True)
