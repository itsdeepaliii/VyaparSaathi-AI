import streamlit as st
import pandas as pd
import plotly.express as px

from utils.styling import section_title, INDIGO, SAFFRON, TEAL, GREEN, RED
from utils.helpers import format_inr, format_int


def render(df: pd.DataFrame):
    st.title("Sales Analytics")
    st.caption("Deep-dive into product, customer and category performance.")

    tab_prod, tab_cust, tab_cat = st.tabs(["Product Analysis", "Customer Analysis", "Category Analysis"])

    # ---------------- Product Analysis ----------------
    with tab_prod:
        prod = df.groupby("product").agg(
            category=("category", "first"),
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            quantity=("quantity", "sum"),
            orders=("revenue", "count"),
            last_sale=("date", "max"),
        ).reset_index()
        prod["margin_pct"] = (prod["profit"] / prod["revenue"] * 100).round(1)
        max_date = df["date"].max()
        prod["days_since_last_sale"] = (max_date - prod["last_sale"]).dt.days

        colA, colB = st.columns(2)
        with colA:
            section_title("PRODUCTS", "Top 10 by Revenue")
            top_rev = prod.sort_values("revenue", ascending=False).head(10)
            fig = px.bar(top_rev.sort_values("revenue"), x="revenue", y="product", orientation="h",
                         color_discrete_sequence=[INDIGO])
            fig.update_layout(height=350, margin=dict(t=10, l=10, r=10, b=10))
            st.plotly_chart(fig, width='stretch')
        with colB:
            section_title("PRODUCTS", "Top 10 by Profit")
            top_profit = prod.sort_values("profit", ascending=False).head(10)
            fig = px.bar(top_profit.sort_values("profit"), x="profit", y="product", orientation="h",
                         color_discrete_sequence=[GREEN])
            fig.update_layout(height=350, margin=dict(t=10, l=10, r=10, b=10))
            st.plotly_chart(fig, width='stretch')

        colC, colD = st.columns(2)
        with colC:
            section_title("PRODUCTS", "Lowest Margin Products")
            low_margin = prod.sort_values("margin_pct").head(10)[["product", "margin_pct", "revenue"]]
            st.dataframe(low_margin.style.format({"margin_pct": "{:.1f}%", "revenue": "₹{:,.0f}"}),
                         width='stretch', hide_index=True)
        with colD:
            section_title("PRODUCTS", "Highest-Selling (by Quantity)")
            top_qty = prod.sort_values("quantity", ascending=False).head(10)[["product", "quantity", "orders"]]
            st.dataframe(top_qty, width='stretch', hide_index=True)

        section_title("PRODUCTS", "Slow-Moving Products (no sale in 21+ days)")
        slow = prod[prod["days_since_last_sale"] >= 21].sort_values("days_since_last_sale", ascending=False)
        if slow.empty:
            st.info("No slow-moving products in the current data window. Everything has sold recently.")
        else:
            st.dataframe(
                slow[["product", "category", "last_sale", "days_since_last_sale", "revenue"]]
                .rename(columns={"days_since_last_sale": "days_idle"}),
                width='stretch', hide_index=True,
            )

        with st.expander("Full product table (sortable)"):
            sort_col = st.selectbox("Sort by", ["revenue", "profit", "quantity", "margin_pct", "orders"], key="prod_sort")
            st.dataframe(prod.sort_values(sort_col, ascending=False), width='stretch', hide_index=True)

    # ---------------- Customer Analysis ----------------
    with tab_cust:
        cust = df.groupby("customer").agg(
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            orders=("revenue", "count"),
        ).reset_index()
        cust["avg_order_value"] = cust["revenue"] / cust["orders"]
        cust["revenue_share_pct"] = (cust["revenue"] / cust["revenue"].sum() * 100).round(2)
        cust = cust.sort_values("revenue", ascending=False)

        c1, c2, c3 = st.columns(3)
        c1.metric("Unique Customers", format_int(cust["customer"].nunique()))
        c2.metric("Avg Orders / Customer", f"{cust['orders'].mean():.1f}")
        c3.metric("Avg Customer Value", format_inr(cust["revenue"].mean(), short=False))

        section_title("CUSTOMERS", "Top 15 Customers by Revenue")
        top_cust = cust.head(15)
        fig = px.bar(top_cust.sort_values("revenue"), x="revenue", y="customer", orientation="h",
                     color_discrete_sequence=[SAFFRON])
        fig.update_layout(height=420, margin=dict(t=10, l=10, r=10, b=10))
        st.plotly_chart(fig, width='stretch')

        with st.expander("Full customer table (sortable)"):
            sort_col = st.selectbox("Sort by", ["revenue", "profit", "orders", "avg_order_value", "revenue_share_pct"], key="cust_sort")
            st.dataframe(
                cust.sort_values(sort_col, ascending=False).style.format({
                    "revenue": "₹{:,.0f}", "profit": "₹{:,.0f}", "avg_order_value": "₹{:,.0f}", "revenue_share_pct": "{:.1f}%"
                }),
                width='stretch', hide_index=True,
            )

    # ---------------- Category Analysis ----------------
    with tab_cat:
        cat = df.groupby("category").agg(
            revenue=("revenue", "sum"),
            profit=("profit", "sum"),
            quantity=("quantity", "sum"),
            orders=("revenue", "count"),
        ).reset_index()
        cat["margin_pct"] = (cat["profit"] / cat["revenue"] * 100).round(1)
        cat = cat.sort_values("revenue", ascending=False)

        colA, colB = st.columns(2)
        with colA:
            fig = px.pie(cat, names="category", values="revenue", title="Revenue Share by Category", hole=0.45,
                         color_discrete_sequence=px.colors.sequential.Sunset)
            fig.update_layout(height=380, margin=dict(t=40, l=10, r=10, b=10))
            st.plotly_chart(fig, width='stretch')
        with colB:
            fig = px.bar(cat.sort_values("margin_pct"), x="margin_pct", y="category", orientation="h",
                         title="Profit Margin by Category (%)", color_discrete_sequence=[GREEN])
            fig.update_layout(height=380, margin=dict(t=40, l=10, r=10, b=10))
            st.plotly_chart(fig, width='stretch')

        section_title("CATEGORY", "Full Category Breakdown")
        sort_col = st.selectbox("Sort by", ["revenue", "profit", "quantity", "margin_pct", "orders"], key="cat_sort")
        st.dataframe(
            cat.sort_values(sort_col, ascending=False).style.format({
                "revenue": "₹{:,.0f}", "profit": "₹{:,.0f}", "margin_pct": "{:.1f}%"
            }),
            width='stretch', hide_index=True,
        )
