import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from utils.styling import section_title, INDIGO, SAFFRON, GREEN
from utils.helpers import format_inr, format_int
from utils.forecasting import run_forecast, forecasting_method_name


def render(df: pd.DataFrame):
    st.title("Sales Forecasting")
    st.caption("Project future revenue, profit or order volume using historical patterns.")

    st.info(f"Forecast engine in use: **{forecasting_method_name()}**", icon="🔮")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        metric_label = st.selectbox("Metric", ["Revenue", "Profit", "Orders", "Quantity"])
    with col2:
        scope = st.selectbox("Scope", ["All Products"] + sorted(df["category"].unique().tolist()))
    with col3:
        granularity = st.selectbox("Granularity", ["Daily", "Weekly", "Monthly"], index=1)
    with col4:
        horizon = st.number_input("Periods to forecast ahead", min_value=3, max_value=90, value=14, step=1)

    work = df if scope == "All Products" else df[df["category"] == scope]
    if work.empty:
        st.warning("No data available for this scope.")
        return

    metric_col_map = {"Revenue": "revenue", "Profit": "profit", "Orders": "revenue", "Quantity": "quantity"}
    value_col = metric_col_map[metric_label]

    if metric_label == "Orders":
        work = work.copy()
        work["revenue"] = 1  # count proxy so aggregate_series sums to order counts
        value_col = "revenue"

    min_points_needed = 10
    n_available = work.set_index("date")[value_col].resample(
        {"Daily": "D", "Weekly": "W", "Monthly": "MS"}[granularity]
    ).sum().shape[0]

    if n_available < min_points_needed:
        st.warning(
            f"Only {n_available} {granularity.lower()} data point(s) available for this scope — "
            "forecast quality will be low. Try a coarser granularity or a broader scope."
        )

    with st.spinner("Fitting forecast model..."):
        result = run_forecast(work, value_col, granularity, int(horizon))

    history = result["history"]
    future_dates = result["forecast_dates"]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=history.index, y=history.values, mode="lines+markers",
                              name="Actual", line=dict(color=INDIGO)))
    fig.add_trace(go.Scatter(x=future_dates, y=result["yhat"], mode="lines+markers",
                              name="Forecast", line=dict(color=SAFFRON, dash="dash")))
    fig.add_trace(go.Scatter(
        x=list(future_dates) + list(future_dates[::-1]),
        y=list(result["yhat_upper"]) + list(result["yhat_lower"][::-1]),
        fill="toself", fillcolor="rgba(232,163,61,0.15)", line=dict(color="rgba(0,0,0,0)"),
        name="Confidence Range", showlegend=True,
    ))
    fig.update_layout(
        title=f"{metric_label} Forecast — {scope} ({granularity})",
        height=440, margin=dict(t=50, l=10, r=10, b=10),
        legend=dict(orientation="h", y=-0.2),
    )
    st.plotly_chart(fig, width='stretch')

    total_forecast = float(sum(result["yhat"]))
    avg_forecast = total_forecast / len(result["yhat"]) if len(result["yhat"]) else 0
    last_actual = float(history.iloc[-1]) if len(history) else 0

    c1, c2, c3 = st.columns(3)
    with c1:
        label = f"Total Forecasted {metric_label}"
        val = format_inr(total_forecast) if metric_label in ("Revenue", "Profit") else format_int(total_forecast)
        st.metric(label, val)
    with c2:
        label = f"Avg per {granularity[:-2] if granularity.endswith('ly') else granularity} Period"
        val = format_inr(avg_forecast) if metric_label in ("Revenue", "Profit") else format_int(avg_forecast)
        st.metric(label, val)
    with c3:
        acc = result["accuracy"]
        if acc:
            st.metric("Backtest Accuracy (MAPE)", f"{acc['mape']}%", help="Mean Absolute Percentage Error on a held-out portion of history — lower is better.")
        else:
            st.metric("Backtest Accuracy", "N/A", help="Not enough history to backtest reliably.")

    st.markdown(
        '<p class="vs-footer-note">Forecasts are statistical projections based on historical patterns and should '
        "be used as directional guidance, not a guarantee — always sense-check against known upcoming events "
        "(festivals, promotions, supply issues).</p>",
        unsafe_allow_html=True,
    )
