"""
Ask VyaparSaathi — conversational business Q&A.

With OPENAI_API_KEY set, we hand the model a compact statistical summary of
the dataset (never the raw rows, to keep tokens small) plus the user's
question and recent chat history, and let it answer in natural language.

Without a key (or if the call fails), a keyword/regex-based rule engine
parses the question for a metric (revenue/profit/orders/margin/quantity), an
optional dimension (product/category/customer) and an optional time window
(today/this week/last month/this year/etc.) and computes the answer directly
from the dataframe with pandas. This keeps "Ask VyaparSaathi" fully
functional offline.
"""

import os
import re
import json
import datetime as dt

import pandas as pd
import numpy as np

from utils.insights import compute_business_stats
from utils.helpers import format_inr, format_int

EXAMPLE_QUESTIONS = [
    "What was my total revenue last month?",
    "Which product made the most profit this year?",
    "Who are my top 5 customers?",
    "What is my profit margin for Beverages?",
    "How many orders did I get last week?",
    "Which category is underperforming?",
]


def _period_bounds(text: str, max_date: pd.Timestamp):
    text = text.lower()
    today = max_date.normalize()
    if "today" in text:
        return today, today
    if "yesterday" in text:
        y = today - pd.Timedelta(days=1)
        return y, y
    if "last week" in text:
        start = today - pd.Timedelta(days=today.weekday() + 7)
        end = start + pd.Timedelta(days=6)
        return start, end
    if "this week" in text:
        start = today - pd.Timedelta(days=today.weekday())
        return start, today
    if "last month" in text:
        first_this_month = today.replace(day=1)
        last_month_end = first_this_month - pd.Timedelta(days=1)
        last_month_start = last_month_end.replace(day=1)
        return last_month_start, last_month_end
    if "this month" in text:
        return today.replace(day=1), today
    if "last year" in text or "last 12 months" in text:
        return today - pd.DateOffset(years=1), today
    if "this year" in text:
        return today.replace(month=1, day=1), today
    if "last 7 days" in text:
        return today - pd.Timedelta(days=6), today
    if "last 30 days" in text:
        return today - pd.Timedelta(days=29), today
    if "last 90 days" in text:
        return today - pd.Timedelta(days=89), today
    return None, None


def _find_dimension_value(text: str, values: list):
    text_low = text.lower()
    matches = [v for v in values if isinstance(v, str) and v.lower() in text_low]
    if matches:
        return max(matches, key=len)
    return None


