"""SQLite persistence for cleaned orders and reusable analytics views."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


def write_orders(orders: pd.DataFrame, database_path: Path) -> None:
    """Atomically replace the analytics table and rebuild its SQL views."""
    database_path.parent.mkdir(parents=True, exist_ok=True)
    database_orders = orders.copy()
    for column in ["order_date", "promised_date", "actual_delivery_date"]:
        database_orders[column] = database_orders[column].dt.strftime("%Y-%m-%d")
    database_orders["is_on_time"] = database_orders["is_on_time"].astype(int)

    with sqlite3.connect(database_path) as connection:
        database_orders.to_sql("orders", connection, if_exists="replace", index=False)
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_orders_id ON orders(order_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_orders_region ON orders(region)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date)")
        connection.execute("DROP VIEW IF EXISTS regional_delivery_performance")
        connection.execute(
            """
            CREATE VIEW regional_delivery_performance AS
            SELECT
                region,
                COUNT(*) AS total_orders,
                ROUND(100.0 * AVG(is_on_time), 1) AS on_time_rate,
                ROUND(AVG(delay_days), 1) AS average_delay_days,
                ROUND(SUM(revenue), 2) AS revenue
            FROM orders
            GROUP BY region
            """
        )


def read_orders(database_path: Path) -> pd.DataFrame:
    """Read the analytics table and restore expected Python data types."""
    if not database_path.exists():
        raise FileNotFoundError(f"Database not found: {database_path}")
    with sqlite3.connect(database_path) as connection:
        orders = pd.read_sql_query("SELECT * FROM orders", connection)
    for column in ["order_date", "promised_date", "actual_delivery_date"]:
        orders[column] = pd.to_datetime(orders[column])
    orders["is_on_time"] = orders["is_on_time"].astype(bool)
    return orders

