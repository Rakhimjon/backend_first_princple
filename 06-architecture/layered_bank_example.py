"""
Topic 06: Layered Architecture (Clean Architecture Pattern)
Clear separation of concerns:
1. Middleware -> Measures latency
2. Controller -> Handles HTTP / DTOs
3. Service    -> Pure business logic (No HTTP knowledge!)
4. Repository -> Pure data storage (No business rules!)
"""

import time
from typing import Dict, Optional
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request, status
from pydantic import BaseModel, Field

# ============================================================================
# 1. DOMAIN ENTITY (SOF BIZNES OBYEKTI)
# ============================================================================

class Account:
    def __init__(self, account_id: int, owner_name: str, balance: float):
        self.account_id = account_id
        self.owner_name = owner_name
        self.balance = balance

    def withdraw(self, amount: float):
        if amount > self.balance:
            raise ValueError(f"Mablag' yetarli emas! Mavjud balans: {self.balance} so'm")
        self.balance -= amount

    def deposit(self, amount: float):
        if amount <= 0:
            raise ValueError("O'tkazilayotgan summa noldan katta bo'lishi shart!")
        self.balance += amount


# ============================================================================
# 2. REPOSITORY LAYER (OMBORCHI - MA'LUMOT QATLAMI)
# ============================================================================

class AccountRepository:
    def __init__(self):
        # Simulated database storage
        self._storage: Dict[int, Account] = {
            1: Account(account_id=1, owner_name="Abdurahim", balance=1_000_000.0),
            2: Account(account_id=2, owner_name="Bobur", balance=250_000.0),
        }

    def find_by_id(self, account_id: int) -> Optional[Account]:
        """Fetches an account from storage by ID."""
        return self._storage.get(account_id)

    def save(self, account: Account) -> None:
        """Saves or updates an account in storage."""
        self._storage[account.account_id] = account


# Singleton instance of repository (In real app, injected per request/pool)
account_repo = AccountRepository()


# ============================================================================
# 3. SERVICE LAYER (AQL / BIZNES LOGIKA QATLAMI)
# ============================================================================

class TransferService:
    def __init__(self, repository: AccountRepository):
        self.repository = repository

    def transfer_money(self, from_account_id: int, to_account_id: int, amount: float) -> dict:
        """
        Pure business rules:
        - Both accounts must exist.
        - Sender and receiver cannot be the same.
        - Sender must have sufficient balance.
        Notice: This class knows NOTHING about HTTP, requests, or JSON!
        """
        if from_account_id == to_account_id:
            raise ValueError("O'z-o'ziga pul o'tkazish mumkin emas!")

        sender = self.repository.find_by_id(from_account_id)
        if not sender:
            raise LookupError(f"Yuboruvchi hisobi (ID: {from_account_id}) topilmadi!")

        receiver = self.repository.find_by_id(to_account_id)
        if not receiver:
            raise LookupError(f"Qabul qiluvchi hisobi (ID: {to_account_id}) topilmadi!")

        # Execute business logic
        sender.withdraw(amount)
        receiver.deposit(amount)

        # Persist updated states to repository
        self.repository.save(sender)
        self.repository.save(receiver)

        return {
            "from_user": sender.owner_name,
            "to_user": receiver.owner_name,
            "transferred_amount": amount,
            "sender_new_balance": sender.balance,
        }


def get_transfer_service() -> TransferService:
    """Dependency Injection provider."""
    return TransferService(repository=account_repo)


# ============================================================================
# 4. CONTROLLER LAYER (ESHIKBON / HTTP QATLAMI)
# ============================================================================

router = APIRouter(prefix="/api/v1/transfers", tags=["Banking"])


class TransferRequestDTO(BaseModel):
    from_account_id: int = Field(gt=0, description="Yuboruvchi hisob raqami")
    to_account_id: int = Field(gt=0, description="Qabul qiluvchi hisob raqami")
    amount: float = Field(gt=0, description="O'tkazilayotgan summa (so'm)")


@router.post("", status_code=status.HTTP_200_OK, summary="Execute a bank transfer")
def transfer_endpoint(
    dto: TransferRequestDTO,
    service: TransferService = Depends(get_transfer_service),
):
    """
    Controller only maps HTTP requests to Service calls and maps exceptions to HTTP status codes!
    """
    try:
        result = service.transfer_money(
            from_account_id=dto.from_account_id,
            to_account_id=dto.to_account_id,
            amount=dto.amount,
        )
        return {
            "success": True,
            "message": "Pul muvaffaqiyatli o'tkazildi!",
            "data": result,
        }
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ============================================================================
# 5. MIDDLEWARE (UMUMIY FILTR / NAZORATCHI)
# ============================================================================

app = FastAPI(title="Layered Architecture Banking Service")


@app.middleware("http")
async def performance_logging_middleware(request: Request, call_next):
    """
    Measures how long each request took and logs it, adding X-Response-Time header.
    """
    start_time = time.perf_counter()
    
    # Pass request down to the controllers
    response = await call_next(request)
    
    duration_ms = (time.perf_counter() - start_time) * 1000
    response.headers["X-Response-Time-Ms"] = f"{duration_ms:.2f}ms"
    
    print(f"⏱️ [Middleware] {request.method} {request.url.path} bajarildi: {duration_ms:.2f}ms")
    return response


app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    print("🚀 Banking Service running at http://127.0.0.1:8000")
    print("📖 Docs at http://127.0.0.1:8000/docs")
    uvicorn.run("layered_bank_example:app", host="127.0.0.1", port=8000, reload=True)
