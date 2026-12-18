from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from app.schemas.category import CategoryResponse

class TransactionBase(BaseModel):
    date: date
    amount: Decimal
    type: str = Field(..., pattern="^(debit|credit)$")
    description: str
    raw_description: Optional[str] = None
    category_id: Optional[str] = None
    account_name: Optional[str] = "Primary Account"
    notes: Optional[str] = None

class TransactionCreate(TransactionBase):
    category_confirmed: bool = True

class TransactionUpdate(BaseModel):
    date: Optional[date] = None
    amount: Optional[Decimal] = None
    type: Optional[str] = Field(None, pattern="^(debit|credit)$")
    description: Optional[str] = None
    category_id: Optional[str] = None
    category_confirmed: Optional[bool] = None
    account_name: Optional[str] = None
    notes: Optional[str] = None

class TransactionResponse(TransactionBase):
    id: str
    user_id: str
    import_batch_id: Optional[str] = None
    category_confirmed: bool
    is_recurring: bool
    content_hash: str
    created_at: datetime
    updated_at: datetime
    category: Optional[CategoryResponse] = None

    class Config:
        from_attributes = True

class PaginatedTransactions(BaseModel):
    items: List[TransactionResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
