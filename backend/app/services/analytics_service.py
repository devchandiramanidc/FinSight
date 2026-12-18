from typing import Optional, List, Dict, Any
from datetime import date
from collections import defaultdict
from sqlalchemy.orm import Session, joinedload
from app.models.user import User
from app.models.transaction import Transaction
from app.models.category import Category
from app.schemas.analytics import (
    DashboardMetrics,
    CategorySpending,
    MonthlyTrendPoint,
    MerchantSpending,
    AnomalyItem
)

def get_dashboard_metrics(
    db: Session,
    user: User,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    currency_symbol: str = "₹"
) -> DashboardMetrics:
    """Calculates all key financial metrics, breakdowns, trends, and anomalies from real transactions."""
    query = db.query(Transaction).options(joinedload(Transaction.category)).filter(Transaction.user_id == user.id)

    if start_date:
        query = query.filter(Transaction.date >= start_date)
    if end_date:
        query = query.filter(Transaction.date <= end_date)

    txns = query.order_by(Transaction.date.asc()).all()

    total_income = 0.0
    total_expenses = 0.0
    category_totals: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"amount": 0.0, "count": 0, "name": "Uncategorized", "color": "#64748b", "id": None})
    monthly_data: Dict[str, Dict[str, float]] = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})
    merchant_data: Dict[str, Dict[str, Any]] = defaultdict(lambda: {"amount": 0.0, "count": 0, "category": None})

    expense_amounts: List[float] = []

    for t in txns:
        amt = float(t.amount)
        cat_type = t.category.type if t.category else ("income" if t.type == "credit" else "expense")
        month_key = t.date.strftime("%Y-%m")

        # Exclude transfers from income & expense totals to prevent double-counting
        if cat_type == "transfer":
            continue

        if t.type == "credit" or cat_type == "income":
            total_income += amt
            monthly_data[month_key]["income"] += amt
        else:
            total_expenses += amt
            monthly_data[month_key]["expenses"] += amt
            expense_amounts.append(amt)

            # Category breakdown (expenses only)
            cat_id = t.category_id or "uncategorized"
            cat_name = t.category.name if t.category else "Uncategorized"
            cat_color = t.category.color if t.category else "#64748b"
            category_totals[cat_id]["amount"] += amt
            category_totals[cat_id]["count"] += 1
            category_totals[cat_id]["name"] = cat_name
            category_totals[cat_id]["color"] = cat_color
            category_totals[cat_id]["id"] = t.category_id

            # Merchant breakdown
            merchant = t.description.strip()
            merchant_data[merchant]["amount"] += amt
            merchant_data[merchant]["count"] += 1
            merchant_data[merchant]["category"] = cat_name

    net_cash_flow = total_income - total_expenses
    savings_rate = 0.0
    if total_income > 0:
        savings_rate = max(0.0, ((total_income - total_expenses) / total_income) * 100)

    # Format category spending
    spending_by_category: List[CategorySpending] = []
    for cat_id, data in category_totals.items():
        pct = (data["amount"] / total_expenses * 100) if total_expenses > 0 else 0.0
        spending_by_category.append(CategorySpending(
            category_id=data["id"],
            category_name=data["name"],
            category_color=data["color"],
            amount=round(data["amount"], 2),
            percentage=round(pct, 1),
            transaction_count=data["count"]
        ))
    spending_by_category.sort(key=lambda x: x.amount, reverse=True)

    # Format monthly trends
    monthly_trend: List[MonthlyTrendPoint] = []
    for month_key in sorted(monthly_data.keys()):
        inc = monthly_data[month_key]["income"]
        exp = monthly_data[month_key]["expenses"]
        net = inc - exp
        sr = ((inc - exp) / inc * 100) if inc > 0 else 0.0
        monthly_trend.append(MonthlyTrendPoint(
            month=month_key,
            income=round(inc, 2),
            expenses=round(exp, 2),
            net_savings=round(net, 2),
            savings_rate=round(max(0.0, sr), 1)
        ))

    # Top merchants
    top_merchants: List[MerchantSpending] = []
    for merchant_name, mdata in merchant_data.items():
        top_merchants.append(MerchantSpending(
            merchant_name=merchant_name,
            total_amount=round(mdata["amount"], 2),
            transaction_count=mdata["count"],
            category_name=mdata["category"]
        ))
    top_merchants.sort(key=lambda x: x.total_amount, reverse=True)
    top_merchants = top_merchants[:10]

    # Quick statistical anomalies
    unusual_transactions: List[AnomalyItem] = []
    if len(expense_amounts) >= 5:
        import numpy as np
        mean_exp = float(np.mean(expense_amounts))
        std_exp = float(np.std(expense_amounts))
        threshold = mean_exp + (2.5 * std_exp)

        for t in txns:
            amt = float(t.amount)
            if t.type == "debit" and (not t.category or t.category.type != "transfer") and amt > threshold:
                z_score = (amt - mean_exp) / std_exp if std_exp > 0 else 0.0
                unusual_transactions.append(AnomalyItem(
                    transaction_id=t.id,
                    date=t.date,
                    description=t.description,
                    amount=amt,
                    category_name=t.category.name if t.category else "Uncategorized",
                    reason=f"Significantly higher than average (Z-score: {z_score:.1f}σ)",
                    score=round(z_score, 2)
                ))

    return DashboardMetrics(
        total_income=round(total_income, 2),
        total_expenses=round(total_expenses, 2),
        net_cash_flow=round(net_cash_flow, 2),
        savings_rate=round(savings_rate, 1),
        currency_symbol=currency_symbol,
        period_start=start_date,
        period_end=end_date,
        transaction_count=len(txns),
        spending_by_category=spending_by_category,
        monthly_trend=monthly_trend,
        top_merchants=top_merchants,
        unusual_transactions=unusual_transactions[:5],
    )
