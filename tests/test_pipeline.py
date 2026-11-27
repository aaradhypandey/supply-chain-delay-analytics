import sqlite3

from src.data_generator import generate_orders
from src.database import read_orders
from src.pipeline import run_pipeline


def test_pipeline_builds_queryable_database(tmp_path):
    csv_path = generate_orders(tmp_path / "orders.csv", rows=25, seed=7)
    database_path = tmp_path / "analytics.db"

    kpis = run_pipeline(csv_path, database_path)
    stored_orders = read_orders(database_path)

    assert kpis["total_orders"] == 25
    assert len(stored_orders) == 25
    assert {"delay_days", "risk_score", "gross_margin"}.issubset(stored_orders.columns)

    with sqlite3.connect(database_path) as connection:
        regions = connection.execute(
            "SELECT COUNT(*) FROM regional_delivery_performance"
        ).fetchone()[0]
    assert regions > 0

