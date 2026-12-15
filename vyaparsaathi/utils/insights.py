"""
AI Business Insights.

If OPENAI_API_KEY is set in the environment, we ask an LLM to turn a compact
JSON summary of the business's stats into a set of structured insights. If
the key is missing, the package isn't installed, or the call fails for any
reason (offline demo, quota, etc.), we fall back to a rule-based insight
generator so the app always produces something useful.
"""

import os
import json
import pandas as pd
import numpy as np


def compute_business_stats(df: pd.DataFrame) -> dict:
    stats = {}
    if df.empty:
        return stats

    stats["total_revenue"] = float(df["revenue"].sum())
    stats["total_profit"] = float(df["profit"].sum())
    stats["total_orders"] = int(len(df))
    stats["overall_margin_pct"] = float(df["profit"].sum() / df["revenue"].sum() * 100) if df["revenue"].sum() else 0.0
    stats["date_range"] = [str(df["date"].min().date()), str(df["date"].max().date())]

    monthly = df.set_index("date").resample("MS")["revenue"].sum()
    if len(monthly) >= 2:
        stats["mom_growth_pct"] = float((monthly.iloc[-1] - monthly.iloc[-2]) / monthly.iloc[-2] * 100) if monthly.iloc[-2] else None
    else:
        stats["mom_growth_pct"] = None

    cat = df.groupby("category").agg(revenue=("revenue", "sum"), profit=("profit", "sum")).reset_index()
    cat["margin_pct"] = np.where(cat["revenue"] > 0, cat["profit"] / cat["revenue"] * 100, 0)
    cat = cat.sort_values("revenue", ascending=False)
    stats["top_category"] = cat.iloc[0]["category"] if not cat.empty else None
    stats["top_category_share_pct"] = float(cat.iloc[0]["revenue"] / stats["total_revenue"] * 100) if stats["total_revenue"] else 0.0
    stats["lowest_margin_category"] = cat.sort_values("margin_pct").iloc[0]["category"] if not cat.empty else None
    stats["category_table"] = cat.round(2).to_dict("records")

    prod = df.groupby("product").agg(revenue=("revenue", "sum"), profit=("profit", "sum"), qty=("quantity", "sum")).reset_index()
    prod["margin_pct"] = np.where(prod["revenue"] > 0, prod["profit"] / prod["revenue"] * 100, 0)
    stats["top_products"] = prod.sort_values("revenue", ascending=False).head(5)[["product", "revenue"]].round(2).to_dict("records")
    stats["low_margin_products"] = prod.sort_values("margin_pct").head(5)[["product", "margin_pct"]].round(2).to_dict("records")

    max_date = df["date"].max()
    recent_products = set(df[df["date"] >= max_date - pd.Timedelta(days=30)]["product"].unique())
    all_products = set(df["product"].unique())
    stats["dead_stock_products"] = list(all_products - recent_products)[:10]

    cust = df.groupby("customer")["revenue"].sum().sort_values(ascending=False)
    stats["top_customer"] = cust.index[0] if len(cust) else None
    stats["top_customer_share_pct"] = float(cust.iloc[0] / stats["total_revenue"] * 100) if len(cust) and stats["total_revenue"] else 0.0

    if "payment_status" in df.columns:
        pending = df[df["payment_status"].isin(["Pending", "Partial"])]["revenue"].sum()
        stats["pending_revenue"] = float(pending)
        stats["pending_pct"] = float(pending / stats["total_revenue"] * 100) if stats["total_revenue"] else 0.0

    return stats


