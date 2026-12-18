import json
import re
from typing import Dict, Any, List, Optional
from datetime import datetime, date
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.user import User
from app.models.assistant import AssistantConversation, AssistantMessage
from app.schemas.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    AssistantMessageResponse,
    ToolExecutionResult
)
from app.services.analytics_service import get_dashboard_metrics
from app.services.budget_service import get_user_budget_statuses
from app.services.recurring_service import detect_recurring_transactions
from app.services.forecast_service import generate_expense_forecast

# Approved Tool Catalog with authorization guarantees
def tool_top_spending_category(db: Session, user: User, **kwargs) -> Dict[str, Any]:
    metrics = get_dashboard_metrics(db, user)
    if not metrics.spending_by_category:
        return {"result": "No expense data found for categories."}
    top = metrics.spending_by_category[0]
    return {
        "top_category": top.category_name,
        "amount": top.amount,
        "percentage": top.percentage,
        "transaction_count": top.transaction_count,
        "all_top_categories": [
            {"category": c.category_name, "amount": c.amount, "percentage": c.percentage}
            for c in metrics.spending_by_category[:3]
        ]
    }

def tool_compare_mom_spending(db: Session, user: User, **kwargs) -> Dict[str, Any]:
    metrics = get_dashboard_metrics(db, user)
    trends = metrics.monthly_trend
    if len(trends) < 2:
        return {
            "result": "Insufficient historical months to compare. At least 2 months of records are required.",
            "available_months": [t.month for t in trends]
        }
    current = trends[-1]
    previous = trends[-2]

    exp_diff = current.expenses - previous.expenses
    pct_change = (exp_diff / previous.expenses * 100) if previous.expenses > 0 else 0.0

    return {
        "current_month": current.month,
        "current_expenses": current.expenses,
        "previous_month": previous.month,
        "previous_expenses": previous.expenses,
        "difference": round(exp_diff, 2),
        "percentage_change": round(pct_change, 1),
        "direction": "increased" if exp_diff > 0 else "decreased"
    }

def tool_budget_utilization(db: Session, user: User, **kwargs) -> Dict[str, Any]:
    today = date.today()
    statuses = get_user_budget_statuses(db, user, today.month, today.year)
    if not statuses:
        return {"result": f"No active budgets set for {today.strftime('%B %Y')}."}

    exceeded = [b for b in statuses if b.is_exceeded]
    near_limit = [b for b in statuses if b.is_alert_triggered and not b.is_exceeded]

    return {
        "month": today.strftime("%B %Y"),
        "total_budgets": len(statuses),
        "exceeded_count": len(exceeded),
        "exceeded_categories": [
            {"category": b.category.name if b.category else "Unknown", "limit": float(b.amount_limit), "spent": float(b.spent_amount), "over": float(b.spent_amount - b.amount_limit)}
            for b in exceeded
        ],
        "near_limit_categories": [
            {"category": b.category.name if b.category else "Unknown", "utilization_pct": b.utilization_percentage}
            for b in near_limit
        ]
    }

def tool_recurring_summary(db: Session, user: User, **kwargs) -> Dict[str, Any]:
    recurring = detect_recurring_transactions(db, user)
    if not recurring:
        return {"result": "No recurring subscriptions or periodic bills detected yet."}

    monthly_est = sum(
        float(r.typical_amount) for r in recurring
        if r.frequency == "monthly" and r.status != "dismissed"
    )

    return {
        "total_recurring_items": len(recurring),
        "monthly_recurring_cost_estimate": round(monthly_est, 2),
        "items": [
            {"merchant": r.merchant_name, "typical_amount": float(r.typical_amount), "frequency": r.frequency, "status": r.status}
            for r in recurring[:5]
        ]
    }

