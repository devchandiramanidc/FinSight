import math
from typing import List, Optional
from decimal import Decimal
from datetime import date
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.savings_goal import SavingsGoal
from app.schemas.savings_goal import SavingsGoalCreate, SavingsGoalUpdate, SavingsGoalResponse

def compute_goal_metrics(goal: SavingsGoal) -> SavingsGoalResponse:
    target = goal.target_amount
    current = goal.current_amount
    remaining = max(Decimal("0.00"), target - current)
    pct = float((current / target) * 100) if target > 0 else 0.0

    # Project months to completion based on monthly contribution
    projected_months = None
    is_on_track = True

    today = date.today()
    months_left = max(1, (goal.target_date.year - today.year) * 12 + (goal.target_date.month - today.month))

    if goal.monthly_contribution > 0:
        months_needed = math.ceil(float(remaining / goal.monthly_contribution))
        projected_months = months_needed
        if months_needed > months_left:
            is_on_track = False

    return SavingsGoalResponse(
        id=goal.id,
        user_id=goal.user_id,
        name=goal.name,
        target_amount=goal.target_amount,
        current_amount=goal.current_amount,
        target_date=goal.target_date,
        monthly_contribution=goal.monthly_contribution,
        category_id=goal.category_id,
        notes=goal.notes,
        created_at=goal.created_at,
        updated_at=goal.updated_at,
        progress_percentage=round(min(100.0, pct), 1),
        remaining_amount=remaining,
        projected_months_to_completion=projected_months,
        is_on_track=is_on_track,
    )

def get_user_savings_goals(db: Session, user: User) -> List[SavingsGoalResponse]:
    goals = db.query(SavingsGoal).filter(SavingsGoal.user_id == user.id).order_by(SavingsGoal.target_date.asc()).all()
    return [compute_goal_metrics(g) for g in goals]

def create_savings_goal(db: Session, user: User, data: SavingsGoalCreate) -> SavingsGoalResponse:
    goal = SavingsGoal(
        user_id=user.id,
        name=data.name,
        target_amount=data.target_amount,
        current_amount=data.current_amount,
        target_date=data.target_date,
        monthly_contribution=data.monthly_contribution,
        category_id=data.category_id,
        notes=data.notes,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return compute_goal_metrics(goal)

def update_savings_goal(db: Session, user: User, goal_id: str, data: SavingsGoalUpdate) -> Optional[SavingsGoalResponse]:
    goal = db.query(SavingsGoal).filter(SavingsGoal.id == goal_id, SavingsGoal.user_id == user.id).first()
    if not goal:
        return None
    for field, val in data.model_dump(exclude_unset=True).items():
        setattr(goal, field, val)
    db.commit()
    db.refresh(goal)
    return compute_goal_metrics(goal)

def delete_savings_goal(db: Session, user: User, goal_id: str) -> bool:
    goal = db.query(SavingsGoal).filter(SavingsGoal.id == goal_id, SavingsGoal.user_id == user.id).first()
    if not goal:
        return False
    db.delete(goal)
    db.commit()
    return True