def _rule_based_insights(stats: dict) -> list:
    insights = []
    if not stats:
        return insights

    mom = stats.get("mom_growth_pct")
    if mom is not None:
        if mom >= 5:
            insights.append({"type": "win", "title": "Revenue is growing month-on-month",
                              "text": f"Revenue grew {mom:.1f}% versus the previous month. Keep the current mix of products and promotions running."})
        elif mom <= -5:
            insights.append({"type": "risk", "title": "Revenue slipped last month",
                              "text": f"Revenue fell {abs(mom):.1f}% versus the previous month. Review recent stock-outs, pricing changes or competitor activity in this window."})

    if stats.get("overall_margin_pct") is not None:
        m = stats["overall_margin_pct"]
        if m < 12:
            insights.append({"type": "risk", "title": "Overall margin is thin",
                              "text": f"Blended profit margin is {m:.1f}%. Consider renegotiating supplier costs on high-volume, low-margin items or adjusting prices slightly."})
        elif m > 25:
            insights.append({"type": "win", "title": "Healthy overall margin",
                              "text": f"Blended profit margin is {m:.1f}%, which is strong for a general retail/MSME business."})

    share = stats.get("top_category_share_pct")
    if share and share > 45:
        insights.append({"type": "risk", "title": "Revenue is concentrated in one category",
                          "text": f"'{stats.get('top_category')}' drives {share:.0f}% of revenue. Diversifying into adjacent categories would reduce demand-shock risk."})

    if stats.get("low_margin_products"):
        names = ", ".join([p["product"] for p in stats["low_margin_products"][:3]])
        insights.append({"type": "info", "title": "Some products are barely profitable",
                          "text": f"{names} have the lowest margins in the catalogue. Review pricing or sourcing for these lines."})

    if stats.get("dead_stock_products"):
        n = len(stats["dead_stock_products"])
        sample = ", ".join(stats["dead_stock_products"][:3])
        insights.append({"type": "risk", "title": "Slow-moving inventory detected",
                          "text": f"{n} product(s) had no sales in the last 30 days (e.g. {sample}). Consider a clearance offer or reducing reorder quantity."})

    if stats.get("top_customer_share_pct", 0) > 15:
        insights.append({"type": "info", "title": "One customer drives a large share of revenue",
                          "text": f"'{stats.get('top_customer')}' contributes {stats['top_customer_share_pct']:.0f}% of total revenue. Maintain this relationship closely, but avoid over-reliance on a single buyer."})

    if stats.get("pending_pct", 0) > 15:
        insights.append({"type": "risk", "title": "Significant revenue is uncollected",
                          "text": f"₹{stats.get('pending_revenue', 0):,.0f} ({stats['pending_pct']:.0f}% of revenue) is marked Pending/Partial. Tighten follow-ups on outstanding payments."})

    if not insights:
        insights.append({"type": "info", "title": "Business looks stable",
                          "text": "No major red flags were detected in the current data window. Keep monitoring margins and category mix as volumes grow."})

    return insights


def _llm_insights(stats: dict) -> list:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        prompt = (
            "You are a business analyst advising a small Indian retail/MSME business. "
            "Given this JSON summary of their sales data, produce 4-6 concise, specific, "
            "actionable insights. Respond ONLY with a JSON array of objects, each with keys "
            "'type' (one of 'win','risk','info'), 'title' (max 8 words), and 'text' (1-2 sentences, "
            "concrete and India-relevant, referencing actual numbers from the data where useful).\n\n"
            f"DATA SUMMARY:\n{json.dumps(stats, default=str)[:6000]}"
        )
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=800,
        )
        text = response.choices[0].message.content.strip()
        text = text.replace("```json", "").replace("```", "").strip()
        parsed = json.loads(text)
        if isinstance(parsed, list) and parsed:
            return parsed
        return None
    except Exception:
        return None


def generate_insights(df: pd.DataFrame):
    """Returns (insights_list, source) where source is 'AI (LLM)' or 'Rule-based'."""
    stats = compute_business_stats(df)
    if not stats:
        return [], "None"

    llm_result = _llm_insights(stats)
    if llm_result:
        return llm_result, "AI (LLM)"
    return _rule_based_insights(stats), "Rule-based engine"
