from typing import List, Optional
from decimal import Decimal
from datetime import date
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import func
from app.models.user import User
from app.models.budget import Budget
from app.models.transaction import Transaction
from app.models.category import Category
from app.schemas.budget import BudgetCreate, BudgetUpdate, BudgetStatusResponse

def get_user_budget_statuses(
    db: Session,
    user: User,
    month: int,
    year: int
) -> List[BudgetStatusResponse]:
    """Calculates real budget utilization and spent amounts for the given month/year."""
    budgets = db.query(Budget).options(joinedload(Budget.category)).filter(
        Budget.user_id == user.id,
        Budget.period_month == month,
        Budget.period_year == year
    ).all()

    # Calculate actual spending per category in that month/year
    # Format dates for interval [YYYY-MM-01, end of month]
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month + 1, 1)

    # Query sum of debit transactions excluding transfers
    spend_query = db.query(
        Transaction.category_id,
        func.sum(Transaction.amount).label("total_spent")
    ).outerjoin(Category, Transaction.category_id == Category.id).filter(
        Transaction.user_id == user.id,
        Transaction.type == "debit",
        Transaction.date >= start_date,
        Transaction.date < end_date,
        (Category.type == None) | (Category.type != "transfer")
    ).group_by(Transaction.category_id).all()

    spent_map = {row[0]: Decimal(str(row[1])) for row in spend_query if row[0] is not None}

    results: List[BudgetStatusResponse] = []
    for b in budgets:
        spent = spent_map.get(b.category_id, Decimal("0.00"))
        limit = b.amount_limit
        remaining = limit - spent
        pct = float((spent / limit) * 100) if limit > 0 else 0.0
        is_exceeded = spent > limit
        is_alert = pct >= b.alert_threshold_pct

        results.append(BudgetStatusResponse(
            id=b.id,
            user_id=b.user_id,
            category_id=b.category_id,
            period_month=b.period_month,
            period_year=b.period_year,
            amount_limit=b.amount_limit,
            alert_threshold_pct=b.alert_threshold_pct,
            created_at=b.created_at,
            category=b.category,
            spent_amount=spent,
            remaining_amount=remaining,
            utilization_percentage=round(pct, 1),
            is_exceeded=is_exceeded,
            is_alert_triggered=is_alert,
        ))

    return results

def create_or_update_budget(db: Session, user: User, data: BudgetCreate) -> Budget:
    """Creates a new category budget or updates existing for that month/year."""
    existing = db.query(Budget).filter(
        Budget.user_id == user.id,
        Budget.category_id == data.category_id,
        Budget.period_month == data.period_month,
        Budget.period_year == data.period_year
    ).first()

    if existing:
        existing.amount_limit = data.amount_limit
        existing.alert_threshold_pct = data.alert_threshold_pct
        db.commit()
        db.refresh(existing)
        return existing

    new_budget = Budget(
        user_id=user.id,
        category_id=data.category_id,
        period_month=data.period_month,
        period_year=data.period_year,
        amount_limit=data.amount_limit,
        alert_threshold_pct=data.alert_threshold_pct
    )
    db.add(new_budget)
    db.commit()
    db.refresh(new_budget)
    return new_budget

def delete_budget(db: Session, user: User, budget_id: str) -> bool:
    """Deletes a budget owned by the user."""
    b = db.query(Budget).filter(Budget.id == budget_id, Budget.user_id == user.id).first()
    if not b:
        return False
    db.delete(b)
    db.commit()
    return True
