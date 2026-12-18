import pytest
from datetime import date
from decimal import Decimal
from app.models.transaction import Transaction
from app.services.anomaly_service import detect_anomalies

def test_anomaly_detection_zscore(db_session, test_user):
    # Clear prior transactions
    db_session.query(Transaction).filter(Transaction.user_id == test_user.id).delete()
    db_session.commit()

    # Normal expenses around 500-1500
    normal_txns = [
        Transaction(user_id=test_user.id, date=date(2026, 8, i), amount=Decimal("1000.00"), type="debit", description="Daily Store", content_hash=f"anom_norm_{i}")
        for i in range(1, 10)
    ]
    # Outlier spike of 50,000
    spike_txn = Transaction(
        user_id=test_user.id,
        date=date(2026, 8, 15),
        amount=Decimal("50000.00"),
        type="debit",
        description="Luxury Electronics",
        content_hash="anom_spike_1"
    )

    db_session.add_all(normal_txns + [spike_txn])
    db_session.commit()

    anomalies = detect_anomalies(db_session, test_user, sensitivity="medium")
    assert len(anomalies) >= 1
    flagged = next((a for a in anomalies if a.transaction_id == spike_txn.id), None)
    assert flagged is not None
    assert flagged.amount == 50000.00
    assert "standard deviations" in flagged.reason or "higher" in flagged.reason
