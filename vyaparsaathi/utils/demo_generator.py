"""
Generates a realistic 12-month synthetic sales dataset for an Indian MSME
kirana/general-store style business: seasonality, product popularity,
price variation, customer variation, occasional anomalies and a mild
year-long growth trend.

Run directly to (re)write data/demo_data.csv:
    python -m utils.demo_generator
"""

import numpy as np
import pandas as pd

RNG_SEED = 42

# category -> (products, base_price_range, base_margin_range)
CATALOG = {
    "Grocery Staples": {
        "products": ["Rice (5kg)", "Wheat Flour (5kg)", "Cooking Oil (1L)", "Sugar (1kg)", "Pulses (1kg)"],
        "price_range": (65, 480),
        "margin_range": (0.06, 0.14),
        "popularity": 1.6,
        "season": {  # month -> multiplier
            10: 1.3, 11: 1.35, 1: 1.15, 6: 0.9, 7: 0.9,
        },
    },
    "Beverages": {
        "products": ["Tea (250g)", "Coffee (200g)", "Soft Drinks (1L)"],
        "price_range": (40, 140),
        "margin_range": (0.15, 0.28),
        "popularity": 1.3,
        "season": {4: 1.2, 5: 1.5, 6: 1.4, 12: 1.25, 1: 1.2},  # cold drinks in summer, tea/coffee in winter
    },
    "Snacks & Food": {
        "products": ["Biscuits (Pack)", "Snacks (Namkeen 200g)"],
        "price_range": (20, 90),
        "margin_range": (0.18, 0.3),
        "popularity": 1.5,
        "season": {10: 1.4, 11: 1.3, 8: 1.15},
    },
    "Personal Care": {
        "products": ["Soap (Pack of 4)", "Shampoo (200ml)", "Toothpaste (150g)"],
        "price_range": (35, 220),
        "margin_range": (0.2, 0.35),
        "popularity": 1.1,
        "season": {10: 1.2, 11: 1.15},
    },
    "Household": {
        "products": ["Detergent (1kg)", "Household Items (Misc)"],
        "price_range": (60, 260),
        "margin_range": (0.15, 0.27),
        "popularity": 0.9,
        "season": {3: 1.2, 10: 1.25},  # spring/festive cleaning
    },
    "Dairy": {
        "products": ["Milk (1L)"],
        "price_range": (28, 32),
        "margin_range": (0.05, 0.09),
        "popularity": 1.8,
        "season": {},
    },
    "Stationery": {
        "products": ["Stationery (Assorted)"],
        "price_range": (15, 150),
        "margin_range": (0.2, 0.4),
        "popularity": 0.7,
        "season": {6: 1.8, 4: 1.4, 5: 1.3},  # school reopening season
    },
}

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh", "Krishna",
    "Ishaan", "Rohan", "Kabir", "Ananya", "Diya", "Saanvi", "Aadhya", "Myra",
    "Anika", "Pari", "Riya", "Isha", "Neha", "Pooja", "Kavya", "Meera",
    "Rajesh", "Suresh", "Ramesh", "Mahesh", "Sunita", "Geeta", "Anita", "Kiran",
    "Manoj", "Sanjay", "Deepak", "Vikram", "Rakesh", "Amit", "Priya", "Nisha",
]
LAST_NAMES = [
    "Sharma", "Verma", "Gupta", "Singh", "Kumar", "Patel", "Reddy", "Nair",
    "Iyer", "Rao", "Mehta", "Shah", "Joshi", "Chauhan", "Malhotra", "Kapoor",
    "Agarwal", "Bansal", "Chopra", "Desai", "Pillai", "Menon", "Yadav", "Mishra",
]

PAYMENT_STATUSES = ["Paid", "Pending", "Partial"]
PAYMENT_WEIGHTS = [0.76, 0.14, 0.10]


def _build_customer_pool(rng, n=220):
    names = set()
    while len(names) < n:
        names.add(f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}")
    return list(names)


def _flatten_products():
    rows = []
    for category, meta in CATALOG.items():
        for product in meta["products"]:
            rows.append({"category": category, "product": product, "meta": meta})
    return rows


def generate_demo_data(n_target: int = 2200, seed: int = RNG_SEED) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    customers = _build_customer_pool(rng)
    products = _flatten_products()

    # fixed per-product base price / margin so prices are stable across the year
    product_price = {}
    product_margin = {}
    for p in products:
        lo, hi = p["meta"]["price_range"]
        product_price[p["product"]] = rng.uniform(lo, hi)
        mlo, mhi = p["meta"]["margin_range"]
        product_margin[p["product"]] = rng.uniform(mlo, mhi)

    end_date = pd.Timestamp.today().normalize()
    start_date = end_date - pd.Timedelta(days=364)
    all_days = pd.date_range(start_date, end_date, freq="D")

    # target ~n_target/365 transactions/day on average, with growth trend
    base_daily = n_target / len(all_days)

    anomaly_days = set(rng.choice(len(all_days), size=18, replace=False).tolist())

    records = []
    for i, day in enumerate(all_days):
        growth_factor = 0.75 + 0.5 * (i / len(all_days))  # gentle YoY growth ~ +50% by year end
        weekday_factor = 1.25 if day.weekday() in (5, 6) else 1.0  # weekend bump
        month = day.month

        day_multiplier = growth_factor * weekday_factor
        n_txns = rng.poisson(max(base_daily * day_multiplier, 1))

        if i in anomaly_days:
            if rng.random() < 0.6:
                n_txns = int(n_txns * rng.uniform(2.5, 4.0)) + 5   # spike: festival rush / bulk order
            else:
                n_txns = max(int(n_txns * rng.uniform(0.05, 0.2)), 0)  # drop: shop closed / stockout

        for _ in range(n_txns):
            # weighted product choice using popularity * seasonal multiplier
            weights = []
            for p in products:
                season_mult = p["meta"]["season"].get(month, 1.0)
                weights.append(p["meta"]["popularity"] * season_mult)
            weights = np.array(weights) / sum(weights)
            chosen = products[rng.choice(len(products), p=weights)]
            product = chosen["product"]
            category = chosen["category"]

            base_price = product_price[product]
            price_noise = rng.uniform(0.94, 1.06)
            # occasional promotional discount
            if rng.random() < 0.06:
                price_noise *= rng.uniform(0.8, 0.92)
            selling_price = round(base_price * price_noise, 2)

            margin = product_margin[product]
            cost_price = round(selling_price * (1 - margin), 2)

            quantity = int(np.clip(rng.poisson(3) + 1, 1, 25))
            if i in anomaly_days and rng.random() < 0.3:
                quantity = int(quantity * rng.uniform(3, 6))  # bulk anomaly at line level

            customer = rng.choice(customers)
            payment_status = rng.choice(PAYMENT_STATUSES, p=PAYMENT_WEIGHTS)

            records.append({
                "date": day.strftime("%Y-%m-%d"),
                "product": product,
                "category": category,
                "quantity": quantity,
                "selling_price": selling_price,
                "cost_price": cost_price,
                "customer": customer,
                "payment_status": payment_status,
            })

    df = pd.DataFrame(records)
    return df


if __name__ == "__main__":
    import os
    df = generate_demo_data()
    out_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "demo_data.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df):,} rows to {out_path}")
