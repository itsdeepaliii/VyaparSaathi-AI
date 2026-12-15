import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.styling import section_title, INDIGO, RED, GREEN
from utils.helpers import format_inr, format_int
from utils.anomaly import detect_daily_anomalies, detect_transaction_anomalies


def render(df: pd.DataFrame):
    st.title("Anomaly Detection")
    st.caption("Isolation Forest flags days and transactions that don't fit the usual pattern.")

    tab_daily, tab_txn = st.tabs(["Daily Trend Anomalies", "Transaction-Level Outliers"])

    with tab_daily:
        sensitivity = st.slider(
            "Sensitivity (share of days flagged as anomalous)", 0.02, 0.20, 0.06, 0.01,
            help="Higher sensitivity flags more days as anomalies.",
        )
        daily = detect_daily_anomalies(df, contamination=sensitivity)

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=daily["date"], y=daily["revenue"], mode="lines", name="Revenue",
                                  line=dict(color=INDIGO)))
        anomalies = daily[daily["is_anomaly"]]
        fig.add_trace(go.Scatter(
            x=anomalies["date"], y=anomalies["revenue"], mode="markers", name="Anomaly",
            marker=dict(color=RED, size=11, symbol="x"),
        ))
        fig.update_layout(title="Daily Revenue with Flagged Anomalies", height=420,
                           margin=dict(t=50, l=10, r=10, b=10))
        st.plotly_chart(fig, width='stretch')

        c1, c2, c3 = st.columns(3)
        c1.metric("Days Analyzed", format_int(len(daily)))
        c2.metric("Anomalous Days", format_int(len(anomalies)))
        c3.metric("Spikes vs Drops", f"{(anomalies['direction'] == 'Spike').sum()} / {(anomalies['direction'] == 'Drop').sum()}")

        section_title("ANOMALIES", "Flagged Days — Detail")
        if anomalies.empty:
            st.info("No anomalous days detected at the current sensitivity.")
        else:
            show = anomalies[["date", "revenue", "profit", "orders", "aov", "direction", "anomaly_score"]].copy()
            show = show.sort_values("anomaly_score", ascending=False)
            st.dataframe(
                show.style.format({
                    "revenue": "₹{:,.0f}", "profit": "₹{:,.0f}", "aov": "₹{:,.0f}", "anomaly_score": "{:.2f}"
                }),
                width='stretch', hide_index=True,
            )
            st.caption(
                "Spikes often mean bulk orders, festival rushes or data-entry duplicates. "
                "Drops often mean stock-outs, a shop closure, or a missing day of data — worth a quick manual check."
            )

    with tab_txn:
        sensitivity_txn = st.slider(
            "Sensitivity (share of transactions flagged, per category)", 0.005, 0.10, 0.02, 0.005,
        )
        txns = detect_transaction_anomalies(df, contamination=sensitivity_txn)
        flagged = txns[txns["is_anomaly"]].sort_values("anomaly_score", ascending=False)

        st.metric("Outlier Transactions Flagged", format_int(len(flagged)))
        section_title("ANOMALIES", "Unusual Individual Orders")
        if flagged.empty:
            st.info("No outlier transactions detected at the current sensitivity.")
        else:
            show_cols = ["date", "product", "category", "quantity", "selling_price", "revenue",
                         "profit_margin", "customer", "anomaly_score"]
            st.dataframe(
                flagged[show_cols].head(200).style.format({
                    "selling_price": "₹{:,.0f}", "revenue": "₹{:,.0f}",
                    "profit_margin": "{:.1%}", "anomaly_score": "{:.2f}"
                }),
                width='stretch', hide_index=True,
            )
            st.caption("These line items have an unusual combination of quantity, price and margin relative to others in the same category.")
