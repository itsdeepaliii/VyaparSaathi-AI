"""
Lightweight SQLite persistence via SQLAlchemy.

Two tables:
    sales_data       -- the currently active cleaned dataset
    dataset_history   -- metadata log of loads/uploads (for the Data
                          Management page's "recent activity" list)
"""

import os
import datetime as dt

import pandas as pd
from sqlalchemy import (
    create_engine, MetaData, Table, Column, Integer, String, Float, DateTime, text
)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "vyaparsaathi.db")
ENGINE = create_engine(f"sqlite:///{DB_PATH}", future=True)
_metadata = MetaData()

dataset_history = Table(
    "dataset_history", _metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("source", String(50)),
    Column("filename", String(255)),
    Column("rows", Integer),
    Column("loaded_at", DateTime),
)


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    _metadata.create_all(ENGINE)


def save_dataset(df: pd.DataFrame, source: str, filename: str = ""):
    """Persist the cleaned dataframe as the active dataset and log it."""
    init_db()
    with ENGINE.begin() as conn:
        df.to_sql("sales_data", conn, if_exists="replace", index=False)
        conn.execute(
            dataset_history.insert().values(
                source=source, filename=filename, rows=len(df), loaded_at=dt.datetime.now()
            )
        )


def load_active_dataset():
    init_db()
    try:
        with ENGINE.connect() as conn:
            df = pd.read_sql("SELECT * FROM sales_data", conn, parse_dates=["date"])
        return df if not df.empty else None
    except Exception:
        return None


def get_history(limit: int = 10):
    init_db()
    with ENGINE.connect() as conn:
        try:
            df = pd.read_sql(
                text(f"SELECT * FROM dataset_history ORDER BY id DESC LIMIT {limit}"), conn
            )
        except Exception:
            df = pd.DataFrame()
    return df


def clear_all():
    init_db()
    with ENGINE.begin() as conn:
        conn.execute(text("DROP TABLE IF EXISTS sales_data"))
        conn.execute(text("DELETE FROM dataset_history"))
