from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from datetime import datetime

class ColumnMapping(BaseModel):
    date_col: str
    description_col: str
    amount_col: Optional[str] = None
    debit_col: Optional[str] = None
    credit_col: Optional[str] = None
    category_col: Optional[str] = None
    account_col: Optional[str] = None

class ImportPreviewRequest(BaseModel):
    mapping: ColumnMapping
    date_format: Optional[str] = None  # None for auto-detect

class ParsedRowPreview(BaseModel):
    row_number: int
    date: Optional[str] = None
    amount: Optional[float] = None
    type: Optional[str] = None
    description: Optional[str] = None
    raw_description: Optional[str] = None
    suggested_category: Optional[str] = None
    is_valid: bool = True
    error_message: Optional[str] = None
    is_duplicate: bool = False

class ImportPreviewResponse(BaseModel):
    total_rows: int
    valid_rows_count: int
    duplicate_rows_count: int
    invalid_rows_count: int
    detected_date_format: Optional[str] = None
    preview_rows: List[ParsedRowPreview]
    headers: List[str]

class ImportConfirmRequest(BaseModel):
    filename: str
    mapping: ColumnMapping
    date_format: Optional[str] = None
    skip_duplicates: bool = True

class ImportBatchResponse(BaseModel):
    id: str
    filename: str
    row_count: int
    accepted_count: int
    duplicate_count: int
    rejected_count: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class ImportRollbackResponse(BaseModel):
    success: bool
    batch_id: str
    deleted_transactions_count: int
    message: str
