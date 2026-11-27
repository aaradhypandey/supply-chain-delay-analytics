"""Generate a reproducible, interview-safe synthetic order dataset."""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from src.config import DEFAULT_DATA_FILE

REGIONS = ["North", "South", "East", "West", "Central"]
CATEGORIES = {
    "Laptops": (650.0, 1800.0),
    "Monitors": (140.0, 650.0),
    "Accessories": (15.0, 180.0),
    "Servers": (1800.0, 7800.0),
    "Storage": (90.0, 1200.0),
}
SHIPPING_MODES = {
    "Standard": (5, 9),
    "Express": (2, 4),
    "Priority": (1, 3),
}


def generate_orders(output_path: Path, rows: int = 600, seed: int = 42) -> Path:
    """Write deterministic synthetic orders to ``output_path`` and return the path."""
    if rows < 1:
        raise ValueError("rows must be at least 1")

    rng = random.Random(seed)
    start_date = date(2026, 1, 1)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    records = []

    for index in range(1, rows + 1):
        order_date = start_date + timedelta(days=rng.randint(0, 180))
        category = rng.choice(list(CATEGORIES))
        region = rng.choice(REGIONS)
        shipping_mode = rng.choices(
            list(SHIPPING_MODES), weights=[0.58, 0.28, 0.14], k=1
        )[0]
        promised_days = rng.randint(*SHIPPING_MODES[shipping_mode])
        promised_date = order_date + timedelta(days=promised_days)

        delay_probability = 0.13
        delay_probability += 0.09 if region in {"East", "Central"} else 0
        delay_probability += 0.07 if shipping_mode == "Standard" else 0
        delay_probability += 0.05 if category == "Servers" else 0
        is_delayed = rng.random() < delay_probability
        delivery_offset = rng.randint(1, 5) if is_delayed else -rng.randint(0, 2)
        actual_delivery_date = promised_date + timedelta(days=delivery_offset)
        actual_delivery_date = max(actual_delivery_date, order_date + timedelta(days=1))

        low_price, high_price = CATEGORIES[category]
        unit_price = round(rng.uniform(low_price, high_price), 2)
        margin_rate = rng.uniform(0.16, 0.36)
        unit_cost = round(unit_price * (1 - margin_rate), 2)
        quantity = rng.randint(1, 12 if category != "Accessories" else 35)

        records.append(
            {
                "order_id": f"ORD-{index:05d}",
                "order_date": order_date.isoformat(),
                "promised_date": promised_date.isoformat(),
                "actual_delivery_date": actual_delivery_date.isoformat(),
                "product_category": category,
                "region": region,
                "shipping_mode": shipping_mode,
                "quantity": quantity,
                "unit_price": unit_price,
                "unit_cost": unit_cost,
            }
        )

    with output_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)

    return output_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate synthetic supply-chain orders")
    parser.add_argument("--output", type=Path, default=DEFAULT_DATA_FILE)
    parser.add_argument("--rows", type=int, default=600)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    generated_path = generate_orders(arguments.output, arguments.rows, arguments.seed)
    print(f"Generated {arguments.rows} orders at {generated_path}")

