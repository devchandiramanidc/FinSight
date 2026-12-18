from typing import List, Dict, Any, Optional
from datetime import date
import numpy as np
from sqlalchemy.orm import Session, joinedload
from app.models.user import User
from app.models.transaction import Transaction
from app.models.category import Category
from app.schemas.analytics import AnomalyItem

def detect_anomalies(
    db: Session,
    user: User,
    sensitivity: str = "medium"
) -> List[AnomalyItem]:
    """Detects unusual expense transactions using statistical Z-scores and Isolation Forest."""
    txns = db.query(Transaction).options(joinedload(Transaction.category)).filter(
        Transaction.user_id == user.id,
        Transaction.type == "debit"
    ).order_by(Transaction.date.desc()).all()

    if not txns:
        return []

    # Filter out transfers
    expense_txns = [t for t in txns if not t.category or t.category.type != "transfer"]
    if len(expense_txns) < 4:
        return []

    amounts = np.array([float(t.amount) for t in expense_txns])
    mean = np.mean(amounts)
    std = np.std(amounts)

    multiplier_map = {
        "low": 3.0,
        "medium": 2.2,
        "high": 1.7,
    }
    threshold_multiplier = multiplier_map.get(sensitivity, 2.2)
    stat_threshold = mean + (threshold_multiplier * std) if std > 0 else mean * 2.0

    flagged: List[AnomalyItem] = []

    # Category-based average calculation
    cat_amounts: Dict[str, List[float]] = {}
    for t in expense_txns:
        c_name = t.category.name if t.category else "Uncategorized"
        cat_amounts.setdefault(c_name, []).append(float(t.amount))

    cat_means = {c: np.mean(vals) for c, vals in cat_amounts.items()}

    # Isolation Forest check if enough samples
    iso_anomalies = set()
    if len(expense_txns) >= 15:
        try:
            from sklearn.ensemble import IsolationForest
            features = amounts.reshape(-1, 1)
            clf = IsolationForest(contamination=0.05, random_state=42)
            preds = clf.fit_predict(features)
            for idx, p in enumerate(preds):
                if p == -1:
                    iso_anomalies.add(expense_txns[idx].id)
        except Exception:
            pass

    for t in expense_txns:
        amt = float(t.amount)
        cat_name = t.category.name if t.category else "Uncategorized"
        cat_avg = cat_means.get(cat_name, mean)
        z = (amt - mean) / std if std > 0 else 0.0

        reasons = []
        if amt >= stat_threshold and std > 0:
            reasons.append(f"Expense amount is {z:.1f} standard deviations above overall average")
        elif cat_avg > 0 and amt > (cat_avg * 2.5) and amt > 1000:
            reasons.append(f"Amount is {amt/cat_avg:.1f}x higher than your average {cat_name} expense")
        elif t.id in iso_anomalies:
            reasons.append("Flagged by Isolation Forest outlier detection model")

        if reasons:
            flagged.append(AnomalyItem(
                transaction_id=t.id,
                date=t.date,
                description=t.description,
                amount=amt,
                category_name=cat_name,
                reason="; ".join(reasons),
                score=round(max(0.1, z), 2)
            ))

    return flagged
