import statistics
from typing import List, Dict, Any, Optional
from datetime import date
from decimal import Decimal
from collections import defaultdict
from sqlalchemy.orm import Session, joinedload
from app.models.user import User
from app.models.transaction import Transaction
from app.models.recurring import RecurringTransaction
from app.schemas.recurring import RecurringResponse

def detect_recurring_transactions(db: Session, user: User) -> List[RecurringTransaction]:
    """Analyzes user debit transactions over time to identify recurring bills/subscriptions."""
    # Fetch all debit transactions
    txns = db.query(Transaction).filter(
        Transaction.user_id == user.id,
        Transaction.type == "debit"
    ).order_by(Transaction.date.asc()).all()

    # Group by cleaned merchant description
    merchant_groups: Dict[str, List[Transaction]] = defaultdict(list)
    for t in txns:
        # Simplify merchant name (e.g. "Netflix.com - #4312" -> "netflix")
        raw = t.description.lower().strip()
        parts = raw.split("-")[0].split("#")[0].strip()
        merchant_groups[parts].append(t)

    existing_items = {
        r.merchant_name.lower(): r
        for r in db.query(RecurringTransaction).filter(RecurringTransaction.user_id == user.id).all()
    }

    discovered: List[RecurringTransaction] = []

    for merchant, t_list in merchant_groups.items():
        if len(t_list) < 2:
            continue

        # Check intervals between consecutive transactions in days
        intervals = []
        amounts = [float(t.amount) for t in t_list]
        for i in range(1, len(t_list)):
            diff = (t_list[i].date - t_list[i-1].date).days
            if diff > 0:
                intervals.append(diff)

        if not intervals:
            continue

        median_interval = statistics.median(intervals)
        avg_amount = statistics.mean(amounts)
        amount_std = statistics.stdev(amounts) if len(amounts) > 1 else 0.0

        # Classify frequency
        frequency = None
        confidence = 0.0

        if 5 <= median_interval <= 9:
            frequency = "weekly"
            confidence = 0.85
        elif 12 <= median_interval <= 17:
            frequency = "biweekly"
            confidence = 0.80
        elif 26 <= median_interval <= 35:
            frequency = "monthly"
            confidence = 0.90
        elif 80 <= median_interval <= 100:
            frequency = "quarterly"
            confidence = 0.75
        elif 340 <= median_interval <= 390:
            frequency = "yearly"
            confidence = 0.70

        if frequency:
            # Boost or penalize confidence based on amount consistency
            amount_cv = (amount_std / avg_amount) if avg_amount > 0 else 1.0
            if amount_cv < 0.05:  # almost identical amounts (e.g. Netflix 499)
                confidence = min(0.99, confidence + 0.08)
            elif amount_cv > 0.30:  # variable amounts (e.g. utility bills)
                confidence = max(0.50, confidence - 0.15)

            last_txn = t_list[-1]
            display_name = last_txn.description

            if merchant in existing_items:
                item = existing_items[merchant]
                item.typical_amount = Decimal(str(round(avg_amount, 2)))
                item.frequency = frequency
                item.last_date = last_txn.date
                item.confidence_score = Decimal(str(round(confidence, 3)))
                discovered.append(item)
            else:
                new_item = RecurringTransaction(
                    user_id=user.id,
                    merchant_name=display_name,
                    typical_amount=Decimal(str(round(avg_amount, 2))),
                    frequency=frequency,
                    last_date=last_txn.date,
                    confidence_score=Decimal(str(round(confidence, 3))),
                    status="detected",
                    category_id=last_txn.category_id
                )
                db.add(new_item)
                discovered.append(new_item)

    db.commit()
    return db.query(RecurringTransaction).options(joinedload(RecurringTransaction.category)).filter(
        RecurringTransaction.user_id == user.id
    ).all()

def update_recurring_status(db: Session, user: User, recurring_id: str, status: str, category_id: Optional[str] = None) -> Optional[RecurringTransaction]:
    item = db.query(RecurringTransaction).filter(RecurringTransaction.id == recurring_id, RecurringTransaction.user_id == user.id).first()
    if not item:
        return None
    item.status = status
    if category_id:
        item.category_id = category_id
    db.commit()
    db.refresh(item)
    return item
