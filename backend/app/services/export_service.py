from typing import Dict, Any, List
import io
import csv
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.transaction import Transaction
from app.models.budget import Budget
from app.models.savings_goal import SavingsGoal
from app.models.recurring import RecurringTransaction
from app.models.category import Category

def export_user_data_json(db: Session, user: User) -> Dict[str, Any]:
    """Prepares complete data package for the user in JSON format."""
    txns = db.query(Transaction).filter(Transaction.user_id == user.id).order_by(Transaction.date.desc()).all()
    budgets = db.query(Budget).filter(Budget.user_id == user.id).all()
    goals = db.query(SavingsGoal).filter(SavingsGoal.user_id == user.id).all()
    recurring = db.query(RecurringTransaction).filter(RecurringTransaction.user_id == user.id).all()
    custom_categories = db.query(Category).filter(Category.user_id == user.id).all()

    return {
        "user_profile": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "created_at": user.created_at.isoformat(),
        },
        "preferences": {
            "currency_code": user.preferences.currency_code if user.preferences else "INR",
            "currency_symbol": user.preferences.currency_symbol if user.preferences else "₹",
            "date_format": user.preferences.date_format if user.preferences else "DD/MM/YYYY",
            "theme": user.preferences.theme if user.preferences else "dark",
        },
        "transactions_count": len(txns),
        "transactions": [
            {
                "id": t.id,
                "date": t.date.isoformat(),
                "amount": float(t.amount),
                "type": t.type,
                "description": t.description,
                "category": t.category.name if t.category else "Uncategorized",
                "account": t.account_name,
                "notes": t.notes,
            }
            for t in txns
        ],
        "budgets": [
            {
                "id": b.id,
                "category": b.category.name if b.category else "Unknown",
                "period": f"{b.period_year}-{b.period_month:02d}",
                "amount_limit": float(b.amount_limit),
                "alert_threshold_pct": b.alert_threshold_pct,
            }
            for b in budgets
        ],
        "savings_goals": [
            {
                "id": g.id,
                "name": g.name,
                "target_amount": float(g.target_amount),
                "current_amount": float(g.current_amount),
                "target_date": g.target_date.isoformat(),
                "monthly_contribution": float(g.monthly_contribution),
            }
            for g in goals
        ],
        "recurring_subscriptions": [
            {
                "id": r.id,
                "merchant": r.merchant_name,
                "typical_amount": float(r.typical_amount),
                "frequency": r.frequency,
                "status": r.status,
                "last_date": r.last_date.isoformat(),
            }
            for r in recurring
        ],
        "custom_categories": [
            {"name": c.name, "type": c.type, "color": c.color}
            for c in custom_categories
        ]
    }

def export_transactions_csv(db: Session, user: User) -> str:
    """Exports user transactions as a CSV string."""
    txns = db.query(Transaction).filter(Transaction.user_id == user.id).order_by(Transaction.date.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Description", "Amount", "Type", "Category", "Account", "Notes"])

    for t in txns:
        writer.writerow([
            t.date.isoformat(),
            t.description,
            f"{t.amount:.2f}",
            t.type,
            t.category.name if t.category else "Uncategorized",
            t.account_name,
            t.notes or ""
        ])

    return output.getvalue()

def delete_user_account_cascading(db: Session, user: User) -> bool:
    """Hard-deletes user and all related records via cascade."""
    db.delete(user)
    db.commit()
    return True
