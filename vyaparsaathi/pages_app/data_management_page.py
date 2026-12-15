import io
import os
import streamlit as st
import pandas as pd

from utils.data_processor import dataframe_from_upload, clean_and_enrich, REQUIRED_COLUMNS
from utils.demo_generator import generate_demo_data
from utils import db
from utils.helpers import format_int


DEMO_CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "demo_data.csv")


def _load_demo():
    if os.path.exists(DEMO_CSV_PATH):
        raw = pd.read_csv(DEMO_CSV_PATH)
    else:
        raw = generate_demo_data()
    cleaned, result = clean_and_enrich(raw)
    return cleaned, result


def render():
    st.title("Data Management")
    st.caption("Upload your own sales data, or load the built-in demo dataset to explore the app.")

    col1, col2 = st.columns([1, 1])
    with col1:
        st.markdown("#### Option 1 — Load Demo Data")
        st.write("2,000+ synthetic transactions across 12 months for an Indian MSME general store.")
        if st.button("📊 Load Demo Data", type="primary"):
            with st.spinner("Loading demo dataset..."):
                cleaned, result = _load_demo()
                if cleaned is not None:
                    st.session_state["df"] = cleaned
                    db.save_dataset(cleaned, source="demo", filename="demo_data.csv")
                    st.success(f"Loaded {len(cleaned):,} demo records.")
                else:
                    st.error(" ".join(result.errors))

    with col2:
        st.markdown("#### Option 2 — Upload Your Own CSV")
        st.write("Required columns: `" + "`, `".join(REQUIRED_COLUMNS) + "`")
        uploaded = st.file_uploader("Upload sales CSV", type=["csv"])
        if uploaded is not None:
            with st.spinner("Validating and cleaning your file..."):
                cleaned, result = dataframe_from_upload(uploaded)
            if not result.is_valid:
                for err in result.errors:
                    st.error(err)
            else:
                for w in result.warnings:
                    st.warning(w)
                for log in result.cleaning_log:
                    st.write(f"🧹 {log}")
                st.session_state["df"] = cleaned
                db.save_dataset(cleaned, source="upload", filename=uploaded.name)
                st.success(f"File validated and loaded — {len(cleaned):,} clean records ready to analyze.")

    st.divider()

    df = st.session_state.get("df")
    if df is None:
        st.info("No dataset loaded yet. Load the demo data or upload a CSV above to get started.")
        return

    st.markdown("#### Current Dataset")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Records", format_int(len(df)))
    c2.metric("Date Range", f"{df['date'].min().date()} → {df['date'].max().date()}")
    c3.metric("Products", format_int(df["product"].nunique()))
    c4.metric("Categories", format_int(df["category"].nunique()))

    st.dataframe(df.head(200), width='stretch', hide_index=True)

    csv_bytes = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Cleaned Dataset (CSV)", data=csv_bytes,
        file_name="vyaparsaathi_cleaned_data.csv", mime="text/csv",
    )

    with st.expander("📜 Recent Load / Upload History"):
        hist = db.get_history(limit=10)
        if hist.empty:
            st.write("No history yet.")
        else:
            st.dataframe(hist, width='stretch', hide_index=True)

    with st.expander("⚠️ Reset Application Data"):
        st.write(
            "This clears whatever dataset is currently active (including any file you uploaded) "
            "and reloads the built-in demo dataset, so the app is never left empty."
        )
        if st.button("Reset to Demo Data", type="secondary"):
            st.session_state.pop("df", None)
            db.clear_all()
            st.success("Cleared. Reloading demo dataset...")
            st.rerun()
