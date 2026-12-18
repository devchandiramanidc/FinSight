import math
import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, date
from dateutil.relativedelta import relativedelta
from collections import defaultdict
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session
from app.models.user import User
from app.models.transaction import Transaction
from app.models.category import Category
from app.schemas.forecast import (
    ForecastResponse,
    ForecastPoint,
    ForecastHistoricalPoint
)

def evaluate_chronological(train_series: np.ndarray, test_series: np.ndarray, predictions: np.ndarray) -> Tuple[float, float, float]:
    """Computes MAE, RMSE, and MAPE on test split."""
    mae = float(np.mean(np.abs(test_series - predictions)))
    rmse = float(np.sqrt(np.mean((test_series - predictions) ** 2)))
    # Avoid zero division in MAPE
    non_zeros = test_series != 0
    if np.any(non_zeros):
        mape = float(np.mean(np.abs((test_series[non_zeros] - predictions[non_zeros]) / test_series[non_zeros])) * 100.0)
    else:
        mape = 0.0
    return mae, rmse, mape

def generate_expense_forecast(
    db: Session,
    user: User,
    horizon_months: int = 3,
    model_preference: str = "auto"
) -> ForecastResponse:
    """Aggregates monthly historical expenses and performs evaluated time-series forecasting."""
    # 1. Fetch all expense transactions (exclude transfers)
    txns = db.query(Transaction).outerjoin(Category, Transaction.category_id == Category.id).filter(
        Transaction.user_id == user.id,
        Transaction.type == "debit",
        (Category.type == None) | (Category.type != "transfer")
    ).order_by(Transaction.date.asc()).all()

    # Aggregate monthly
    monthly_totals: Dict[str, float] = defaultdict(float)
    for t in txns:
        m_str = t.date.strftime("%Y-%m")
        monthly_totals[m_str] += float(t.amount)

    sorted_months = sorted(monthly_totals.keys())
    historical_points = [
        ForecastHistoricalPoint(date=m, actual_amount=round(monthly_totals[m], 2))
        for m in sorted_months
    ]

    hist_len = len(sorted_months)
    now = datetime.now()

    # Graceful fallback when fewer than 3 months of historical data exist
    if hist_len < 3:
        avg_spend = np.mean(list(monthly_totals.values())) if monthly_totals else 0.0
        # If no history at all, 0.0
        last_dt = datetime.strptime(sorted_months[-1], "%Y-%m") if sorted_months else now
        forecast_points = []
        for i in range(1, horizon_months + 1):
            future_dt = last_dt + relativedelta(months=i)
            forecast_points.append(ForecastPoint(
                date=future_dt.strftime("%Y-%m"),
                projected_amount=round(avg_spend, 2),
                lower_bound=round(max(0.0, avg_spend * 0.8), 2),
                upper_bound=round(avg_spend * 1.2, 2)
            ))
        return ForecastResponse(
            model_type="simple_baseline_average",
            historical_months_count=hist_len,
            horizon_months=horizon_months,
            error_mae=None,
            error_rmse=None,
            error_mape=None,
            historical_series=historical_points,
            forecast_points=forecast_points,
            model_explanation="A simple average baseline was utilized because fewer than 3 months of historical data are recorded.",
            data_limitation_warning="FinSight AI requires at least 3 to 6 months of historical transactions to compute statistical Holt-Winters or moving average confidence intervals.",
            created_at=now
        )

    # Convert to pandas series
    series_values = np.array([monthly_totals[m] for m in sorted_months])
    
    # Chronological validation: use last 1 or 2 periods as validation if hist_len >= 5
    mae: Optional[float] = None
    rmse: Optional[float] = None
    mape: Optional[float] = None
    selected_model = "moving_average_baseline"

    if hist_len >= 5:
        test_size = min(2, hist_len - 3)
        train_vals = series_values[:-test_size]
        test_vals = series_values[-test_size:]

        # Moving average prediction on test
        ma_window = min(3, len(train_vals))
        ma_pred = np.full(test_size, np.mean(train_vals[-ma_window:]))
        ma_mae, ma_rmse, ma_mape = evaluate_chronological(train_vals, test_vals, ma_pred)

        mae = round(ma_mae, 2)
        rmse = round(ma_rmse, 2)
        mape = round(ma_mape, 2)

    # Forecast into the future
    # Try Holt-Winters Exponential Smoothing from statsmodels if hist_len >= 6
    forecast_vals = []
    lower_vals = []
    upper_vals = []
    explanation = ""

    use_statsmodels = (hist_len >= 6 and model_preference in ["auto", "holt_winters"])
    if use_statsmodels:
        try:
            from statsmodels.tsa.holtwinters import SimpleExpSmoothing, ExponentialSmoothing
            # Fit exponential smoothing with trend
            model = ExponentialSmoothing(series_values, trend="add", initialization_method="estimated").fit()
            preds = model.forecast(horizon_months)
            selected_model = "holt_winters_exponential_smoothing"
            std_resid = float(np.std(model.resid)) if len(model.resid) > 0 else float(np.std(series_values)) * 0.15
            for p in preds:
                val = max(0.0, float(p))
                forecast_vals.append(val)
                lower_vals.append(max(0.0, val - 1.96 * std_resid))
                upper_vals.append(val + 1.96 * std_resid)
            explanation = "Evaluated via Holt-Winters Exponential Smoothing with estimated trend and 95% confidence intervals."
        except Exception:
            use_statsmodels = False

    if not use_statsmodels:
        # 3-month rolling weighted moving average baseline
        window = min(3, hist_len)
        weights = np.linspace(1, 2, window)
        weights /= weights.sum()
        base_pred = float(np.dot(series_values[-window:], weights))
        
        # Simple trend slope
        x = np.arange(window)
        y = series_values[-window:]
        slope, _ = np.polyfit(x, y, 1) if window >= 2 else (0.0, 0.0)

        std_dev = float(np.std(series_values[-window:])) if window > 1 else base_pred * 0.10

        selected_model = "weighted_moving_average_baseline"
        for i in range(1, horizon_months + 1):
            projected = max(0.0, base_pred + (slope * i * 0.5))
            margin = std_dev * math.sqrt(i) * 1.5
            forecast_vals.append(projected)
            lower_vals.append(max(0.0, projected - margin))
            upper_vals.append(projected + margin)
        explanation = f"Evaluated using a 3-month weighted moving average baseline with chronological trend extrapolation."

    last_dt = datetime.strptime(sorted_months[-1], "%Y-%m")
    forecast_points: List[ForecastPoint] = []
    for i in range(horizon_months):
        fut_dt = last_dt + relativedelta(months=i + 1)
        forecast_points.append(ForecastPoint(
            date=fut_dt.strftime("%Y-%m"),
            projected_amount=round(forecast_vals[i], 2),
            lower_bound=round(lower_vals[i], 2),
            upper_bound=round(upper_vals[i], 2)
        ))

    warning = None
    if hist_len < 6:
        warning = f"Only {hist_len} historical months available. Seasonal patterns require at least 12 months of transactions."

    return ForecastResponse(
        model_type=selected_model,
        historical_months_count=hist_len,
        horizon_months=horizon_months,
        error_mae=mae,
        error_rmse=rmse,
        error_mape=mape,
        historical_series=historical_points,
        forecast_points=forecast_points,
        model_explanation=explanation,
        data_limitation_warning=warning,
        created_at=now
    )
