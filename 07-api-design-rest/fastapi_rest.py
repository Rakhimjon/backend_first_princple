#
#  fastapi_rest.py
#  07-api-design-rest
#
#  Created by Rakhim Abdullayev on 15.12.2026.
#
"""
07 production: REST API dizayni. Resurs: Organization (saytdagi misol).

Qatlamlar (yuqoridan pastga bog'liq, teskari emas):
- Repository: ma'lumot saqlash. Xotirada, realda SQL.
- Service:    biznes qoidalar. HTTP bilmaydi, domen xatosini ko'taradi.
- Controller: HTTP. URL, status kod, header, JSON shakli.

Ishga tushirish: uvicorn fastapi_rest:app --reload
"""

import math
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional, Tuple

from fastapi import APIRouter, FastAPI, Header, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from starlette.exceptions import HTTPException as StarletteHTTPException

MAX_LIMIT = 100


# =============================================================================
# Domen xatolari. Service shularni ko'taradi. Status kodni Controller tanlaydi.
# =============================================================================
class DomainError(Exception):
    code = "error"

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class NotFound(DomainError):
    code = "not_found"


class Conflict(DomainError):
    code = "conflict"


class StaleVersion(DomainError):
    code = "precondition_failed"


# =============================================================================
# Repository: faqat saqlash va o'qish. Qoida yo'q.
# =============================================================================
class OrganizationRepo:
    def __init__(self):
        self._rows: Dict[str, dict] = {}
        self._idempotency: Dict[str, str] = {}  # Idempotency-Key -> org id

    def add(self, row: dict) -> dict:
        self._rows[row["id"]] = row
        return row

    def get(self, org_id: str) -> Optional[dict]:
        return self._rows.get(org_id)

    def all(self) -> List[dict]:
        return list(self._rows.values())

    def delete(self, org_id: str) -> bool:
        return self._rows.pop(org_id, None) is not None

    def find_by_name(self, name: str) -> Optional[dict]:
        return next((r for r in self._rows.values() if r["name"].lower() == name.lower()), None)

    def find_by_idempotency_key(self, key: str) -> Optional[dict]:
        org_id = self._idempotency.get(key)
        return self._rows.get(org_id) if org_id else None

    def save_idempotency_key(self, key: str, org_id: str) -> None:
        # Realda: UNIQUE indeksli jadvalga atomik INSERT. Dict bitta jarayonda yetadi.
        self._idempotency[key] = org_id

    def clear(self) -> None:
        self._rows.clear()
        self._idempotency.clear()


# =============================================================================
# Service: biznes qoidalar. Request, Response, status kod bu yerda YO'Q.
# =============================================================================
class OrganizationService:
    def __init__(self, repo: OrganizationRepo):
        self.repo = repo

    def create(self, name: str, idempotency_key: Optional[str] = None) -> Tuple[dict, bool]:
        """(org, yangi_yaratildimi) qaytaradi."""
        if idempotency_key:
            existing = self.repo.find_by_idempotency_key(idempotency_key)
            if existing:
                return existing, False
        if self.repo.find_by_name(name):
            raise Conflict(f"'{name}' nomli tashkilot allaqachon bor")
        org = self.repo.add({
            "id": "org_" + uuid.uuid4().hex[:8],
            "name": name,
            "status": "active",  # default qiymatni server qo'yadi
            "created_at": datetime.now(timezone.utc),
            "version": 1,
        })
        if idempotency_key:
            self.repo.save_idempotency_key(idempotency_key, org["id"])
        return org, True

    def list(self, status: Optional[str], name: Optional[str], sort_by: str,
             descending: bool, page: int, limit: int) -> Tuple[List[dict], int]:
        rows = self.repo.all()
        if status:
            rows = [r for r in rows if r["status"] == status]
        if name:
            rows = [r for r in rows if name.lower() in r["name"].lower()]
        rows.sort(key=lambda r: r[sort_by], reverse=descending)
        start = (page - 1) * limit
        return rows[start:start + limit], len(rows)

    def get(self, org_id: str) -> dict:
        org = self.repo.get(org_id)
        if not org:
            raise NotFound(f"'{org_id}' tashkiloti topilmadi")
        return org

    def update(self, org_id: str, changes: dict, expected_version: Optional[int] = None) -> dict:
        org = self.get(org_id)
        if expected_version is not None and expected_version != org["version"]:
            raise StaleVersion("Yozuv siz o'qiganingizdan keyin o'zgargan. Qayta o'qing.")
        new_name = changes.get("name")
        if new_name:
            other = self.repo.find_by_name(new_name)
            if other and other["id"] != org_id:
                raise Conflict(f"'{new_name}' nomli tashkilot allaqachon bor")
        org.update(changes)
        org["version"] += 1
        return org

    def archive(self, org_id: str) -> dict:
        org = self.get(org_id)
        if org["status"] == "archived":
            raise Conflict("Tashkilot allaqachon arxivlangan")
        # Realda: loyihalar, vazifalar, ruxsatlar ham arxivlanadi. Shuning uchun PATCH emas.
        org["status"] = "archived"
        org["version"] += 1
        return org

    def delete(self, org_id: str) -> None:
        if not self.repo.delete(org_id):
            raise NotFound(f"'{org_id}' tashkiloti topilmadi")


