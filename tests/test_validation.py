import pandas as pd
import pytest

from src.validation import DataValidationError, validate_orders


def valid_frame():
    return pd.DataFrame(
        [
            {
                "order_id": "ORD-1",
                "order_date": "2026-01-01",
                "promised_date": "2026-01-05",
                "actual_delivery_date": "2026-01-06",
                "product_category": "Laptops",
                "region": "South",
                "shipping_mode": "Standard",
                "quantity": 2,
                "unit_price": 1000,
                "unit_cost": 750,
            }
        ]
    )


def test_validation_types_dates():
    result = validate_orders(valid_frame())
    assert pd.api.types.is_datetime64_any_dtype(result["order_date"])


def test_validation_rejects_missing_column():
    frame = valid_frame().drop(columns="region")
    with pytest.raises(DataValidationError, match="Missing required columns"):
        validate_orders(frame)


def test_validation_rejects_duplicate_order_ids():
    frame = pd.concat([valid_frame(), valid_frame()], ignore_index=True)
    with pytest.raises(DataValidationError, match="unique"):
        validate_orders(frame)

