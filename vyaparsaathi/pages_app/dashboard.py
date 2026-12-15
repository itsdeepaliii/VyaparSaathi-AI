import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils.styling import kpi_card, section_title, INDIGO, SAFFRON, TEAL, GREEN, RED
from utils.helpers import format_inr, format_int, date_range_options, apply_date_filter, compute_kpis


def render(df: pd.DataFrame):
    st.title("Executive Dashboard")
    st.caption("A quick pulse check on revenue, profit and order volume.")

    # --- date filter ---
    col_f1, col_f2, col_f3 = st.columns([2, 1, 1])
    with col_f1:
        option = st.selectbox("Date range", date_range_options(), index=3)
    custom_start, custom_end = None, None
    if option == "Custom Range":
        with col_f2:
            custom_start = st.date_input("From", value=df["date"].max() - pd.Timedelta(days=30))
        with col_f3:
            custom_end = st.date_input("To", value=df["date"].max())

    filtered = apply_date_filter(df, option, custom_start, custom_end)
    if filtered.empty:
        st.warning("No records fall in the selected date range.")
        return

    kpis = compute_kpis(filtered)

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    with c1:
        kpi_card("Total Revenue", format_inr(kpis["revenue"]), accent=INDIGO,
                  delta=f"{kpis['revenue_growth']:.1f}% vs prior period" if kpis["revenue_growth"] is not None else None,
                  delta_positive=(kpis["revenue_growth"] or 0) >= 0)
    with c2:
        kpi_card("Total Profit", format_inr(kpis["profit"]), accent=GREEN,
                  delta=f"{kpis['profit_growth']:.1f}% vs prior period" if kpis["profit_growth"] is not None else None,
                  delta_positive=(kpis["profit_growth"] or 0) >= 0)
    with c3:
        kpi_card("Orders", format_int(kpis["orders"]), accent=TEAL)
    with c4:
        kpi_card("Avg Order Value", format_inr(kpis["aov"], short=False), accent=SAFFRON)
    with c5:
        kpi_card("Profit Margin", f"{kpis['margin']:.1f}%", accent=GREEN if kpis["margin"] >= 15 else RED)
    with c6:
        growth_val = kpis["revenue_growth"]
        kpi_card("Revenue Growth", f"{growth_val:.1f}%" if growth_val is not None else "N/A",
                  accent=GREEN if (growth_val or 0) >= 0 else RED)

    st.markdown("<br>", unsafe_allow_html=True)

    daily = filtered.groupby(filtered["date"].dt.date).agg(
        revenue=("revenue", "sum"), profit=("profit", "sum"), orders=("revenue", "count")
    ).reset_index()
    daily["date"] = pd.to_datetime(daily["date"])

    tab1, tab2 = st.tabs(["Trends Over Time", "Category & Product Breakdown"])

    with tab1:
        colA, colB = st.columns(2)
        with colA:
            fig = px.line(daily, x="date", y="revenue", title="Revenue Over Time", markers=True)
            fig.update_traces(line_color=INDIGO)
            fig.update_layout(margin=dict(t=40, l=10, r=10, b=10), height=320)
            st.plotly_chart(fig, width='stretch')
        with colB:
            fig = px.line(daily, x="date", y="profit", title="Profit Over Time", markers=True)
            fig.update_traces(line_color=GREEN)
            fig.update_layout(margin=dict(t=40, l=10, r=10, b=10), height=320)
            st.plotly_chart(fig, width='stretch')

        fig = px.bar(daily, x="date", y="orders", title="Orders Over Time")
        fig.update_traces(marker_color=SAFFRON)
        fig.update_layout(margin=dict(t=40, l=10, r=10, b=10), height=300)
        st.plotly_chart(fig, width='stretch')

    with tab2:
        cat = filtered.groupby("category").agg(revenue=("revenue", "sum"), profit=("profit", "sum")).reset_index()
        colA, colB = st.columns(2)
        with colA:
            fig = px.bar(cat.sort_values("revenue"), x="revenue", y="category", orientation="h",
                         title="Revenue by Category", color_discrete_sequence=[INDIGO])
            fig.update_layout(margin=dict(t=40, l=10, r=10, b=10), height=340)
            st.plotly_chart(fig, width='stretch')
        with colB:
            fig = px.bar(cat.sort_values("profit"), x="profit", y="category", orientation="h",
                         title="Profit by Category", color_discrete_sequence=[GREEN])
            fig.update_layout(margin=dict(t=40, l=10, r=10, b=10), height=340)
            st.plotly_chart(fig, width='stretch')

        prod = filtered.groupby("product").agg(revenue=("revenue", "sum"), profit=("profit", "sum")).reset_index()
        colC, colD = st.columns(2)
        with colC:
            top_rev = prod.sort_values("revenue", ascending=False).head(10)
            fig = px.bar(top_rev.sort_values("revenue"), x="revenue", y="product", orientation="h",
                         title="Top 10 Products by Revenue", color_discrete_sequence=[SAFFRON])
            fig.update_layout(margin=dict(t=40, l=10, r=10, b=10), height=380)
            st.plotly_chart(fig, width='stretch')
        with colD:
            top_profit = prod.sort_values("profit", ascending=False).head(10)
            fig = px.bar(top_profit.sort_values("profit"), x="profit", y="product", orientation="h",
                         title="Top 10 Products by Profit", color_discrete_sequence=[TEAL])
            fig.update_layout(margin=dict(t=40, l=10, r=10, b=10), height=380)
            st.plotly_chart(fig, width='stretch')

    st.markdown(
        f'<p class="vs-footer-note">Showing {len(filtered):,} orders from '
        f'{filtered["date"].min().date()} to {filtered["date"].max().date()}.</p>',
        unsafe_allow_html=True,
    )
