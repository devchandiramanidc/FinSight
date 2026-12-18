from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.recurring import RecurringResponse, RecurringUpdateStatus
from app.services import recurring_service

router = APIRouter()

@router.get("/", response_model=List[RecurringResponse])
def get_recurring_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Detects recurring patterns across user transactions and returns detected/confirmed items."""
    return recurring_service.detect_recurring_transactions(db, current_user)

@router.patch("/{recurring_id}/status", response_model=RecurringResponse)
def update_recurring_status(
    recurring_id: str,
    status_in: RecurringUpdateStatus,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Updates status of a recurring item (confirmed or dismissed)."""
    updated = recurring_service.update_recurring_status(
        db, current_user, recurring_id, status_in.status, status_in.category_id
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Recurring transaction not found")
    return updated
