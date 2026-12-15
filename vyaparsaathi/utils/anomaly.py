"""Anomaly detection using scikit-learn's Isolation Forest."""

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


def detect_daily_anomalies(df: pd.DataFrame, contamination: float = 0.06) -> pd.DataFrame:
    """Flags days whose aggregate revenue/orders/profit/AOV pattern looks
    unusual relative to the rest of the series."""
    daily = df.groupby(df["date"].dt.date).agg(
        revenue=("revenue", "sum"),
        profit=("profit", "sum"),
        orders=("revenue", "count"),
        quantity=("quantity", "sum"),
    ).reset_index()
    daily["date"] = pd.to_datetime(daily["date"])
    daily["aov"] = daily["revenue"] / daily["orders"].replace(0, np.nan)
    daily["aov"] = daily["aov"].fillna(0)
    daily = daily.sort_values("date").reset_index(drop=True)

    if len(daily) < 10:
        daily["anomaly_score"] = 0.0
        daily["is_anomaly"] = False
        return daily

    features = daily[["revenue", "profit", "orders", "aov"]].copy()
    features = (features - features.mean()) / features.std(ddof=0).replace(0, 1)

    model = IsolationForest(
        n_estimators=200, contamination=contamination, random_state=42
    )
    preds = model.fit_predict(features)
    scores = model.score_samples(features)

    daily["is_anomaly"] = preds == -1
    daily["anomaly_score"] = -scores  # higher = more anomalous
    daily["direction"] = np.where(
        daily["revenue"] > daily["revenue"].median(), "Spike", "Drop"
    )
    return daily


def detect_transaction_anomalies(df: pd.DataFrame, contamination: float = 0.02) -> pd.DataFrame:
    """Flags individual line items that look like outliers (unusual
    quantity/price/margin combinations) within their own category."""
    work = df.copy()
    work["anomaly_score"] = 0.0
    work["is_anomaly"] = False

    out_frames = []
    for category, grp in work.groupby("category"):
        if len(grp) < 20:
            out_frames.append(grp)
            continue
        feats = grp[["quantity", "selling_price", "revenue", "profit_margin"]].copy()
        feats = (feats - feats.mean()) / feats.std(ddof=0).replace(0, 1)
        model = IsolationForest(n_estimators=150, contamination=contamination, random_state=42)
        preds = model.fit_predict(feats)
        scores = -model.score_samples(feats)
        grp = grp.copy()
        grp["is_anomaly"] = preds == -1
        grp["anomaly_score"] = scores
        out_frames.append(grp)

    result = pd.concat(out_frames).sort_values("anomaly_score", ascending=False)
    return result
