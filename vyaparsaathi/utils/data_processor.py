"""
Data validation & cleaning pipeline.

Expected raw columns:
    date, product, category, quantity, selling_price, cost_price,
    customer, payment_status

Produces derived columns:
    revenue, cost, profit, profit_margin
"""

import pandas as pd
import numpy as np

REQUIRED_COLUMNS = [
    "date", "product", "category", "quantity",
    "selling_price", "cost_price", "customer", "payment_status",
]


class ValidationResult:
    def __init__(self):
        self.is_valid = True
        self.errors = []
        self.warnings = []
        self.cleaning_log = []


def validate_columns(df: pd.DataFrame) -> ValidationResult:
    result = ValidationResult()
    df_cols_lower = {c.strip().lower(): c for c in df.columns}
    missing = [c for c in REQUIRED_COLUMNS if c not in df_cols_lower]
    if missing:
        result.is_valid = False
        result.errors.append(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected columns are: {', '.join(REQUIRED_COLUMNS)}."
        )
    return result


def clean_and_enrich(df: pd.DataFrame):
    """Returns (cleaned_df, ValidationResult)."""
    result = ValidationResult()
    df = df.copy()

    # normalize column names (case/whitespace tolerant)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

    col_check = validate_columns(df)
    if not col_check.is_valid:
        return None, col_check

    df = df[REQUIRED_COLUMNS].copy()
    original_len = len(df)

    # --- date ---
    df["date"] = pd.to_datetime(df["date"], errors="coerce", dayfirst=False)
    bad_dates = df["date"].isna().sum()
    if bad_dates:
        result.cleaning_log.append(f"Removed {bad_dates} row(s) with unparseable dates.")
        df = df[df["date"].notna()]

    # --- text fields ---
    df["product"] = df["product"].astype(str).str.strip()
    df["category"] = df["category"].astype(str).str.strip()
    missing_customer = df["customer"].isna().sum()
    df["customer"] = df["customer"].fillna("Unknown").astype(str).str.strip()
    df.loc[df["customer"].isin(["", "nan", "None"]), "customer"] = "Unknown"
    if missing_customer:
        result.cleaning_log.append(f"Filled {missing_customer} missing customer name(s) with 'Unknown'.")

    missing_status = df["payment_status"].isna().sum()
    df["payment_status"] = df["payment_status"].fillna("Unknown").astype(str).str.strip().str.title()
    if missing_status:
        result.cleaning_log.append(f"Filled {missing_status} missing payment status value(s) with 'Unknown'.")

    # --- numeric fields ---
    for col in ["quantity", "selling_price", "cost_price"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    missing_qty = df["quantity"].isna().sum()
    missing_price = df["selling_price"].isna().sum()
    if missing_qty or missing_price:
        result.cleaning_log.append(
            f"Removed {int(((df['quantity'].isna()) | (df['selling_price'].isna())).sum())} "
            f"row(s) with missing quantity/selling price (cannot compute revenue)."
        )
    df = df[df["quantity"].notna() & df["selling_price"].notna()]

    # cost_price missing -> fill with category median cost ratio, else 60% of selling price
    missing_cost = df["cost_price"].isna().sum()
    if missing_cost:
        cat_ratio = (df["cost_price"] / df["selling_price"]).groupby(df["category"]).median()
        overall_ratio = (df["cost_price"] / df["selling_price"]).median()
        overall_ratio = 0.6 if pd.isna(overall_ratio) else overall_ratio

        def fill_cost(row):
            if pd.notna(row["cost_price"]):
                return row["cost_price"]
            ratio = cat_ratio.get(row["category"], np.nan)
            ratio = overall_ratio if pd.isna(ratio) else ratio
            return round(row["selling_price"] * ratio, 2)

        df["cost_price"] = df.apply(fill_cost, axis=1)
        result.cleaning_log.append(
            f"Estimated {missing_cost} missing cost price value(s) from category cost ratios."
        )

    # --- invalid numeric values ---
    invalid_mask = (df["quantity"] <= 0) | (df["selling_price"] <= 0) | (df["cost_price"] < 0)
    n_invalid = invalid_mask.sum()
    if n_invalid:
        result.cleaning_log.append(f"Removed {n_invalid} row(s) with non-positive quantity/price.")
        df = df[~invalid_mask]

    # --- duplicates ---
    n_dupes = df.duplicated().sum()
    if n_dupes:
        df = df.drop_duplicates()
        result.cleaning_log.append(f"Removed {n_dupes} exact duplicate row(s).")

    if df.empty:
        result.is_valid = False
        result.errors.append("No valid rows remained after cleaning. Please check your file.")
        return None, result

    # --- derived fields ---
    df["revenue"] = df["quantity"] * df["selling_price"]
    df["cost"] = df["quantity"] * df["cost_price"]
    df["profit"] = df["revenue"] - df["cost"]
    df["profit_margin"] = np.where(df["revenue"] > 0, df["profit"] / df["revenue"], 0.0)

    df = df.sort_values("date").reset_index(drop=True)

    kept = len(df)
    result.warnings.append(
        f"Kept {kept:,} of {original_len:,} uploaded rows ({original_len - kept:,} removed/adjusted)."
    )
    return df, result


def dataframe_from_upload(uploaded_file):
    try:
        df = pd.read_csv(uploaded_file)
    except Exception as e:
        r = ValidationResult()
        r.is_valid = False
        r.errors.append(f"Could not read CSV file: {e}")
        return None, r
    return clean_and_enrich(df)
