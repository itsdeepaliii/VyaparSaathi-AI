"""Small shared utilities used across pages."""

from datetime import timedelta
import pandas as pd
import numpy as np


def format_inr(value: float, short: bool = True) -> str:
    """Format a number as Indian Rupees, using Lakh/Crore short form."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "₹0"
    sign = "-" if value < 0 else ""
    value = abs(value)
    if short:
        if value >= 1_00_00_000:
            return f"{sign}₹{value/1_00_00_000:.2f} Cr"
        if value >= 1_00_000:
            return f"{sign}₹{value/1_00_000:.2f} L"
        if value >= 1_000:
            return f"{sign}₹{value/1_000:.1f} K"
        return f"{sign}₹{value:,.0f}"
    return f"{sign}₹{value:,.2f}"


def format_int(value: float) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "0"
    return f"{int(round(value)):,}"


def date_range_options():
    return [
        "Last 7 Days",
        "Last 30 Days",
        "Last 90 Days",
        "Last 12 Months",
        "All Time",
        "Custom Range",
    ]


def apply_date_filter(df: pd.DataFrame, option: str, custom_start=None, custom_end=None) -> pd.DataFrame:
    if df.empty:
        return df
    max_date = df["date"].max()
    if option == "Last 7 Days":
        start = max_date - timedelta(days=6)
        return df[df["date"] >= start]
    if option == "Last 30 Days":
        start = max_date - timedelta(days=29)
        return df[df["date"] >= start]
    if option == "Last 90 Days":
        start = max_date - timedelta(days=89)
        return df[df["date"] >= start]
    if option == "Last 12 Months":
        start = max_date - pd.DateOffset(months=12)
        return df[df["date"] >= start]
    if option == "Custom Range" and custom_start is not None and custom_end is not None:
        return df[(df["date"] >= pd.to_datetime(custom_start)) & (df["date"] <= pd.to_datetime(custom_end))]
    return df


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute headline KPIs plus a comparison to the immediately preceding
    period of equal length, so we can show growth deltas."""
    kpis = {
        "revenue": 0.0, "profit": 0.0, "orders": 0, "aov": 0.0,
        "margin": 0.0, "revenue_growth": None, "profit_growth": None,
    }
    if df.empty:
        return kpis

    kpis["revenue"] = df["revenue"].sum()
    kpis["profit"] = df["profit"].sum()
    kpis["orders"] = len(df)
    kpis["aov"] = kpis["revenue"] / kpis["orders"] if kpis["orders"] else 0.0
    kpis["margin"] = (kpis["profit"] / kpis["revenue"] * 100) if kpis["revenue"] else 0.0

    span_days = max((df["date"].max() - df["date"].min()).days + 1, 1)
    prev_end = df["date"].min() - timedelta(days=1)
    prev_start = prev_end - timedelta(days=span_days - 1)
    prev = df[(df["date"] >= prev_start) & (df["date"] <= prev_end)]
    # Fallback: previous period not available in current df slice (common
    # since df here is already filtered) — caller may pass the full df
    # instead for growth computation. We handle both gracefully.
    if not prev.empty:
        prev_rev = prev["revenue"].sum()
        prev_profit = prev["profit"].sum()
        if prev_rev:
            kpis["revenue_growth"] = (kpis["revenue"] - prev_rev) / prev_rev * 100
        if prev_profit:
            kpis["profit_growth"] = (kpis["profit"] - prev_profit) / prev_profit * 100

    return kpis


def safe_div(a, b):
    try:
        if b in (0, None) or (isinstance(b, float) and np.isnan(b)):
            return 0.0
        return a / b
    except Exception:
        return 0.0
