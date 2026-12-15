"""
Topic 04: Production Authentication & Authorization in FastAPI
Features:
- Bcrypt password hashing (with auto-generated random Salt)
- JWT Access Token (15 min) + Refresh Token
- Dependency Injection (Depends) for protected routes
- Role-Based Access Control (RBAC)
- JWT kaliti env var'dan (JWT_SECRET_KEY). Berilmasa server ishga tushmaydi (14-bob).
"""

from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from typing import Optional
import bcrypt
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from pydantic import BaseModel, ConfigDict, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 15


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Default yo'q: berilmasa ValidationError. 32 belgidan qisqa kalit brute-force bilan topiladi.
    jwt_secret_key: SecretStr = Field(min_length=32)


@lru_cache
def get_settings() -> Settings:
    return Settings()


def secret_key() -> str:
    return get_settings().jwt_secret_key.get_secret_value()


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_settings()  # fail fast: kalitsiz server port ochmaydi
    yield


app = FastAPI(title="Production Auth & RBAC Service", lifespan=lifespan)
security = HTTPBearer()

# In-memory database
USERS_DB = {}


# ============================================================================
# 1. PWD HASHING UTILITIES (BCRYPT)
# ============================================================================

def hash_password(plain_password: str) -> str:
    """Hashes a password using Bcrypt with an automatic random salt."""
    salt = bcrypt.gensalt(rounds=12)
    hashed_bytes = bcrypt.hashpw(plain_password.encode("utf-8"), salt)
    return hashed_bytes.decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against the stored Bcrypt hash."""
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


# ============================================================================
# 2. JWT TOKEN UTILITIES
# ============================================================================

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, secret_key(), algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, secret_key(), algorithms=[ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired! Please log in again.",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token!",
        )


# ============================================================================
# 3. REQUEST & RESPONSE SCHEMAS
# ============================================================================

class RegisterRequest(BaseModel):
    # role maydoni YO'Q: mijoz o'ziga admin rolini bera olmaydi (mass assignment).
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=30)
    email: str = Field(pattern=r"^[\w\.-]+@[\w\.-]+\.\w+$")
    password: str = Field(min_length=6, description="At least 6 characters")


class LoginRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "Bearer"
    expires_in_minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str


# ============================================================================
# 4. DEPENDENCY INJECTION: GET CURRENT USER & RBAC
# ============================================================================

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """
    Extracts and validates the Bearer token from the Authorization header.
    In Flutter: headers: {'Authorization': 'Bearer <token>'}
    """
    token = credentials.credentials
    payload = decode_token(token)
    user_id = int(payload.get("sub"))
    user = USERS_DB.get(user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User belonging to this token no longer exists.",
        )
    return user


def require_role(required_role: str):
    """Factory dependency that restricts endpoints to specific roles (RBAC)."""
    def role_checker(current_user: dict = Depends(get_current_user)):
        if current_user["role"] != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied! Requires '{required_role}' role.",
            )
        return current_user
    return role_checker


# ============================================================================
# 5. AUTHENTICATION ENDPOINTS
# ============================================================================

@app.post("/api/v1/auth/register", status_code=status.HTTP_201_CREATED, response_model=UserResponse)
def register(payload: RegisterRequest):
    # Check if email is already registered
    for u in USERS_DB.values():
        if u["email"] == payload.email:
            raise HTTPException(status_code=400, detail="Email is already registered.")

    new_id = len(USERS_DB) + 1
    user_record = {
        "id": new_id,
        "username": payload.username,
        "email": payload.email,
        "hashed_password": hash_password(payload.password),
        "role": "member",  # admin faqat qo'lda (DB yoki alohida admin endpoint) beriladi
    }
    USERS_DB[new_id] = user_record

    return UserResponse(
        id=user_record["id"],
        username=user_record["username"],
        email=user_record["email"],
        role=user_record["role"],
    )


@app.post("/api/v1/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest):
    # Find user by email
    user = next((u for u in USERS_DB.values() if u["email"] == payload.email), None)
    if not user or not verify_password(payload.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password.",
        )

    # Issue JWT Token with user_id in 'sub' (subject) claim as string (RFC 7519)
    access_token = create_access_token(data={"sub": str(user["id"]), "role": user["role"]})
    return TokenResponse(access_token=access_token)


# ============================================================================
# 6. PROTECTED ENDPOINTS (AUTHENTICATED & AUTHORIZED)
# ============================================================================

@app.get("/api/v1/users/profile", response_model=UserResponse)
def get_my_profile(current_user: dict = Depends(get_current_user)):
    """Any authenticated user can access their own profile."""
    return current_user


@app.get("/api/v1/admin/dashboard")
def get_admin_dashboard(admin_user: dict = Depends(require_role("admin"))):
    """ONLY users with role='admin' can access this endpoint!"""
    return {
        "message": f"Welcome to the secret Admin Dashboard, {admin_user['username']}!",
        "total_users": len(USERS_DB),
    }


if __name__ == "__main__":
    import uvicorn
    print("🚀 Auth Service running at http://127.0.0.1:8000")
    print("📖 Swagger Docs at http://127.0.0.1:8000/docs")
    uvicorn.run("fastapi_auth_production:app", host="127.0.0.1", port=8000, reload=True)