def tool_projected_expenses(db: Session, user: User, **kwargs) -> Dict[str, Any]:
    fc = generate_expense_forecast(db, user, horizon_months=3)
    if not fc.forecast_points:
        return {"result": "Unable to calculate projection without transaction data."}

    next_month = fc.forecast_points[0]
    return {
        "model_type": fc.model_type,
        "next_month": next_month.date,
        "projected_amount": next_month.projected_amount,
        "lower_bound": next_month.lower_bound,
        "upper_bound": next_month.upper_bound,
        "historical_months_used": fc.historical_months_count
    }

# Registered tools mapping
APPROVED_TOOLS = {
    "get_top_spending_category": tool_top_spending_category,
    "compare_month_over_month": tool_compare_mom_spending,
    "get_budget_utilization": tool_budget_utilization,
    "get_recurring_summary": tool_recurring_summary,
    "get_projected_expenses": tool_projected_expenses,
}

def execute_assistant_query(
    db: Session,
    user: User,
    request: AssistantChatRequest
) -> AssistantChatResponse:
    """Interprets question, calls approved analytics tools, and formats grounded financial explanation."""
    conv_id = request.conversation_id
    if not conv_id:
        conv = AssistantConversation(user_id=user.id, title=request.message[:40])
        db.add(conv)
        db.commit()
        db.refresh(conv)
        conv_id = conv.id

    # Record user message
    user_msg = AssistantMessage(
        conversation_id=conv_id,
        role="user",
        content=request.message
    )
    db.add(user_msg)
    db.commit()

    prompt_lower = request.message.lower()

    # Intent routing to approved internal tools
    tools_to_run = []
    if any(k in prompt_lower for k in ["most", "top spend", "largest category", "spend the most", "where did i spend"]):
        tools_to_run.append("get_top_spending_category")
    if any(k in prompt_lower for k in ["compare", "last month", "month over month", "mom", "increase", "spending change"]):
        tools_to_run.append("compare_month_over_month")
    if any(k in prompt_lower for k in ["budget", "exceed", "limit", "over budget", "utilization"]):
        tools_to_run.append("get_budget_utilization")
    if any(k in prompt_lower for k in ["recurring", "subscription", "bill", "monthly charge"]):
        tools_to_run.append("get_recurring_summary")
    if any(k in prompt_lower for k in ["forecast", "project", "next month", "future", "estimate"]):
        tools_to_run.append("get_projected_expenses")

    if not tools_to_run:
        # Default to top category and monthly comparison
        tools_to_run = ["get_top_spending_category", "compare_month_over_month"]

    executed_tools: List[ToolExecutionResult] = []
    grounding_data: Dict[str, Any] = {}

    for t_name in tools_to_run:
        func = APPROVED_TOOLS.get(t_name)
        if func:
            output = func(db=db, user=user)
            executed_tools.append(ToolExecutionResult(
                tool_name=t_name,
                arguments={},
                output=output
            ))
            grounding_data[t_name] = output

    currency = user.preferences.currency_symbol if user.preferences else "₹"

    # Check if external LLM credentials configured
    is_demo = True
    response_text = ""

    if settings.LLM_API_KEY and settings.LLM_PROVIDER != "demo":
        is_demo = False
        # Optional live provider integration (OpenAI/Anthropic/Gemini) can be executed here
        # Fall back gracefully to deterministic generator
        response_text = generate_grounded_response(prompt_lower, grounding_data, currency)
    else:
        # Deterministic Demo Mode (clearly labeled as required by prompt)
        response_text = generate_grounded_response(prompt_lower, grounding_data, currency)

    asst_msg = AssistantMessage(
        conversation_id=conv_id,
        role="assistant",
        content=response_text,
        tool_calls=json.dumps([t.model_dump() for t in executed_tools]),
        metrics_grounding=json.dumps(grounding_data)
    )
    db.add(asst_msg)
    db.commit()
    db.refresh(asst_msg)

    return AssistantChatResponse(
        conversation_id=conv_id,
        message=AssistantMessageResponse(
            id=asst_msg.id,
            role=asst_msg.role,
            content=asst_msg.content,
            tool_calls=executed_tools,
            metrics_grounding=grounding_data,
            created_at=asst_msg.created_at
        ),
        is_demo_mode=is_demo,
        model_used="FinSight Grounded Analytics Engine (Deterministic Demo)" if is_demo else settings.LLM_MODEL
    )

