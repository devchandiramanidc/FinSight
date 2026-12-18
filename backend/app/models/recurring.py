import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Numeric, Date, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid() -> str:
    return str(uuid.uuid4())

class RecurringTransaction(Base):
    __tablename__ = "recurring_transactions"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    merchant_name = Column(String(120), nullable=False, index=True)
    typical_amount = Column(Numeric(12, 2), nullable=False)
    frequency = Column(String(20), nullable=False)  # weekly, biweekly, monthly, yearly
    last_date = Column(Date, nullable=False)
    confidence_score = Column(Numeric(4, 3), default=1.000, nullable=False)
    status = Column(String(20), default="detected", nullable=False)  # detected, confirmed, dismissed
    category_id = Column(String(36), ForeignKey("categories.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="recurring_items")
    category = relationship("Category")