def _rule_based_answer(df: pd.DataFrame, question: str) -> str:
    q = question.lower().strip()
    max_date = df["date"].max()

    start, end = _period_bounds(q, max_date)
    scoped = df
    period_label = "overall"
    if start is not None:
        scoped = df[(df["date"] >= start) & (df["date"] <= end)]
        period_label = f"{start.date()} to {end.date()}"

    category = _find_dimension_value(q, list(df["category"].unique()))
    product = _find_dimension_value(q, list(df["product"].unique()))
    if category:
        scoped = scoped[scoped["category"] == category]
    if product:
        scoped = scoped[scoped["product"] == product]

    if scoped.empty:
        return (
            f"I couldn't find any records for that request ({period_label}"
            f"{', ' + category if category else ''}{', ' + product if product else ''}). "
            "Try a broader time range or check the product/category name."
        )

    scope_desc = " ".join(filter(None, [product, category])) or "your business"

    # top product / best selling
    if re.search(r"top|best[- ]sell|most (revenue|profit|popular)", q) and ("product" in q or "item" in q):
        metric = "profit" if "profit" in q else "revenue"
        top = scoped.groupby("product")[metric].sum().sort_values(ascending=False)
        if top.empty:
            return "No product data available for that period."
        n = 5 if re.search(r"top\s*5|five", q) else (10 if re.search(r"top\s*10|ten", q) else 1)
        lines = [f"{i+1}. {name} — {format_inr(val)}" for i, (name, val) in enumerate(top.head(n).items())]
        return f"Top product(s) by {metric} ({period_label}):\n" + "\n".join(lines)

    # top customers
    if "customer" in q and ("top" in q or "best" in q):
        n = 5 if re.search(r"top\s*5|five", q) else (10 if re.search(r"top\s*10|ten", q) else 3)
        top = scoped.groupby("customer")["revenue"].sum().sort_values(ascending=False).head(n)
        lines = [f"{i+1}. {name} — {format_inr(val)}" for i, (name, val) in enumerate(top.items())]
        return f"Top customer(s) by revenue ({period_label}):\n" + "\n".join(lines)

    # margin
    if "margin" in q:
        rev = scoped["revenue"].sum()
        profit = scoped["profit"].sum()
        margin = (profit / rev * 100) if rev else 0
        return f"Profit margin for {scope_desc} ({period_label}) is {margin:.1f}% (₹{profit:,.0f} profit on {format_inr(rev)} revenue)."

    # orders / quantity count
    if "how many order" in q or "number of order" in q or "order count" in q:
        return f"There were {format_int(len(scoped))} orders for {scope_desc} ({period_label})."
    if "quantity" in q or "units sold" in q:
        return f"{format_int(scoped['quantity'].sum())} unit(s) of {scope_desc} were sold ({period_label})."

    # profit
    if "profit" in q:
        return f"Total profit for {scope_desc} ({period_label}) was {format_inr(scoped['profit'].sum())}."

    # revenue (default financial question)
    if "revenue" in q or "sales" in q or "sold" in q or "earn" in q:
        return f"Total revenue for {scope_desc} ({period_label}) was {format_inr(scoped['revenue'].sum())} across {format_int(len(scoped))} orders."

    # growth
    if "growth" in q or "grow" in q or "trend" in q:
        monthly = df.set_index("date").resample("MS")["revenue"].sum()
        if len(monthly) >= 2 and monthly.iloc[-2]:
            g = (monthly.iloc[-1] - monthly.iloc[-2]) / monthly.iloc[-2] * 100
            direction = "grown" if g >= 0 else "declined"
            return f"Revenue has {direction} {abs(g):.1f}% month-on-month, comparing the most recent two months in your data."
        return "Not enough monthly history yet to compute a reliable growth trend."

    # underperforming / worst
    if "underperform" in q or "worst" in q or "lowest" in q:
        cat = df.groupby("category")["profit"].sum().sort_values()
        if not cat.empty:
            worst = cat.index[0]
            return f"'{worst}' is the weakest category by total profit ({format_inr(cat.iloc[0])}). Consider reviewing pricing or promotion for this category."

    # forecast / predict redirect
    if "forecast" in q or "predict" in q or "next month" in q or "next week" in q:
        return "For a full forecast with confidence ranges, head to the 'Forecasting' page — I can give you quick numbers there for revenue, profit or orders at daily, weekly or monthly granularity."

    # anomaly redirect
    if "anomaly" in q or "unusual" in q or "spike" in q or "suspicious" in q:
        return "Check the 'Anomaly Detection' page — it flags unusual days and outlier transactions using an Isolation Forest model, with an adjustable sensitivity slider."

    # fallback generic summary
    stats = compute_business_stats(scoped)
    return (
        f"Here's a quick snapshot for {scope_desc} ({period_label}): "
        f"revenue {format_inr(stats.get('total_revenue', 0))}, "
        f"profit {format_inr(stats.get('total_profit', 0))}, "
        f"{format_int(stats.get('total_orders', 0))} orders. "
        "Try asking about a specific product, category, customer, or time period — "
        "for example: \"What was my profit margin for Beverages last month?\""
    )


def _llm_answer(df: pd.DataFrame, question: str, history: list) -> str:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return None
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        stats = compute_business_stats(df)

        system_prompt = (
            "You are VyaparSaathi, an AI business analyst for a small Indian retail/MSME business. "
            "Answer the owner's question using ONLY the JSON stats summary provided below — do not "
            "invent numbers you can't derive from it. If the summary doesn't contain enough detail to "
            "answer precisely, give your best reasonable estimate and say so briefly. Keep answers short "
            "(2-5 sentences), concrete, in plain business language, and use ₹ for currency.\n\n"
            f"DATA SUMMARY:\n{json.dumps(stats, default=str)[:6000]}"
        )
        messages = [{"role": "system", "content": system_prompt}]
        for turn in history[-6:]:
            messages.append({"role": turn["role"], "content": turn["content"]})
        messages.append({"role": "user", "content": question})

        response = client.chat.completions.create(
            model="gpt-4o-mini", messages=messages, temperature=0.3, max_tokens=400,
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return None


def answer_question(df: pd.DataFrame, question: str, history: list = None) -> tuple:
    """Returns (answer_text, source)."""
    history = history or []
    if df is None or df.empty:
        return "There's no data loaded yet. Load the demo dataset or upload a CSV from the Data Management page first.", "System"

    llm_answer = _llm_answer(df, question, history)
    if llm_answer:
        return llm_answer, "AI (LLM)"
    return _rule_based_answer(df, question), "Rule-based engine"
