import pytest
from datetime import date
from decimal import Decimal
from app.models.transaction import Transaction
from app.models.category import Category
from app.services.analytics_service import get_dashboard_metrics

def test_analytics_metrics_calculation(db_session, test_user):
    # Add an income category and expense category
    inc_cat = Category(name="Salary Test", type="income", color="#22c55e", icon="briefcase", is_system=False, user_id=test_user.id)
    exp_cat = Category(name="Food Test", type="expense", color="#f59e0b", icon="utensils", is_system=False, user_id=test_user.id)
    trans_cat = Category(name="Transfer Test", type="transfer", color="#64748b", icon="repeat", is_system=False, user_id=test_user.id)
    db_session.add_all([inc_cat, exp_cat, trans_cat])
    db_session.commit()

    # Clear prior transactions for this user
    db_session.query(Transaction).filter(Transaction.user_id == test_user.id).delete()
    db_session.commit()

    # Add transactions
    t1 = Transaction(
        user_id=test_user.id,
        date=date(2026, 8, 1),
        amount=Decimal("100000.00"),
        type="credit",
        description="Salary August",
        category_id=inc_cat.id,
        content_hash="hash1"
    )
    t2 = Transaction(
        user_id=test_user.id,
        date=date(2026, 8, 5),
        amount=Decimal("20000.00"),
        type="debit",
        description="Food Expense",
        category_id=exp_cat.id,
        content_hash="hash2"
    )
    # Transfer transaction: MUST NOT count towards income or expense
    t3 = Transaction(
        user_id=test_user.id,
        date=date(2026, 8, 10),
        amount=Decimal("50000.00"),
        type="debit",
        description="Transfer to Savings",
        category_id=trans_cat.id,
        content_hash="hash3"
    )
    db_session.add_all([t1, t2, t3])
    db_session.commit()

    metrics = get_dashboard_metrics(db_session, test_user)

    assert metrics.total_income == 100000.00
    assert metrics.total_expenses == 20000.00
    assert metrics.net_cash_flow == 80000.00
    assert metrics.savings_rate == 80.0
    assert len(metrics.spending_by_category) == 1
    assert metrics.spending_by_category[0].category_name == "Food Test"
    assert metrics.spending_by_category[0].amount == 20000.00
    assert metrics.spending_by_category[0].percentage == 100.0