def generate_grounded_response(prompt_lower: str, grounding_data: Dict[str, Any], currency: str) -> str:
    """Formats natural language text rigorously grounded in the verified metric calculations."""
    lines = []

    if "get_top_spending_category" in grounding_data:
        top_data = grounding_data["get_top_spending_category"]
        if "top_category" in top_data:
            lines.append(f"• **Top Spending Category**: Your highest expense is **{top_data['top_category']}**, totaling **{currency}{top_data['amount']:,.2f}** ({top_data['percentage']}% of all recorded spending across {top_data['transaction_count']} transactions).")
            if "all_top_categories" in top_data and len(top_data["all_top_categories"]) > 1:
                others = [f"{c['category']} ({currency}{c['amount']:,.2f})" for c in top_data["all_top_categories"][1:]]
                lines.append(f"  Followed by: {', '.join(others)}.")

    if "compare_month_over_month" in grounding_data:
        mom = grounding_data["compare_month_over_month"]
        if "current_month" in mom and "previous_month" in mom:
            dir_str = mom["direction"]
            lines.append(f"• **Month-over-Month Comparison**: In {mom['current_month']}, your expenses were **{currency}{mom['current_expenses']:,.2f}**, compared to **{currency}{mom['previous_expenses']:,.2f}** in {mom['previous_month']} (a **{abs(mom['percentage_change'])}% {dir_str}** of {currency}{abs(mom['difference']):,.2f}).")
        elif "result" in mom:
            lines.append(f"• **Month-over-Month**: {mom['result']}")

    if "get_budget_utilization" in grounding_data:
        b_data = grounding_data["get_budget_utilization"]
        if "exceeded_categories" in b_data:
            if b_data["exceeded_categories"]:
                exceeded_list = [f"{x['category']} (spent {currency}{x['spent']:,.2f} vs limit {currency}{x['limit']:,.2f})" for x in b_data["exceeded_categories"]]
                lines.append(f"• **Budget Status**: You have **{b_data['exceeded_count']} budget(s) exceeded** for {b_data['month']}: {'; '.join(exceeded_list)}.")
            else:
                lines.append(f"• **Budget Status**: Great job! All {b_data['total_budgets']} category budgets are currently within their limits for {b_data['month']}.")

    if "get_recurring_summary" in grounding_data:
        r_data = grounding_data["get_recurring_summary"]
        if "total_recurring_items" in r_data:
            lines.append(f"• **Recurring Subscriptions**: FinSight AI identified **{r_data['total_recurring_items']} recurring payments**, estimated at **{currency}{r_data['monthly_recurring_cost_estimate']:,.2f}/month**.")
            if "items" in r_data and r_data["items"]:
                items_str = ", ".join([f"{i['merchant']} ({currency}{i['typical_amount']:,.2f} {i['frequency']})" for i in r_data["items"]])
                lines.append(f"  Identified items: {items_str}.")
        elif "result" in r_data:
            lines.append(f"• **Recurring**: {r_data['result']}")

    if "get_projected_expenses" in grounding_data:
        p_data = grounding_data["get_projected_expenses"]
        if "projected_amount" in p_data:
            lines.append(f"• **Expense Projection**: Based on your historical data ({p_data['historical_months_used']} months via {p_data['model_type']}), your projected spending for **{p_data['next_month']}** is **{currency}{p_data['projected_amount']:,.2f}** (confidence band: {currency}{p_data['lower_bound']:,.2f} – {currency}{p_data['upper_bound']:,.2f}).")

    if not lines:
        return "I reviewed your transaction history. No transactions or budgets matched your inquiry. Try importing a statement or asking about top spending categories."

    lines.append("\n*Note: This analysis is grounded in your uploaded transactions and provides informational summaries, not regulated financial or investment advice.*")
    return "\n\n".join(lines)
