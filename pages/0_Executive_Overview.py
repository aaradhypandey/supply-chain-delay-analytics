"""Executive overview page for the supply-chain control tower."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.metrics import aggregate_delivery_performance, calculate_kpis
from src.ui import apply_sidebar_filters, compact_currency, load_orders, stop_if_empty

orders = load_orders()
filtered, selected_dates = apply_sidebar_filters(orders, "overview")
stop_if_empty(filtered)

st.title("Supply Chain Control Tower")
st.caption(
    "Executive Overview · Monitor delivery reliability, financial value, and operational risk."
)
kpis = calculate_kpis(filtered)

metric_columns = st.columns(5)
metric_columns[0].metric("Orders", f"{kpis['total_orders']:,}")
metric_columns[1].metric("On-time delivery", f"{kpis['on_time_rate']:.1f}%")
metric_columns[2].metric("Avg. delay when late", f"{kpis['average_delay_days']:.1f} days")
metric_columns[3].metric("Revenue", compact_currency(float(kpis["revenue"])))
metric_columns[4].metric("High-risk orders", f"{kpis['high_risk_orders']:,}")

st.caption(
    f"Reporting period: {selected_dates[0].date():%d %b %Y} to "
    f"{selected_dates[1].date():%d %b %Y}"
)

st.subheader("Delivery health at a glance")
region_summary = aggregate_delivery_performance(filtered, "region")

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
    st.plotly_chart(figure)

with chart_right:
    risk_distribution = (
        filtered.groupby("risk_band", as_index=False, observed=True)
        .agg(orders=("order_id", "count"))
        .sort_values("risk_band")
    )
    figure = px.pie(
        risk_distribution,
        names="risk_band",
        values="orders",
        color="risk_band",
        color_discrete_map={"Low": "#16A34A", "Medium": "#F59E0B", "High": "#DC2626"},
        category_orders={"risk_band": ["Low", "Medium", "High"]},
        title="Order risk mix",
        hole=0.55,
    )
    st.plotly_chart(figure)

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
st.plotly_chart(trend)

worst_region = region_summary.iloc[0]
delayed_share = 100 - kpis["on_time_rate"]
st.subheader("Executive observations")
st.markdown(
    f"- **{worst_region['region']}** has the lowest on-time rate at "
    f"**{worst_region['on_time_rate']:.1f}%** in the selected period.\n"
    f"- **{delayed_share:.1f}%** of selected orders arrived after their promised date.\n"
    f"- **{kpis['high_risk_orders']:,}** orders meet the transparent high-risk threshold."
)

st.info("Use the page navigation to open Performance Analysis and Risk Monitor.")

