"""Command-line entry point for the CSV-to-SQLite analytics pipeline."""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from src.config import DEFAULT_DATA_FILE, DEFAULT_DATABASE_FILE
from src.database import write_orders
from src.metrics import calculate_kpis, transform_orders
from src.validation import validate_orders


def run_pipeline(input_path: Path, database_path: Path) -> dict:
    """Read, validate, enrich, and persist an order file."""
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    raw_orders = pd.read_csv(input_path)
    valid_orders = validate_orders(raw_orders)
    enriched_orders = transform_orders(valid_orders)
    write_orders(enriched_orders, database_path)
    return calculate_kpis(enriched_orders)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the supply-chain analytics database")
    parser.add_argument("--input", type=Path, default=DEFAULT_DATA_FILE)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE_FILE)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    pipeline_kpis = run_pipeline(arguments.input, arguments.database)
    print(
        "Pipeline complete: "
        f"{pipeline_kpis['total_orders']} orders, "
        f"{pipeline_kpis['on_time_rate']}% on time"
    )

