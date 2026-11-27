"""Interactive Streamlit dashboard for supply-chain delivery analytics."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.config import DEFAULT_DATA_FILE, DEFAULT_DATABASE_FILE
from src.database import read_orders
from src.metrics import aggregate_delivery_performance, calculate_kpis
from src.pipeline import run_pipeline

st.set_page_config(
    page_title="Supply Chain Control Tower",
    page_icon="📦",
    layout="wide",
)


def compact_currency(value: float) -> str:
    """Format large currency values so KPI cards remain readable."""
    if abs(value) >= 1_000_000:
        return f"${value / 1_000_000:.2f}M"
    if abs(value) >= 1_000:
        return f"${value / 1_000:.1f}K"
    return f"${value:,.0f}"


@st.cache_data
def load_orders():
    if not DEFAULT_DATABASE_FILE.exists():
        run_pipeline(DEFAULT_DATA_FILE, DEFAULT_DATABASE_FILE)
    return read_orders(DEFAULT_DATABASE_FILE)


orders = load_orders()

st.title("Supply Chain Control Tower")
st.caption(
    "Monitor delivery reliability, identify operational bottlenecks, and prioritize at-risk orders."
)

with st.sidebar:
    st.header("Filters")
    selected_regions = st.multiselect(
        "Region", sorted(orders["region"].unique()), default=sorted(orders["region"].unique())
    )
    selected_categories = st.multiselect(
        "Product category",
        sorted(orders["product_category"].unique()),
        default=sorted(orders["product_category"].unique()),
    )
    selected_modes = st.multiselect(
        "Shipping mode",
        sorted(orders["shipping_mode"].unique()),
        default=sorted(orders["shipping_mode"].unique()),
    )
    st.divider()
    st.caption("Dataset: deterministic synthetic orders. No customer data or API keys are used.")

filtered = orders[
    orders["region"].isin(selected_regions)
    & orders["product_category"].isin(selected_categories)
    & orders["shipping_mode"].isin(selected_modes)
]
kpis = calculate_kpis(filtered)

if filtered.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

metric_columns = st.columns(5)
metric_columns[0].metric("Orders", f"{kpis['total_orders']:,}")
metric_columns[1].metric("On-time delivery", f"{kpis['on_time_rate']:.1f}%")
metric_columns[2].metric("Avg. delay when late", f"{kpis['average_delay_days']:.1f} days")
metric_columns[3].metric("Revenue", compact_currency(float(kpis["revenue"])))
metric_columns[4].metric("High-risk orders", f"{kpis['high_risk_orders']:,}")

st.subheader("Where delivery performance needs attention")
region_summary = aggregate_delivery_performance(filtered, "region")
category_summary = aggregate_delivery_performance(filtered, "product_category")

chart_left, chart_right = st.columns(2)
with chart_left:
    figure = px.bar(
        region_summary,
        x="region",
        y="on_time_rate",
        color="on_time_rate",
        color_continuous_scale=["#DC2626", "#F59E0B", "#16A34A"],
        range_y=[0, 100],
        labels={"region": "Region", "on_time_rate": "On-time delivery (%)"},
        title="On-time delivery by region",
    )
    figure.update_layout(coloraxis_showscale=False)
    st.plotly_chart(figure, use_container_width=True)

with chart_right:
    figure = px.bar(
        category_summary,
        x="product_category",
        y="average_delay_days",
        color="average_delay_days",
        color_continuous_scale="OrRd",
        labels={
            "product_category": "Product category",
            "average_delay_days": "Average delay (days)",
        },
        title="Average delay by product category",
    )
    figure.update_layout(coloraxis_showscale=False)
    st.plotly_chart(figure, use_container_width=True)

monthly = (
    filtered.assign(month=filtered["order_date"].dt.to_period("M").astype(str))
    .groupby("month", as_index=False)
    .agg(orders=("order_id", "count"), on_time_rate=("is_on_time", "mean"))
)
monthly["on_time_rate"] = (monthly["on_time_rate"] * 100).round(1)
trend = px.line(
    monthly,
    x="month",
    y="on_time_rate",
    markers=True,
    range_y=[0, 100],
    labels={"month": "Order month", "on_time_rate": "On-time delivery (%)"},
    title="Monthly delivery reliability",
)
trend.update_traces(line_color="#2563EB")
st.plotly_chart(trend, use_container_width=True)

st.subheader("Orders to review")
review_columns = [
    "order_id",
    "order_date",
    "region",
    "product_category",
    "shipping_mode",
    "quantity",
    "risk_score",
    "risk_band",
    "delay_days",
]
priority_orders = filtered.sort_values(
    ["risk_score", "delay_days"], ascending=[False, False]
)[review_columns].head(20)
st.dataframe(
    priority_orders,
    use_container_width=True,
    hide_index=True,
    column_config={
        "risk_score": st.column_config.ProgressColumn(
            "Risk score", min_value=0.0, max_value=1.0, format="%.2f"
        ),
        "order_date": st.column_config.DateColumn("Order date", format="YYYY-MM-DD"),
    },
)

with st.expander("How the risk flag works"):
    st.write(
        "The transparent rules use only fields available at order time: destination region, "
        "shipping mode, product category, quantity, and promised lead time. The score is an "
        "operational prioritization aid, not a trained predictive model."
    )

