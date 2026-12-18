from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth,
    transactions,
    categories,
    imports,
    analytics,
    budgets,
    goals,
    recurring,
    forecast,
    insights,
    assistant,
    settings
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(transactions.router, prefix="/transactions", tags=["Transactions"])
api_router.include_router(categories.router, prefix="/categories", tags=["Categories"])
api_router.include_router(imports.router, prefix="/imports", tags=["Imports"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["Analytics"])
api_router.include_router(budgets.router, prefix="/budgets", tags=["Budgets"])
api_router.include_router(goals.router, prefix="/goals", tags=["Savings Goals"])
api_router.include_router(recurring.router, prefix="/recurring", tags=["Recurring Transactions"])
api_router.include_router(forecast.router, prefix="/forecast", tags=["Forecasting"])
api_router.include_router(insights.router, prefix="/insights", tags=["Insights"])
api_router.include_router(assistant.router, prefix="/assistant", tags=["AI Assistant"])
api_router.include_router(settings.router, prefix="/settings", tags=["Settings & Data"])
