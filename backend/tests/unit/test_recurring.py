import pytest
from datetime import date
from decimal import Decimal
from app.models.transaction import Transaction
from app.services.recurring_service import detect_recurring_transactions

def test_recurring_detection_monthly(db_session, test_user):
    # Clear prior transactions
    db_session.query(Transaction).filter(Transaction.user_id == test_user.id).delete()
    db_session.commit()

    # Add monthly Netflix transactions
    txns = [
        Transaction(user_id=test_user.id, date=date(2026, 6, 5), amount=Decimal("499.00"), type="debit", description="Netflix.com", content_hash="rec1"),
        Transaction(user_id=test_user.id, date=date(2026, 7, 5), amount=Decimal("499.00"), type="debit", description="Netflix.com", content_hash="rec2"),
        Transaction(user_id=test_user.id, date=date(2026, 8, 5), amount=Decimal("499.00"), type="debit", description="Netflix.com", content_hash="rec3"),
    ]
    db_session.add_all(txns)
    db_session.commit()

    recurring = detect_recurring_transactions(db_session, test_user)
    assert len(recurring) >= 1
    netflix_item = next((r for r in recurring if "netflix" in r.merchant_name.lower()), None)
    assert netflix_item is not None
    assert netflix_item.frequency == "monthly"
    assert float(netflix_item.typical_amount) == 499.00
    assert float(netflix_item.confidence_score) >= 0.85
