from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.savings_goal import SavingsGoalCreate, SavingsGoalUpdate, SavingsGoalResponse
from app.services import goal_service

router = APIRouter()

@router.get("/", response_model=List[SavingsGoalResponse])
def list_goals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Returns savings goals with calculated progress and projection."""
    return goal_service.get_user_savings_goals(db, current_user)

@router.post("/", response_model=SavingsGoalResponse, status_code=status.HTTP_201_CREATED)
def create_goal(
    goal_in: SavingsGoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Creates a new savings goal."""
    return goal_service.create_savings_goal(db, current_user, goal_in)

@router.patch("/{goal_id}", response_model=SavingsGoalResponse)
def update_goal(
    goal_id: str,
    goal_in: SavingsGoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Updates a savings goal."""
    updated = goal_service.update_savings_goal(db, current_user, goal_id, goal_in)
    if not updated:
        raise HTTPException(status_code=404, detail="Goal not found")
    return updated

@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_goal(
    goal_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Deletes a savings goal."""
    success = goal_service.delete_savings_goal(db, current_user, goal_id)
    if not success:
        raise HTTPException(status_code=404, detail="Goal not found")
    return None
