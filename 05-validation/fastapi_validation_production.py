"""
Topic 05: Production Validation & DTO in FastAPI
Features:
- DTO with strict boundary checks (positive integers, length limits)
- Regex validation for local formats (e.g., Uzbekistan phone numbers)
- Custom validator for XSS sanitization using @field_validator
"""

import html
import re
from typing import Optional
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, field_validator

app = FastAPI(title="Production Validation & DTO Service")


# ============================================================================
# 1. DTO DEFINITIONS
# ============================================================================

class CreateOrderDTO(BaseModel):
    product_id: int = Field(
        gt=0,
        description="Must be a positive database ID",
        examples=[101],
    )
    quantity: int = Field(
        ge=1,
        le=50,
        description="Must be between 1 and 50 items per order",
        examples=[2],
    )
    phone_number: str = Field(
        pattern=r"^\+998\d{9}$",
        description="Uzbekistan mobile format: +998901234567",
        examples=["+998901234567"],
    )
    delivery_notes: Optional[str] = Field(
        default=None,
        max_length=200,
        description="Optional customer notes (max 200 chars)",
    )

    # Forbid unknown extra fields (Mass Assignment protection)
    model_config = ConfigDict(extra="forbid")

    @field_validator("delivery_notes")
    @classmethod
    def sanitize_delivery_notes(cls, value: Optional[str]) -> Optional[str]:
        """
        Sanitizes input by escaping HTML tags to neutralize XSS attacks.
        Example: `<script>alert(1)</script>` becomes `&lt;script&gt;alert(1)&lt;/script&gt;`
        """
        if value:
            clean_value = html.escape(value.strip())
            return clean_value
        return value


class OrderResponseDTO(BaseModel):
    order_id: int
    product_id: int
    quantity: int
    unit_price: float
    total_amount: float
    phone_number: str
    delivery_notes: Optional[str]


# Simulated catalog
PRODUCT_CATALOG = {
    101: {"name": "Smartphone", "price": 499.99},
    102: {"name": "Wireless Headphones", "price": 89.99},
}


# ============================================================================
# 2. ENDPOINTS
# ============================================================================

@app.post(
    "/api/v1/orders",
    response_model=OrderResponseDTO,
    status_code=status.HTTP_201_CREATED,
    summary="Create order with strict DTO validation",
)
def create_order(dto: CreateOrderDTO):
    # Verify product exists in catalog
    product = PRODUCT_CATALOG.get(dto.product_id)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product {dto.product_id} not found in catalog",
        )

    # Safe calculation using validated quantities
    total = round(product["price"] * dto.quantity, 2)

    return OrderResponseDTO(
        order_id=9876,
        product_id=dto.product_id,
        quantity=dto.quantity,
        unit_price=product["price"],
        total_amount=total,
        phone_number=dto.phone_number,
        delivery_notes=dto.delivery_notes,
    )


if __name__ == "__main__":
    import uvicorn
    print("🚀 Validation Service running at http://127.0.0.1:8000")
    print("📖 Docs at http://127.0.0.1:8000/docs")
    uvicorn.run("fastapi_validation_production:app", host="127.0.0.1", port=8000, reload=True)
