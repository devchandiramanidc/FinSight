from pydantic import BaseModel
from typing import List, Optional
from decimal import Decimal
from datetime import date

class CategorySpending(BaseModel):
    category_id: Optional[str]
    category_name: str
    category_color: str
    amount: float
    percentage: float
    transaction_count: int

class MonthlyTrendPoint(BaseModel):
    month: str  # YYYY-MM
    income: float
    expenses: float
    net_savings: float
    savings_rate: float

class MerchantSpending(BaseModel):
    merchant_name: str
    total_amount: float
    transaction_count: int
    category_name: Optional[str] = None

class AnomalyItem(BaseModel):
    transaction_id: str
    date: date
    description: str
    amount: float
    category_name: Optional[str]
    reason: str
    score: float

class DashboardMetrics(BaseModel):
    total_income: float
    total_expenses: float
    net_cash_flow: float
    savings_rate: float
    currency_symbol: str = "₹"
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    transaction_count: int
    spending_by_category: List[CategorySpending]
    monthly_trend: List[MonthlyTrendPoint]
    top_merchants: List[MerchantSpending]
    unusual_transactions: List[AnomalyItem]
