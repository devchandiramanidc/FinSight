import pytest
from datetime import date
from decimal import Decimal
from app.services.csv_service import (
    parse_currency_amount,
    parse_date_value,
    auto_detect_columns,
    compute_content_hash,
    infer_category_from_description
)

def test_parse_currency_amount():
    assert parse_currency_amount("1500.50") == Decimal("1500.50")
    assert parse_currency_amount("₹ 12,450.00") == Decimal("12450.00")
    assert parse_currency_amount("-450.25") == Decimal("-450.25")
    assert parse_currency_amount("(350.00)") == Decimal("-350.00")
    assert parse_currency_amount("invalid") is None
    assert parse_currency_amount("") is None
    assert parse_currency_amount(None) is None

def test_parse_date_value():
    d1, err1 = parse_date_value("2026-05-14")
    assert err1 is None
    assert d1 == date(2026, 5, 14)

    d2, err2 = parse_date_value("14/05/2026")
    assert err2 is None
    assert d2 == date(2026, 5, 14)

    d3, err3 = parse_date_value("14-05-2026")
    assert err3 is None
    assert d3 == date(2026, 5, 14)

    d_bad, err_bad = parse_date_value("not_a_date")
    assert d_bad is None
    assert "Unrecognized" in err_bad

def test_auto_detect_columns():
    headers = ["Transaction Date", "Narration", "Withdrawal (Dr)", "Deposit (Cr)", "Balance"]
    mapping = auto_detect_columns(headers)
    assert mapping.date_col == "Transaction Date"
    assert mapping.description_col == "Narration"
    assert mapping.debit_col == "Withdrawal (Dr)"
    assert mapping.credit_col == "Deposit (Cr)"

def test_content_hash_deterministic():
    h1 = compute_content_hash("u1", date(2026, 6, 1), Decimal("500.00"), "debit", "Swiggy Order")
    h2 = compute_content_hash("u1", date(2026, 6, 1), Decimal("500.00"), "debit", "swiggy order")
    assert h1 == h2

    # Different amount should produce different hash
    h3 = compute_content_hash("u1", date(2026, 6, 1), Decimal("501.00"), "debit", "Swiggy Order")
    assert h1 != h3

def test_infer_category():
    assert infer_category_from_description("Swiggy Gourmet") == "Dining & Restaurants"
    assert infer_category_from_description("Blinkit Commerce") == "Groceries"
    assert infer_category_from_description("Netflix Subscription") == "Entertainment & Leisure"
    assert infer_category_from_description("Bescom Electricity") == "Utilities & Bills"
    assert infer_category_from_description("Indian Oil Petrol") == "Transportation & Fuel"
    assert infer_category_from_description("Unknown merchant xyz") == "Miscellaneous"
