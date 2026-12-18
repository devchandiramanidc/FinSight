from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import date
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.insight import InsightResponse
from app.services.analytics_service import get_dashboard_metrics
from app.services.budget_service import get_user_budget_statuses
from app.services.recurring_service import detect_recurring_transactions

router = APIRouter()

@router.get("/", response_model=List[InsightResponse])
def get_insights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Dynamically generates grounded rule-based and analytics insights for the user."""
    insights: List[InsightResponse] = []
    currency = current_user.preferences.currency_symbol if current_user.preferences else "₹"
    now_dt = date.today()

    metrics = get_dashboard_metrics(db, current_user)
    today = date.today()
    budgets = get_user_budget_statuses(db, current_user, today.month, today.year)
    recurring = detect_recurring_transactions(db, current_user)

    # 1. Budget alert insight
    exceeded = [b for b in budgets if b.is_exceeded]
    if exceeded:
        over_names = ", ".join([f"{b.category.name} ({currency}{b.spent_amount - b.amount_limit:,.2f} over)" for b in exceeded])
        insights.append(InsightResponse(
            id=f"budget-alert-{today.month}-{today.year}",
            type="budget_risk",
            title=f"{len(exceeded)} Category Budget(s) Exceeded",
            message=f"You have crossed your set budget limit for {over_names}.",
            severity="critical" if len(exceeded) > 1 else "warning",
            is_dismissed=False,
            created_at=date.today()
        ))

    # 2. Savings rate insight
    if metrics.total_income > 0:
        if metrics.savings_rate >= 20.0:
            insights.append(InsightResponse(
                id="savings-health-high",
                type="savings_opportunity",
                title="Healthy Savings Rate",
                message=f"Your current savings rate is {metrics.savings_rate:.1f}%, surpassing the 20% healthy benchmark rule.",
                severity="info",
                is_dismissed=False,
                created_at=now_dt
            ))
        elif metrics.savings_rate < 10.0 and metrics.net_cash_flow > 0:
            insights.append(InsightResponse(
                id="savings-health-low",
                type="savings_opportunity",
                title="Low Savings Buffer",
                message=f"Your current savings rate is {metrics.savings_rate:.1f}%. Consider reviewing top categories to free up discretionary cash flow.",
                severity="warning",
                is_dismissed=False,
                created_at=now_dt
            ))

    # 3. MoM spending spike insight
    if len(metrics.monthly_trend) >= 2:
        curr_m = metrics.monthly_trend[-1]
        prev_m = metrics.monthly_trend[-2]
        if prev_m.expenses > 0:
            diff_pct = ((curr_m.expenses - prev_m.expenses) / prev_m.expenses) * 100
            if diff_pct > 15.0:
                insights.append(InsightResponse(
                    id="spending-spike-mom",
                    type="spending_spike",
                    title="Spending Influx Detected",
                    message=f"Your expenses increased by {diff_pct:.1f}% ({currency}{curr_m.expenses - prev_m.expenses:,.2f}) compared to {prev_m.month}.",
                    severity="warning",
                    is_dismissed=False,
                    created_at=now_dt
                ))

    # 4. Recurring subscriptions insight
    if recurring:
        active_rec = [r for r in recurring if r.status != "dismissed"]
        monthly_cost = sum(float(r.typical_amount) for r in active_rec if r.frequency == "monthly")
        if monthly_cost > 0:
            insights.append(InsightResponse(
                id="recurring-subscriptions-detected",
                type="recurring_change",
                title=f"{len(active_rec)} Active Subscriptions",
                message=f"FinSight AI detected recurring commitments averaging {currency}{monthly_cost:,.2f} per month.",
                severity="info",
                is_dismissed=False,
                created_at=now_dt
            ))

    # 5. Default welcome insight if empty
    if not insights:
        insights.append(InsightResponse(
            id="welcome-insight",
            type="info",
            title="Welcome to FinSight AI",
            message="Import your bank or card CSV statement to unlock automated categorization, anomaly detection, and cash-flow forecasts.",
            severity="info",
            is_dismissed=False,
            created_at=now_dt
        ))

    return insights