# =============================================================================
# Controller: HTTP qatlami.
# =============================================================================
repo = OrganizationRepo()
service = OrganizationService(repo)
app = FastAPI(title="07-rest-production")
router = APIRouter(prefix="/v1/organizations", tags=["organizations"])


# --- JSON shakllari (DTO). Tashqarida camelCase, ichkarida snake_case. ---
class CamelIn(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True,
                              extra="forbid", str_strip_whitespace=True)


class CamelOut(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class OrganizationCreate(CamelIn):
    name: str = Field(min_length=2, max_length=100)


class OrganizationPatch(CamelIn):
    name: Optional[str] = Field(default=None, min_length=2, max_length=100)


class OrganizationOut(CamelOut):
    id: str
    name: str
    status: str
    created_at: datetime


class OrganizationPage(CamelOut):
    data: List[OrganizationOut]
    total: int
    page: int
    limit: int
    total_pages: int


# --- Yordamchilar ---
def etag(org: dict) -> str:
    return f'"v{org["version"]}"'


def parse_etag(value: str) -> int:
    """'"v3"' -> 3. Noto'g'ri format: -1 (hech qaysi versiyaga mos kelmaydi -> 412)."""
    raw = value.strip().strip('"')
    return int(raw[1:]) if raw.startswith("v") and raw[1:].isdigit() else -1


def error_response(request: Request, status: int, code: str, message: str,
                   details: Optional[list] = None) -> JSONResponse:
    """Hamma xato bitta shaklda. Mijoz faqat shu shaklni parse qiladi."""
    return JSONResponse(status_code=status, content={"error": {
        "code": code,
        "message": message,
        "details": details or [],
        "requestId": request.state.request_id,
    }})


# --- Middleware: har so'rovga requestId (06-bob) ---
@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request.state.request_id = request.headers.get("X-Request-ID") or "req_" + uuid.uuid4().hex[:8]
    response = await call_next(request)
    response.headers["X-Request-ID"] = request.state.request_id
    return response


# --- Domen xatosi -> HTTP status. Bu xarita faqat Controller'da. ---
STATUS_BY_ERROR = {NotFound: 404, Conflict: 409, StaleVersion: 412}


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return error_response(request, STATUS_BY_ERROR.get(type(exc), 400), exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(p) for p in e["loc"][1:]), "issue": e["msg"]} for e in exc.errors()]
    if all(e["loc"][0] in ("query", "path", "header") for e in exc.errors()):
        # URL yoki header noto'g'ri: so'rovning o'zi buzuq
        return error_response(request, 400, "invalid_request", "So'rov parametrlari noto'g'ri.", details)
    return error_response(request, 422, "validation_failed", "Ba'zi maydonlar noto'g'ri.", details)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    code = "not_found" if exc.status_code == 404 else "http_error"
    return error_response(request, exc.status_code, code, str(exc.detail))


# --- Endpointlar ---
@router.get("", response_model=OrganizationPage)
def list_organizations(
    status: Optional[Literal["active", "archived"]] = None,
    name: Optional[str] = None,
    sort_by: Literal["createdAt", "name"] = Query("createdAt", alias="sortBy"),
    sort_order: Literal["asc", "desc"] = Query("desc", alias="sortOrder"),
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1),
):
    limit = min(limit, MAX_LIMIT)  # 1000 so'ralsa ham 100 beramiz: DB ni himoya qilish
    field = "created_at" if sort_by == "createdAt" else "name"
    items, total = service.list(status, name, field, sort_order == "desc", page, limit)
    return {"data": items, "total": total, "page": page, "limit": limit,
            "total_pages": math.ceil(total / limit)}


@router.post("", response_model=OrganizationOut, status_code=201)
def create_organization(body: OrganizationCreate, response: Response,
                        idempotency_key: Optional[str] = Header(None)):
    org, created = service.create(body.name, idempotency_key)
    response.headers["Location"] = f"/v1/organizations/{org['id']}"
    response.headers["ETag"] = etag(org)
    if not created:
        response.headers["Idempotent-Replayed"] = "true"
    return org


@router.get("/{org_id}", response_model=OrganizationOut)
def get_organization(org_id: str, response: Response, if_none_match: Optional[str] = Header(None)):
    org = service.get(org_id)
    if if_none_match == etag(org):
        return Response(status_code=304, headers={"ETag": etag(org)})  # o'zgarmagan, body yubormaymiz
    response.headers["ETag"] = etag(org)
    return org


@router.patch("/{org_id}", response_model=OrganizationOut)
def patch_organization(org_id: str, body: OrganizationPatch, response: Response,
                       if_match: Optional[str] = Header(None)):
    expected = parse_etag(if_match) if if_match else None
    org = service.update(org_id, body.model_dump(exclude_none=True), expected)
    response.headers["ETag"] = etag(org)
    return org


@router.delete("/{org_id}", status_code=204)
def delete_organization(org_id: str):
    service.delete(org_id)
    return Response(status_code=204)


@router.post("/{org_id}/archive", response_model=OrganizationOut)
def archive_organization(org_id: str, response: Response):
    org = service.archive(org_id)  # custom action: 200, 201 emas (yangi resurs yaratilmadi)
    response.headers["ETag"] = etag(org)
    return org


app.include_router(router)


@app.get("/healthz")
def health():
    return {"status": "ok"}
