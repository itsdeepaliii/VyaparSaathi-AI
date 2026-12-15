import streamlit as st


def render():
    st.title("About VyaparSaathi AI")
    st.caption("An AI-powered business analytics platform for Indian MSMEs.")

    st.markdown(
        """
        ### What is VyaparSaathi AI?
        **VyaparSaathi** ("Business Companion") is an intelligent business analytics and
        decision-support platform built for small and medium-sized Indian businesses (MSMEs) —
        kirana stores, small distributors, and local retailers who have sales data but lack
        access to enterprise-grade analytics tools.

        The platform ingests raw sales/transaction data and turns it into executive dashboards,
        forecasts, anomaly alerts, inventory guidance, and plain-language recommendations —
        without requiring the owner to know SQL, Excel formulas, or data science.

        ### Core Modules
        | Module | What it does |
        |---|---|
        | **Dashboard** | Executive KPIs and trend charts with flexible date filters |
        | **Sales Analytics** | Product, customer and category deep-dives |
        | **Forecasting** | Revenue/profit/order projections (Prophet or statistical fallback) |
        | **Anomaly Detection** | Isolation Forest flags unusual days and transactions |
        | **Inventory Intelligence** | ABC analysis, sales velocity, dead stock, reorder sizing |
        | **AI Business Insights** | LLM or rule-based natural-language recommendations |
        | **Ask VyaparSaathi** | Conversational Q&A over the business's own data |
        | **Data Management** | Upload, validate, clean, persist and export data |

        ### Tech Stack
        - **Frontend:** Streamlit + Plotly + custom CSS design system
        - **Backend:** Python, Pandas, NumPy
        - **Machine Learning:** scikit-learn (Isolation Forest), Prophet / statsmodels Holt-Winters (forecasting)
        - **Database:** SQLite via SQLAlchemy
        - **AI:** OpenAI API (optional) with a fully offline rule-based fallback for every AI feature

        ### Design Philosophy
        This is built as an academic final-year MVP prototype: reliable, runnable end-to-end without
        external API keys, and demonstrable in a single local session. Every AI-dependent feature
        (Insights, Chat) degrades gracefully to a deterministic rule-based engine when no LLM key is
        configured, so the app is never "broken" in a live demo.

        ### Disclaimer
        Forecasts, insights and anomaly flags are statistical/heuristic outputs meant to support —
        not replace — the business owner's own judgement. This is a prototype and has not been
        validated against real production financial data.

        ---
        Built as a B.Tech final-year project prototype.
        """
    )
