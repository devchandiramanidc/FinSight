from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CategoryBase(BaseModel):
    name: str
    type: str = "expense"  # expense, income, transfer
    color: str = "#6366f1"
    icon: str = "tag"

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None

class CategoryResponse(CategoryBase):
    id: str
    is_system: bool
    user_id: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True
