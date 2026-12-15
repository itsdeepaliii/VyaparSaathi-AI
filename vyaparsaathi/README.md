# VyaparSaathi AI 📈

**An AI-powered business analytics & decision-support platform for Indian MSMEs.**

VyaparSaathi ("Business Companion") turns raw sales data into KPI dashboards, forecasts,
anomaly alerts, inventory guidance, and plain-language AI recommendations — built as a
runnable B.Tech final-year project prototype.

---

## ✨ Features

| Page | What it does |
|---|---|
| 🏠 Dashboard | Executive KPI cards + revenue/profit/order trend charts, with date filters |
| 📊 Sales Analytics | Product, customer and category deep-dive analysis |
| 🔮 Forecasting | Revenue/profit/order/quantity forecasts (Prophet if installed, else a statistical fallback) |
| 🚨 Anomaly Detection | Isolation Forest flags unusual days and outlier transactions |
| 📦 Inventory Intelligence | ABC (Pareto) analysis, sales velocity, dead stock, reorder sizing |
| 🤖 AI Business Insights | LLM-generated (or rule-based fallback) natural-language recommendations |
| 💬 Ask VyaparSaathi | Conversational Q&A over your own sales data |
| 🗂️ Data Management | Upload/validate/clean CSVs, load demo data, download cleaned data |
| ℹ️ About Project | Project & tech-stack overview |

The app **works immediately with zero configuration** — it auto-loads a bundled synthetic
demo dataset (2,500+ transactions over 12 months) on first launch. AI features (Insights,
Chat) work fully offline via a rule-based engine, and automatically upgrade to LLM-generated
responses if you provide an `OPENAI_API_KEY`.

---

## 🚀 Quick Start

### 1. Requirements
- Python 3.11+ (3.10 also works)

### 2. Install dependencies
```bash
cd vyaparsaathi
pip install -r requirements.txt
```

### 3. (Optional) Enable LLM-powered AI features
```bash
# macOS / Linux
export OPENAI_API_KEY="sk-..."

# Windows (PowerShell)
$env:OPENAI_API_KEY="sk-..."
```
If you skip this step, the app still works fully — "AI Business Insights" and
"Ask VyaparSaathi" automatically use a built-in rule-based engine instead.

### 4. Run the app
```bash
streamlit run app.py
```
Streamlit will open the app in your browser at `http://localhost:8501`.

That's it — the demo dataset loads automatically. To use your own data, go to
**Data Management** and upload a CSV.

---

## 📄 CSV Format (for your own data)

Your CSV needs these columns (case-insensitive, order doesn't matter):

```
date, product, category, quantity, selling_price, cost_price, customer, payment_status
```

- `date` — any common date format (auto-parsed)
- `quantity`, `selling_price`, `cost_price` — numeric
- `payment_status` — free text, e.g. Paid / Pending / Partial

The app automatically:
- Validates required columns and shows clear errors if any are missing
- Drops rows with unparseable dates or missing quantity/price
- Estimates missing `cost_price` from category-level cost ratios
- Computes `revenue = quantity × selling_price`, `cost = quantity × cost_price`,
  `profit = revenue − cost`, `profit_margin = profit / revenue`
- Lets you download the cleaned dataset as a fresh CSV

---

## 🗂️ Project Structure

```
vyaparsaathi/
├── app.py                        # Main entry point (page config, sidebar nav, routing)
├── requirements.txt
├── .streamlit/config.toml        # Theme config
├── data/
│   └── demo_data.csv             # Pre-generated 12-month synthetic demo dataset
├── utils/
│   ├── styling.py                # Design system / CSS injection
│   ├── helpers.py                # Formatting, date filters, KPI computation
│   ├── data_processor.py         # CSV validation + cleaning + derived fields
│   ├── demo_generator.py         # Synthetic demo dataset generator
│   ├── db.py                     # SQLite persistence (SQLAlchemy)
│   ├── forecasting.py            # Prophet / Holt-Winters / linear-seasonal forecasting
│   ├── anomaly.py                # Isolation Forest anomaly detection
│   ├── inventory.py              # ABC analysis, velocity, reorder logic
│   ├── insights.py               # AI business insights (LLM + rule-based fallback)
│   └── chatbot.py                # Ask VyaparSaathi conversational Q&A
└── pages_app/
    ├── dashboard.py
    ├── sales_analytics.py
    ├── forecasting_page.py
    ├── anomaly_page.py
    ├── inventory_page.py
    ├── ai_insights_page.py
    ├── chat_page.py
    ├── data_management_page.py
    └── about_page.py
```

---

## 🧠 Tech Stack

- **Frontend:** Streamlit, Plotly, custom CSS
- **Backend:** Python, Pandas, NumPy
- **Machine Learning:** scikit-learn (Isolation Forest), Prophet (optional) / statsmodels
  Holt-Winters (forecasting fallback)
- **Database:** SQLite via SQLAlchemy
- **AI:** OpenAI API (optional, via `OPENAI_API_KEY`) with a fully offline rule-based
  fallback for every AI-dependent feature

### About Prophet
Prophet is **not required**. It's listed as commented-out in `requirements.txt` because it
needs a C++ build toolchain and can be slow/finicky to install. If you do install it
(`pip install prophet`), the Forecasting page will automatically detect and use it instead
of the built-in statistical fallback — no code changes needed.

---

## ⚠️ Disclaimer

This is an academic prototype. Forecasts, anomaly flags and AI insights are statistical/
heuristic outputs meant to support — not replace — the business owner's judgement, and have
not been validated against real production financial data.
