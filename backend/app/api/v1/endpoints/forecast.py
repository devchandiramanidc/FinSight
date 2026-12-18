from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.forecast import ForecastResponse
from app.services import forecast_service

router = APIRouter()

@router.get("/", response_model=ForecastResponse)
def get_forecast(
    horizon_months: int = Query(3, ge=1, le=12),
    model_preference: str = Query("auto", pattern="^(auto|moving_average|holt_winters)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Generates an evaluated time-series forecast of future monthly expenses."""
    return forecast_service.generate_expense_forecast(
        db=db,
        user=current_user,
        horizon_months=horizon_months,
        model_preference=model_preference
    )
