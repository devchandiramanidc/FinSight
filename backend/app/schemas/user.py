from pydantic import BaseModel, EmailStr, Field
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    email: EmailStr
    full_name: str

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserPreferencesResponse(BaseModel):
    id: str
    currency_code: str
    currency_symbol: str
    date_format: str
    theme: str
    anomaly_sensitivity: str

    class Config:
        from_attributes = True

class UserPreferencesUpdate(BaseModel):
    currency_code: Optional[str] = None
    currency_symbol: Optional[str] = None
    date_format: Optional[str] = None
    theme: Optional[str] = None
    anomaly_sensitivity: Optional[str] = None

class UserResponse(UserBase):
    id: str
    is_active: bool
    created_at: datetime
    preferences: Optional[UserPreferencesResponse] = None

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
