from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from datetime import date, datetime
from app.schemas.category import CategoryResponse

class RecurringResponse(BaseModel):
    id: str
    user_id: str
    merchant_name: str
    typical_amount: Decimal
    frequency: str
    last_date: date
    confidence_score: float
    status: str  # detected, confirmed, dismissed
    category_id: Optional[str] = None
    created_at: datetime
    category: Optional[CategoryResponse] = None

    class Config:
        from_attributes = True

class RecurringUpdateStatus(BaseModel):
    status: str = Field(..., pattern="^(detected|confirmed|dismissed)$")
    category_id: Optional[str] = None
