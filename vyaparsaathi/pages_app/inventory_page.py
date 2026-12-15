import streamlit as st
import pandas as pd
import plotly.express as px

from utils.styling import section_title, INDIGO, SAFFRON, GREEN, RED
from utils.helpers import format_int
from utils.inventory import abc_analysis, sales_velocity, dead_stock, reorder_suggestions


def render(df: pd.DataFrame):
    st.title("Inventory Intelligence")
    st.caption(
        "This dataset doesn't include live stock counts, so these signals are derived entirely from "
        "sales history: how fast each product moves, which ones matter most to revenue, and which "
        "haven't sold recently."
    )

    tab_abc, tab_velocity, tab_reorder, tab_dead = st.tabs(
        ["ABC Analysis", "Sales Velocity", "Reorder Suggestions", "Dead Stock"]
    )

    with tab_abc:
        abc = abc_analysis(df)
        counts = abc["abc_class"].value_counts().reindex(["A", "B", "C"]).fillna(0)
        c1, c2, c3 = st.columns(3)
        c1.metric("Class A (top ~70% revenue)", format_int(counts.get("A", 0)))
        c2.metric("Class B (next ~20% revenue)", format_int(counts.get("B", 0)))
        c3.metric("Class C (remaining ~10%)", format_int(counts.get("C", 0)))

        colA, colB = st.columns([1, 1.3])
        with colA:
            fig = px.pie(abc, names="abc_class", title="Product Count by ABC Class",
                         color="abc_class", color_discrete_map={"A": INDIGO, "B": SAFFRON, "C": "#C9C2B4"})
            fig.update_layout(height=340, margin=dict(t=40, l=10, r=10, b=10))
            st.plotly_chart(fig, width='stretch')
        with colB:
            st.dataframe(
                abc.style.format({"revenue": "₹{:,.0f}", "cum_pct": "{:.1f}%"}),
                width='stretch', hide_index=True, height=340,
            )
        st.caption(
            "Class A products drive most of your revenue — prioritize their availability. "
            "Class C products are numerous but contribute little revenue individually; keep light stock."
        )

    with tab_velocity:
        vel = sales_velocity(df).sort_values("avg_daily_qty", ascending=False)
        section_title("VELOCITY", "Fastest-Moving Products")
        fig = px.bar(vel.head(10).sort_values("avg_daily_qty"), x="avg_daily_qty", y="product",
                     orientation="h", color_discrete_sequence=[GREEN], title="Top 10 by Avg. Units Sold / Day")
        fig.update_layout(height=380, margin=dict(t=40, l=10, r=10, b=10))
        st.plotly_chart(fig, width='stretch')

        with st.expander("Full velocity table"):
            st.dataframe(
                vel[["product", "category", "total_qty", "avg_daily_qty", "days_since_last_sale", "revenue"]]
                .style.format({"avg_daily_qty": "{:.2f}", "revenue": "₹{:,.0f}"}),
                width='stretch', hide_index=True,
            )

    with tab_reorder:
        colc1, colc2 = st.columns(2)
        with colc1:
            lead_time = st.slider("Supplier lead time (days)", 1, 30, 7)
        with colc2:
            safety = st.slider("Safety buffer (days)", 0, 15, 3)

        reorder = reorder_suggestions(df, lead_time_days=lead_time, safety_days=safety)
        priority_order = {"High": 0, "Medium": 1, "Review (slow-moving)": 2, "Low": 3}
        reorder["_sort"] = reorder["priority"].map(priority_order)
        reorder = reorder.sort_values(["_sort", "avg_daily_qty"], ascending=[True, False]).drop(columns="_sort")

        n_high = (reorder["priority"] == "High").sum()
        st.metric("High-Priority Reorders", format_int(n_high))

        def highlight_priority(val):
            colors = {"High": f"background-color: rgba(193,68,61,0.15)",
                      "Medium": f"background-color: rgba(232,163,61,0.15)",
                      "Review (slow-moving)": f"background-color: rgba(107,114,128,0.15)"}
            return colors.get(val, "")

        st.dataframe(
            reorder.style.format({"avg_daily_qty": "{:.2f}"}).map(highlight_priority, subset=["priority"]),
            width='stretch', hide_index=True, height=460,
        )
        st.caption(
            f"Suggested reorder quantity = average daily units sold × ({lead_time} lead-time days + {safety} safety days). "
            "Compare this against what you physically have on the shelf to decide what to order."
        )

    with tab_dead:
        threshold = st.slider("Flag as dead stock if no sale in the last N days", 14, 90, 30)
        dead = dead_stock(df, threshold_days=threshold)
        st.metric("Dead / Slow-Moving Products", format_int(len(dead)))
        if dead.empty:
            st.info("No products are currently idle beyond this threshold.")
        else:
            st.dataframe(
                dead.style.format({"revenue": "₹{:,.0f}"}),
                width='stretch', hide_index=True,
            )
            st.caption("Consider a clearance promotion, bundling, or reducing future reorder quantities for these items.")
