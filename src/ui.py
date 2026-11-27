"""Shared Streamlit data loading, filtering, and display helpers."""

from __future__ import annotations

from typing import Tuple

import pandas as pd
import streamlit as st

from src.config import DEFAULT_DATA_FILE, DEFAULT_DATABASE_FILE
from src.database import read_orders
from src.pipeline import run_pipeline


@st.cache_data
def load_orders() -> pd.DataFrame:
    """Load the analytics store, building it from the sample CSV when needed."""
    if not DEFAULT_DATABASE_FILE.exists():
        run_pipeline(DEFAULT_DATA_FILE, DEFAULT_DATABASE_FILE)
    return read_orders(DEFAULT_DATABASE_FILE)


def compact_currency(value: float) -> str:
    """Format large currency values so KPI cards remain readable."""
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:,.0f}"


def apply_sidebar_filters(
    orders: pd.DataFrame, key_prefix: str
) -> Tuple[pd.DataFrame, Tuple[pd.Timestamp, pd.Timestamp]]:
    """Render consistent business filters and return the selected order subset."""
    st.sidebar.header("Filters")
    selected_regions = st.sidebar.multiselect(
        "Region",
        sorted(orders["region"].unique()),
        default=sorted(orders["region"].unique()),
        key=f"{key_prefix}_regions",
    )
    selected_categories = st.sidebar.multiselect(
        "Product category",
        sorted(orders["product_category"].unique()),
        default=sorted(orders["product_category"].unique()),
        key=f"{key_prefix}_categories",
    )
    selected_modes = st.sidebar.multiselect(
        "Shipping mode",
        sorted(orders["shipping_mode"].unique()),
        default=sorted(orders["shipping_mode"].unique()),
        key=f"{key_prefix}_modes",
    )

    minimum_date = orders["order_date"].min().date()
    maximum_date = orders["order_date"].max().date()
    selected_dates = st.sidebar.date_input(
        "Order date range",
        value=(minimum_date, maximum_date),
        min_value=minimum_date,
        max_value=maximum_date,
        key=f"{key_prefix}_dates",
    )
    if len(selected_dates) == 2:
        start_date, end_date = selected_dates
    else:
        start_date = end_date = selected_dates[0]

    filtered = orders[
        orders["region"].isin(selected_regions)
        & orders["product_category"].isin(selected_categories)
        & orders["shipping_mode"].isin(selected_modes)
        & orders["order_date"].dt.date.between(start_date, end_date)
    ]

    st.sidebar.divider()
    st.sidebar.caption(
        "Dataset: deterministic synthetic orders. No customer data or API keys are used."
    )
    return filtered, (pd.Timestamp(start_date), pd.Timestamp(end_date))


def stop_if_empty(orders: pd.DataFrame) -> None:
    """Stop a page gracefully when its filters select no orders."""
    if orders.empty:
        st.warning("No orders match the selected filters. Adjust the sidebar selections.")
        st.stop()

