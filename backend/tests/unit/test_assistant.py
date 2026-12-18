import pytest
from datetime import date
from decimal import Decimal
from app.models.transaction import Transaction
from app.models.category import Category
from app.schemas.assistant import AssistantChatRequest
from app.services.assistant_service import execute_assistant_query

def test_assistant_deterministic_query(db_session, test_user):
    # Setup test transactions
    db_session.query(Transaction).filter(Transaction.user_id == test_user.id).delete()
    cat = db_session.query(Category).filter(Category.name == "Groceries").first()

    db_session.add(
        Transaction(
            user_id=test_user.id,
            date=date(2026, 8, 1),
            amount=Decimal("8500.00"),
            type="debit",
            description="Blinkit Superstore",
            category_id=cat.id if cat else None,
            content_hash="asst_txn_1"
        )
    )
    db_session.commit()

    req = AssistantChatRequest(message="Where did I spend the most this month?")
    res = execute_assistant_query(db_session, test_user, req)

    assert res.is_demo_mode is True
    assert "Top Spending Category" in res.message.content
    assert res.message.tool_calls is not None
    assert len(res.message.tool_calls) >= 1
    assert res.message.tool_calls[0].tool_name == "get_top_spending_category"
