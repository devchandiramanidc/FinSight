from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime

class InsightResponse(BaseModel):
    id: str
    type: str
    title: str
    message: str
    severity: str
    source_data: Optional[Dict[str, Any]] = None
    is_dismissed: bool
    created_at: datetime

    class Config:
        from_attributes = True
