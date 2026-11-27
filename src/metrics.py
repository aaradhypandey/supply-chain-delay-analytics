"""Reusable transformations and business KPI calculations."""

from __future__ import annotations

from typing import Dict, Union

import pandas as pd

MetricValue = Union[int, float]


def calculate_risk_score(row: pd.Series) -> float:
    """Estimate delay risk using only information known when an order is placed."""
    score = 0.08
    score += 0.14 if row["region"] in {"East", "Central"} else 0
    score += 0.12 if row["shipping_mode"] == "Standard" else 0
    score += 0.08 if row["product_category"] == "Servers" else 0
    score += 0.08 if row["quantity"] >= 10 else 0
    score += 0.07 if row["promised_lead_days"] <= 2 else 0
    return round(min(score, 0.95), 2)


def transform_orders(orders: pd.DataFrame) -> pd.DataFrame:
    """Add delivery, revenue, margin, and interpretable risk features."""
    enriched = orders.copy()
    enriched["promised_lead_days"] = (
        enriched["promised_date"] - enriched["order_date"]
    ).dt.days
    enriched["actual_lead_days"] = (
        enriched["actual_delivery_date"] - enriched["order_date"]
    ).dt.days
    enriched["delay_days"] = (
        enriched["actual_delivery_date"] - enriched["promised_date"]
    ).dt.days.clip(lower=0)
    enriched["is_on_time"] = enriched["delay_days"].eq(0)
    enriched["revenue"] = (enriched["quantity"] * enriched["unit_price"]).round(2)
    enriched["gross_margin"] = (
        enriched["quantity"] * (enriched["unit_price"] - enriched["unit_cost"])
    ).round(2)
    enriched["risk_score"] = enriched.apply(calculate_risk_score, axis=1)
    enriched["risk_band"] = pd.cut(
        enriched["risk_score"],
        bins=[-0.01, 0.19, 0.34, 1.0],
        labels=["Low", "Medium", "High"],
    ).astype(str)
    return enriched


def calculate_kpis(orders: pd.DataFrame) -> Dict[str, MetricValue]:
    """Return the headline metrics displayed in the dashboard."""
    if orders.empty:
        return {
            "total_orders": 0,
            "on_time_rate": 0.0,
            "average_delay_days": 0.0,
            "revenue": 0.0,
            "gross_margin": 0.0,
            "high_risk_orders": 0,
        }

    delayed = orders.loc[orders["delay_days"] > 0, "delay_days"]
    return {
        "total_orders": int(len(orders)),
        "on_time_rate": round(float(orders["is_on_time"].mean() * 100), 1),
        "average_delay_days": round(float(delayed.mean()), 1) if not delayed.empty else 0.0,
        "revenue": round(float(orders["revenue"].sum()), 2),
        "gross_margin": round(float(orders["gross_margin"].sum()), 2),
        "high_risk_orders": int((orders["risk_band"] == "High").sum()),
    }


def aggregate_delivery_performance(orders: pd.DataFrame, dimension: str) -> pd.DataFrame:
    """Aggregate delivery performance for a supported business dimension."""
    allowed_dimensions = {"region", "product_category", "shipping_mode"}
    if dimension not in allowed_dimensions:
        raise ValueError(f"dimension must be one of {sorted(allowed_dimensions)}")

    return (
        orders.groupby(dimension, as_index=False, observed=True)
        .agg(
            orders=("order_id", "count"),
            on_time_rate=("is_on_time", "mean"),
            average_delay_days=("delay_days", "mean"),
            revenue=("revenue", "sum"),
        )
        .assign(
            on_time_rate=lambda data: (data["on_time_rate"] * 100).round(1),
            average_delay_days=lambda data: data["average_delay_days"].round(1),
            revenue=lambda data: data["revenue"].round(2),
        )
        .sort_values("on_time_rate")
        .reset_index(drop=True)
    )

