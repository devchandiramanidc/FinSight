import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Numeric, Integer, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class ForecastRun(Base):
    __tablename__ = "forecast_runs"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    horizon_months = Column(Integer, nullable=False)
    model_type = Column(String(50), nullable=False)  # moving_average, holt_winters, linear_trend
    historical_months = Column(Integer, nullable=False)
    error_mae = Column(Numeric(12, 2), nullable=True)
    error_rmse = Column(Numeric(12, 2), nullable=True)
    error_mape = Column(Numeric(6, 2), nullable=True)
    forecast_data = Column(Text, nullable=False)  # JSON serialized predictions & intervals
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="forecast_runs")
