"""
Topic 02: Production Best Practice - Unified Standard Response Pattern
All responses (Success and Errors) follow a predictable envelope contract.
"""

from typing import Any, Generic, List, Optional, TypeVar
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

T = TypeVar("T")


# ============================================================================
# 1. UNIFIED RESPONSE SCHEMAS (DATA CONTRACT)
# ============================================================================

class ApiErrorDetail(BaseModel):
    field: Optional[str] = None
    issue: str


class ApiError(BaseModel):
    code: str
    details: Optional[List[ApiErrorDetail]] = None


class ApiResponse(BaseModel, Generic[T]):
    """
    Standard Response Envelope used across all endpoints.
    In Flutter (Dart), this matches: class ApiResponse<T> { bool success; String message; T? data; ApiError? error; }
    """
    success: bool
    message: str
    data: Optional[T] = None
    error: Optional[ApiError] = None


# Example Domain Model
class User(BaseModel):
    id: int
    username: str
    email: str


class CreateUserRequest(BaseModel):
    username: str = Field(min_length=3, max_length=20, description="Username must be between 3 and 20 chars")
    email: str = Field(pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$", description="Valid email format")
    age: int = Field(ge=18, le=100, description="User must be at least 18 years old")


# ============================================================================
# 2. FASTAPI APPLICATION SETUP
# ============================================================================

app = FastAPI(title="Production Standard Response Pattern API")

# Mock database
DATABASE = {
    1: {"id": 1, "username": "alex", "email": "alex@company.com"},
    2: {"id": 2, "username": "sara", "email": "sara@company.com"},
}


# ============================================================================
# 3. GLOBAL EXCEPTION HANDLERS (AUTOMATIC ERROR UNIFICATION)
# ============================================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """
    Catches all manual HTTPExceptions (e.g. 404, 401, 403) and formats them
    into our standard ApiResponse error envelope.
    """
    response_payload = ApiResponse[None](
        success=False,
        message=str(exc.detail),
        data=None,
        error=ApiError(code=f"HTTP_{exc.status_code}"),
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=response_payload.model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Catches all 422 Unprocessable Entity input errors and formats them into clean,
    readable field-by-field error messages for the frontend.
    """
    error_details: List[ApiErrorDetail] = []
    for err in exc.errors():
        field_path = " -> ".join(str(loc) for loc in err["loc"] if loc != "body")
        error_details.append(
            ApiErrorDetail(
                field=field_path or "root",
                issue=err["msg"],
            )
        )

    response_payload = ApiResponse[None](
        success=False,
        message="Request validation failed. Please check the input parameters.",
        data=None,
        error=ApiError(code="VALIDATION_ERROR", details=error_details),
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=response_payload.model_dump(),
    )


@app.exception_handler(Exception)
async def global_unhandled_exception_handler(request: Request, exc: Exception):
    """
    Safety net: Catches any unexpected server crash (500) and prevents leaking
    internal Python stack traces or sensitive database credentials.
    """
    response_payload = ApiResponse[None](
        success=False,
        message="An unexpected internal server error occurred. Please try again later.",
        data=None,
        error=ApiError(code="INTERNAL_SERVER_ERROR"),
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=response_payload.model_dump(),
    )


# ============================================================================
# 4. ENDPOINTS RETURNING UNIFIED RESPONSES
# ============================================================================

@app.get(
    "/api/v1/users/me",
    response_model=ApiResponse[User],
    summary="Get current user with standard envelope",
)
def get_current_user():
    current_user = DATABASE[1]
    return ApiResponse(
        success=True,
        message="Current user profile retrieved successfully",
        data=current_user,
    )


@app.get(
    "/api/v1/users/{user_id}",
    response_model=ApiResponse[User],
    summary="Get user by ID with standard envelope",
)
def get_user_by_id(user_id: int):
    user = DATABASE.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with ID {user_id} does not exist",
        )
    return ApiResponse(
        success=True,
        message=f"User {user_id} found successfully",
        data=user,
    )


@app.post(
    "/api/v1/users",
    response_model=ApiResponse[User],
    status_code=status.HTTP_201_CREATED,
    summary="Create a new user with strict validation",
)
def create_user(payload: CreateUserRequest):
    new_id = len(DATABASE) + 1
    new_user = {
        "id": new_id,
        "username": payload.username,
        "email": payload.email,
    }
    DATABASE[new_id] = new_user

    return ApiResponse(
        success=True,
        message="User account created successfully",
        data=new_user,
    )


if __name__ == "__main__":
    import uvicorn
    print("🚀 Unified Response Pattern Server running at http://127.0.0.1:8000")
    print("📖 Swagger UI Docs at http://127.0.0.1:8000/docs")
    uvicorn.run("standard_response_pattern:app", host="127.0.0.1", port=8000, reload=True)
