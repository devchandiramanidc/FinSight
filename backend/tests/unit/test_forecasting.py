import pytest
import numpy as np
from datetime import date
from decimal import Decimal
from app.models.transaction import Transaction
from app.services.forecast_service import evaluate_chronological, generate_expense_forecast

def test_evaluate_chronological():
    train = np.array([100.0, 110.0, 105.0])
    test = np.array([115.0, 120.0])
    preds = np.array([110.0, 115.0])

    mae, rmse, mape = evaluate_chronological(train, test, preds)
    assert mae == 5.0
    assert rmse == 5.0
    assert round(mape, 1) == 4.3

def test_forecast_insufficient_history(db_session, test_user):
    # Only 1 month of transactions
    db_session.query(Transaction).filter(Transaction.user_id == test_user.id).delete()
    db_session.add(
        Transaction(user_id=test_user.id, date=date(2026, 8, 1), amount=Decimal("15000.00"), type="debit", description="Groceries", content_hash="fc1")
    )
    db_session.commit()

    fc = generate_expense_forecast(db_session, test_user, horizon_months=3)
    assert fc.model_type == "simple_baseline_average"
    assert fc.historical_months_count == 1
    assert len(fc.forecast_points) == 3
    assert fc.data_limitation_warning is not None
