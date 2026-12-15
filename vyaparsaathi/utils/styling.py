"""
Design system for VyaparSaathi AI.

Palette rationale: an Indian MSME finance/commerce tool should feel trustworthy
(indigo), warm and local (marigold/saffron accent used across Indian retail &
festive branding), with clear positive/negative signal colors for money.
Cards use a left accent bar keyed to metric type instead of uniform grey
shadow cards, so the KPI row reads as distinct instrument panels rather than
a generic SaaS card grid.
"""

import streamlit as st

# ---- Design tokens -------------------------------------------------------
INDIGO = "#1B2A4A"        # primary / trust / navigation
INDIGO_LIGHT = "#2B3D63"
SAFFRON = "#E8A33D"       # accent / highlights / brand energy
SAFFRON_DEEP = "#C97F1E"
TEAL = "#1E7F73"          # secondary accent (orders / neutral metrics)
GREEN = "#2E7D5B"         # positive / profit
RED = "#C1443D"           # negative / alerts / anomalies
BG = "#FAF8F4"            # warm off-white background
CARD_BG = "#FFFFFF"
INK = "#1B2333"
MUTED = "#6B7280"
BORDER = "#E9E4DA"

FONT_HEAD = "'Poppins', sans-serif"
FONT_BODY = "'Inter', sans-serif"


def inject_css():
    st.markdown(
        f"""
        <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
        html, body, [class*="css"] {{
            font-family: {FONT_BODY};
            color: {INK};
        }}
        .stApp {{
            background-color: {BG};
        }}
        h1, h2, h3, h4 {{
            font-family: {FONT_HEAD};
            color: {INDIGO};
            font-weight: 600;
        }}
        /* Sidebar */
        section[data-testid="stSidebar"] {{
            background-color: {INDIGO};
        }}
        section[data-testid="stSidebar"] * {{
            color: #EDEBFF !important;
        }}
        section[data-testid="stSidebar"] .stRadio label {{
            font-family: {FONT_BODY};
            font-size: 0.95rem;
            padding: 2px 0;
        }}
        section[data-testid="stSidebar"] hr {{
            border-color: rgba(255,255,255,0.15);
        }}
        /* Brand block */
        .vs-brand {{
            padding: 0.6rem 0 1.1rem 0;
            border-bottom: 1px solid rgba(255,255,255,0.15);
            margin-bottom: 1rem;
        }}
        .vs-brand-title {{
            font-family: {FONT_HEAD};
            font-size: 1.35rem;
            font-weight: 700;
            color: #FFFFFF !important;
            margin: 0;
            letter-spacing: 0.2px;
        }}
        .vs-brand-sub {{
            font-size: 0.78rem;
            color: {SAFFRON} !important;
            margin: 0;
        }}
        /* KPI cards */
        .vs-kpi {{
            background: {CARD_BG};
            border-radius: 10px;
            padding: 1rem 1.2rem;
            border: 1px solid {BORDER};
            border-left: 5px solid var(--accent, {INDIGO});
            height: 100%;
        }}
        .vs-kpi-value {{
            font-family: {FONT_HEAD};
            font-size: 1.65rem;
            font-weight: 700;
            color: {INK};
            line-height: 1.2;
        }}
        .vs-kpi-label {{
            font-size: 0.82rem;
            color: {MUTED};
            margin-top: 2px;
        }}
        .vs-kpi-delta-up {{
            color: {GREEN};
            font-size: 0.8rem;
            font-weight: 600;
        }}
        .vs-kpi-delta-down {{
            color: {RED};
            font-size: 0.8rem;
            font-weight: 600;
        }}
        /* Section card wrapper */
        .vs-section {{
            background: {CARD_BG};
            border: 1px solid {BORDER};
            border-radius: 10px;
            padding: 1.1rem 1.3rem;
            margin-bottom: 1rem;
        }}
        .vs-pill {{
            display: inline-block;
            background: rgba(232,163,61,0.15);
            color: {SAFFRON_DEEP};
            border-radius: 20px;
            padding: 0.15rem 0.7rem;
            font-size: 0.75rem;
            font-weight: 600;
            margin-bottom: 0.4rem;
        }}
        .vs-insight-card {{
            background: {CARD_BG};
            border: 1px solid {BORDER};
            border-left: 5px solid {SAFFRON};
            border-radius: 8px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.7rem;
        }}
        .vs-insight-card.risk {{ border-left-color: {RED}; }}
        .vs-insight-card.win {{ border-left-color: {GREEN}; }}
        .vs-footer-note {{
            color: {MUTED};
            font-size: 0.78rem;
        }}
        div[data-testid="stMetricValue"] {{
            font-family: {FONT_HEAD};
            color: {INDIGO};
        }}
        .stButton>button {{
            background-color: {INDIGO};
            color: #FFFFFF;
            border-radius: 6px;
            border: none;
            font-weight: 600;
        }}
        .stButton>button:hover {{
            background-color: {SAFFRON_DEEP};
            color: #FFFFFF;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def kpi_card(label: str, value: str, accent: str = INDIGO, delta: str = None, delta_positive: bool = True):
    delta_html = ""
    if delta:
        cls = "vs-kpi-delta-up" if delta_positive else "vs-kpi-delta-down"
        arrow = "▲" if delta_positive else "▼"
        delta_html = f'<div class="{cls}">{arrow} {delta}</div>'
    st.markdown(
        f"""
        <div class="vs-kpi" style="--accent: {accent};">
            <div class="vs-kpi-value">{value}</div>
            <div class="vs-kpi-label">{label}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def section_title(pill: str, title: str):
    st.markdown(
        f'<div class="vs-pill">{pill}</div><h3 style="margin-top:0;">{title}</h3>',
        unsafe_allow_html=True,
    )
