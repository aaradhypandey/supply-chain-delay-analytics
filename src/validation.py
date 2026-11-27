"""Input validation with errors that are useful to data operators."""

from __future__ import annotations

import pandas as pd

from src.config import REQUIRED_COLUMNS


class DataValidationError(ValueError):
    """Raised when an order file fails a business or schema rule."""


def validate_orders(frame: pd.DataFrame) -> pd.DataFrame:
    """Validate and type an order dataframe without modifying the caller's object."""
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise DataValidationError(f"Missing required columns: {', '.join(sorted(missing))}")

    orders = frame.copy()
    if orders.empty:
        raise DataValidationError("The order file contains no rows")
    if orders["order_id"].isna().any() or orders["order_id"].duplicated().any():
        raise DataValidationError("order_id values must be present and unique")

    date_columns = ["order_date", "promised_date", "actual_delivery_date"]
    for column in date_columns:
        try:
            orders[column] = pd.to_datetime(orders[column], errors="raise")
        except (ValueError, TypeError) as exc:
            raise DataValidationError(f"Invalid date found in {column}") from exc

    numeric_columns = ["quantity", "unit_price", "unit_cost"]
    for column in numeric_columns:
        orders[column] = pd.to_numeric(orders[column], errors="coerce")
        if orders[column].isna().any():
            raise DataValidationError(f"Non-numeric value found in {column}")
        if (orders[column] <= 0).any():
            raise DataValidationError(f"{column} values must be greater than zero")

    if (orders["promised_date"] < orders["order_date"]).any():
        raise DataValidationError("promised_date cannot be earlier than order_date")
    if (orders["actual_delivery_date"] < orders["order_date"]).any():
        raise DataValidationError("actual_delivery_date cannot be earlier than order_date")

    return orders

