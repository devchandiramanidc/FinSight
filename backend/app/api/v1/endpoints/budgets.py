from typing import List
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.budget import BudgetCreate, BudgetStatusResponse, BudgetResponse
from app.services import budget_service

router = APIRouter()

@router.get("/", response_model=List[BudgetStatusResponse])
def get_budgets(
    month: int = Query(None, ge=1, le=12),
    year: int = Query(None, ge=2000, le=2100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns monthly budgets for the user with calculated spent amount and utilization."""
    today = date.today()
    m = month or today.month
    y = year or today.year
    return budget_service.get_user_budget_statuses(db, current_user, m, y)

@router.post("/", response_model=BudgetResponse, status_code=status.HTTP_201_CREATED)
def create_or_update_budget(
    budget_in: BudgetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Sets a budget limit for a category in a specific month/year."""
    return budget_service.create_or_update_budget(db, current_user, budget_in)

@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deletes a budget owned by the current user."""
    success = budget_service.delete_budget(db, current_user, budget_id)
    if not success:
        raise HTTPException(status_code=404, detail="Budget not found")
    return None
