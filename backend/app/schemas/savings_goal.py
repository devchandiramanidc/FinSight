from pydantic import BaseModel, Field
from typing import Optional
from decimal import Decimal
from datetime import date, datetime

class SavingsGoalBase(BaseModel):
    name: str
    target_amount: Decimal = Field(..., gt=0)
    current_amount: Decimal = Field(Decimal("0.00"), ge=0)
    target_date: date
    monthly_contribution: Decimal = Field(Decimal("0.00"), ge=0)
    category_id: Optional[str] = None
    notes: Optional[str] = None

class SavingsGoalCreate(SavingsGoalBase):
    pass

class SavingsGoalUpdate(BaseModel):
    name: Optional[str] = None
    target_amount: Optional[Decimal] = Field(None, gt=0)
    current_amount: Optional[Decimal] = Field(None, ge=0)
    target_date: Optional[date] = None
    monthly_contribution: Optional[Decimal] = Field(None, ge=0)
    category_id: Optional[str] = None
    notes: Optional[str] = None

class SavingsGoalResponse(SavingsGoalBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime
    progress_percentage: float
    remaining_amount: Decimal
    projected_months_to_completion: Optional[int] = None
    is_on_track: bool = True

    class Config:
        from_attributes = True
