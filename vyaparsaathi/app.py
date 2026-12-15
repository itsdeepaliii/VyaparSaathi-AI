import os
import streamlit as st

from utils.styling import inject_css
from utils.data_processor import clean_and_enrich
from utils.demo_generator import generate_demo_data
from utils import db

from pages_app import (
    dashboard, sales_analytics, forecasting_page, anomaly_page,
    inventory_page, ai_insights_page, chat_page, data_management_page, about_page,
)

st.set_page_config(
    page_title="VyaparSaathi AI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_css()

DEMO_CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "demo_data.csv")

NAV_ITEMS = [
    ("🏠 Dashboard", "Dashboard"),
    ("📊 Sales Analytics", "Sales Analytics"),
    ("🔮 Forecasting", "Forecasting"),
    ("🚨 Anomaly Detection", "Anomaly Detection"),
    ("📦 Inventory Intelligence", "Inventory Intelligence"),
    ("🤖 AI Business Insights", "AI Business Insights"),
    ("💬 Ask VyaparSaathi", "Ask VyaparSaathi"),
    ("🗂️ Data Management", "Data Management"),
    ("ℹ️ About Project", "About Project"),
]


def _bootstrap_data():
    """On first run: try to restore a previously-saved dataset from SQLite,
    otherwise auto-load the bundled demo dataset so the app is never empty."""
    if "df" in st.session_state:
        return
    existing = db.load_active_dataset()
    if existing is not None and not existing.empty:
        st.session_state["df"] = existing
        return
    try:
        import pandas as pd
        if os.path.exists(DEMO_CSV_PATH):
            raw = pd.read_csv(DEMO_CSV_PATH)
        else:
            raw = generate_demo_data()
        cleaned, _ = clean_and_enrich(raw)
        if cleaned is not None:
            st.session_state["df"] = cleaned
            db.save_dataset(cleaned, source="demo", filename="demo_data.csv")
    except Exception as e:
        st.session_state["bootstrap_error"] = str(e)


def render_sidebar():
    st.sidebar.markdown(
        """
        <div class="vs-brand">
            <p class="vs-brand-title">📈 VyaparSaathi AI</p>
            <p class="vs-brand-sub">Business Analytics for Bharat's MSMEs</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    labels = [item[0] for item in NAV_ITEMS]
    keys = [item[1] for item in NAV_ITEMS]
    if "nav" not in st.session_state:
        st.session_state["nav"] = keys[0]
    default_index = keys.index(st.session_state["nav"]) if st.session_state["nav"] in keys else 0
    choice_label = st.sidebar.radio("Navigate", labels, index=default_index, label_visibility="collapsed")
    st.session_state["nav"] = keys[labels.index(choice_label)]

    st.sidebar.markdown("---")
    df = st.session_state.get("df")
    if df is not None:
        st.sidebar.markdown("**Active Dataset**")
        st.sidebar.caption(f"{len(df):,} records")
        st.sidebar.caption(f"{df['date'].min().date()} → {df['date'].max().date()}")
    api_status = "🟢 LLM enabled" if os.environ.get("OPENAI_API_KEY") else "⚪ Offline (rule-based AI)"
    st.sidebar.markdown("---")
    st.sidebar.caption(api_status)
    st.sidebar.caption("VyaparSaathi AI · MVP v1.0")


def main():
    _bootstrap_data()
    render_sidebar()

    nav = st.session_state["nav"]
    df = st.session_state.get("df")

    if nav == "Data Management":
        data_management_page.render()
        return

    if nav == "About Project":
        about_page.render()
        return

    if df is None or df.empty:
        st.title("Welcome to VyaparSaathi AI 📈")
        st.warning("No dataset is loaded yet. Go to **Data Management** to load the demo data or upload your own CSV.")
        if st.button("📊 Load Demo Data Now", type="primary"):
            _bootstrap_data()
            st.rerun()
        return

    if nav == "Dashboard":
        dashboard.render(df)
    elif nav == "Sales Analytics":
        sales_analytics.render(df)
    elif nav == "Forecasting":
        forecasting_page.render(df)
    elif nav == "Anomaly Detection":
        anomaly_page.render(df)
    elif nav == "Inventory Intelligence":
        inventory_page.render(df)
    elif nav == "AI Business Insights":
        ai_insights_page.render(df)
    elif nav == "Ask VyaparSaathi":
        chat_page.render(df)


if __name__ == "__main__":
    main()
