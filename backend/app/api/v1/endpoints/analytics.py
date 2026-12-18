from typing import Optional, List
from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.analytics import DashboardMetrics, AnomalyItem
from app.services import analytics_service, anomaly_service

router = APIRouter()

@router.get("/dashboard", response_model=DashboardMetrics)
def get_dashboard(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Calculates all KPI cards, monthly trends, category breakdowns, and top merchants."""
    currency_symbol = current_user.preferences.currency_symbol if current_user.preferences else "₹"
    return analytics_service.get_dashboard_metrics(
        db=db,
        user=current_user,
        start_date=start_date,
        end_date=end_date,
        currency_symbol=currency_symbol
    )

@router.get("/anomalies", response_model=List[AnomalyItem])
def get_anomalies(
    sensitivity: str = Query("medium", pattern="^(low|medium|high)$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Detects unusual transactions via Z-score and Isolation Forest."""
    return anomaly_service.detect_anomalies(
        db=db,
        user=current_user,
        sensitivity=sensitivity
    )
