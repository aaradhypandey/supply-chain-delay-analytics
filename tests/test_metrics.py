import pandas as pd

from src.metrics import calculate_kpis, transform_orders


def sample_orders():
    return pd.DataFrame(
        [
            {
                "order_id": "ORD-1",
                "order_date": pd.Timestamp("2026-01-01"),
                "promised_date": pd.Timestamp("2026-01-05"),
                "actual_delivery_date": pd.Timestamp("2026-01-05"),
                "product_category": "Laptops",
                "region": "South",
                "shipping_mode": "Express",
                "quantity": 2,
                "unit_price": 1000.0,
                "unit_cost": 750.0,
            },
            {
                "order_id": "ORD-2",
                "order_date": pd.Timestamp("2026-01-02"),
                "promised_date": pd.Timestamp("2026-01-06"),
                "actual_delivery_date": pd.Timestamp("2026-01-09"),
                "product_category": "Servers",
                "region": "East",
                "shipping_mode": "Standard",
                "quantity": 10,
                "unit_price": 2000.0,
                "unit_cost": 1500.0,
            },
        ]
    )


def test_transform_calculates_delivery_and_financial_fields():
    result = transform_orders(sample_orders())
    assert result["delay_days"].tolist() == [0, 3]
    assert result["is_on_time"].tolist() == [True, False]
    assert result["revenue"].tolist() == [2000.0, 20000.0]
    assert result.loc[1, "risk_band"] == "High"


def test_kpis_use_delay_average_for_late_orders_only():
    result = calculate_kpis(transform_orders(sample_orders()))
    assert result["total_orders"] == 2
    assert result["on_time_rate"] == 50.0
    assert result["average_delay_days"] == 3.0
    assert result["revenue"] == 22000.0


def test_empty_kpis_are_safe_for_dashboard_filters():
    result = calculate_kpis(pd.DataFrame())
    assert result["total_orders"] == 0
    assert result["on_time_rate"] == 0.0

