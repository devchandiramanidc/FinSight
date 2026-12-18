from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class ForecastPoint(BaseModel):
    date: str  # YYYY-MM
    projected_amount: float
    lower_bound: float
    upper_bound: float

class ForecastHistoricalPoint(BaseModel):
    date: str  # YYYY-MM
    actual_amount: float

class ForecastRequest(BaseModel):
    horizon_months: int = Field(3, ge=1, le=12)
    model_preference: Optional[str] = "auto"  # auto, moving_average, holt_winters, linear_trend

class ForecastResponse(BaseModel):
    model_type: str
    historical_months_count: int
    horizon_months: int
    error_mae: Optional[float] = None
    error_rmse: Optional[float] = None
    error_mape: Optional[float] = None
    historical_series: List[ForecastHistoricalPoint]
    forecast_points: List[ForecastPoint]
    model_explanation: str
    data_limitation_warning: Optional[str] = None
    created_at: datetime
