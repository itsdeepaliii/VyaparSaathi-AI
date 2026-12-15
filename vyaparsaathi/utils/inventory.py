"""
Inventory Intelligence.

The raw schema (date, product, category, quantity, prices, customer,
payment_status) has no stock-on-hand column -- that's normal for a lot of
small MSMEs that don't track live inventory. So instead of pretending we
know current stock, we derive decision-useful signals purely from sales
history:

    - ABC analysis (Pareto classification by revenue contribution)
    - Sales velocity (units/day) per product
    - Dead / slow-moving stock (no recent sales)
    - Reorder suggestions sized from velocity x lead time (+ safety buffer),
      which the store owner can compare against whatever they physically
      have on the shelf.
"""

import pandas as pd
import numpy as np


def abc_analysis(df: pd.DataFrame) -> pd.DataFrame:
    prod = df.groupby("product").agg(revenue=("revenue", "sum")).reset_index()
    prod = prod.sort_values("revenue", ascending=False).reset_index(drop=True)
    total = prod["revenue"].sum()
    prod["cum_pct"] = prod["revenue"].cumsum() / total * 100 if total else 0

    def classify(pct):
        if pct <= 70:
            return "A"
        if pct <= 90:
            return "B"
        return "C"

    prod["abc_class"] = prod["cum_pct"].apply(classify)
    return prod


def sales_velocity(df: pd.DataFrame) -> pd.DataFrame:
    max_date = df["date"].max()
    grouped = df.groupby("product").agg(
        category=("category", "first"),
        total_qty=("quantity", "sum"),
        first_sale=("date", "min"),
        last_sale=("date", "max"),
        revenue=("revenue", "sum"),
    ).reset_index()
    grouped["days_active"] = (grouped["last_sale"] - grouped["first_sale"]).dt.days.clip(lower=1) + 1
    grouped["avg_daily_qty"] = grouped["total_qty"] / grouped["days_active"]
    grouped["days_since_last_sale"] = (max_date - grouped["last_sale"]).dt.days
    return grouped


def dead_stock(df: pd.DataFrame, threshold_days: int = 30) -> pd.DataFrame:
    vel = sales_velocity(df)
    dead = vel[vel["days_since_last_sale"] >= threshold_days].sort_values(
        "days_since_last_sale", ascending=False
    )
    return dead[["product", "category", "last_sale", "days_since_last_sale", "total_qty", "revenue"]]


def reorder_suggestions(df: pd.DataFrame, lead_time_days: int = 7, safety_days: int = 3) -> pd.DataFrame:
    vel = sales_velocity(df)
    abc = abc_analysis(df)[["product", "abc_class"]]
    merged = vel.merge(abc, on="product", how="left")

    merged["suggested_reorder_qty"] = np.ceil(
        merged["avg_daily_qty"] * (lead_time_days + safety_days)
    ).astype(int)

    # Currently selling well but not seen in a while relative to its own velocity -> flag
    def priority(row):
        if row["days_since_last_sale"] <= 3 and row["avg_daily_qty"] > 0:
            if row["abc_class"] == "A":
                return "High"
            if row["abc_class"] == "B":
                return "Medium"
            return "Low"
        if row["days_since_last_sale"] > 21:
            return "Review (slow-moving)"
        return "Low"

    merged["priority"] = merged.apply(priority, axis=1)
    merged = merged.sort_values(
        by=["priority", "avg_daily_qty"], ascending=[True, False]
    )
    cols = ["product", "category", "abc_class", "avg_daily_qty", "days_since_last_sale",
            "suggested_reorder_qty", "priority"]
    return merged[cols]
