from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from datetime import datetime
from app.schemas.category import CategoryResponse

class BudgetBase(BaseModel):
    category_id: str
    period_month: int = Field(..., ge=1, le=12)
    period_year: int = Field(..., ge=2000, le=2100)
    amount_limit: Decimal = Field(..., gt=0)
    alert_threshold_pct: int = Field(80, ge=1, le=100)

class BudgetCreate(BudgetBase):
    pass

class BudgetUpdate(BaseModel):
    amount_limit: Optional[Decimal] = Field(None, gt=0)
    alert_threshold_pct: Optional[int] = Field(None, ge=1, le=100)

class BudgetResponse(BudgetBase):
    id: str
    user_id: str
    created_at: datetime
    category: Optional[CategoryResponse] = None

    class Config:
        from_attributes = True

class BudgetStatusResponse(BudgetResponse):
    spent_amount: Decimal
    remaining_amount: Decimal
    utilization_percentage: float
    is_exceeded: bool
    is_alert_triggered: bool
