"""Detailed comparisons across operational business dimensions."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.metrics import aggregate_delivery_performance
from src.ui import apply_sidebar_filters, load_orders, stop_if_empty

orders = load_orders()
filtered, _ = apply_sidebar_filters(orders, "performance")
stop_if_empty(filtered)

st.title("Performance Analysis")
st.caption(
    "Compare service reliability, delay severity, order volume, and revenue across business dimensions."
)

dimension_labels = {
    "region": "Region",
    "product_category": "Product category",
    "shipping_mode": "Shipping mode",
}
selected_dimension = st.radio(
    "Analysis dimension",
    options=list(dimension_labels),
    format_func=dimension_labels.get,
    horizontal=True,
)
summary = aggregate_delivery_performance(filtered, selected_dimension)

left_chart, right_chart = st.columns(2)
with left_chart:
    reliability = px.bar(
        summary,
        x=selected_dimension,
        y="on_time_rate",
        color="on_time_rate",
        range_y=[0, 100],
        color_continuous_scale=["#DC2626", "#F59E0B", "#16A34A"],
        labels={
            selected_dimension: dimension_labels[selected_dimension],
            "on_time_rate": "On-time delivery (%)",
        },
        title=f"On-time delivery by {dimension_labels[selected_dimension].lower()}",
    )
    reliability.update_layout(coloraxis_showscale=False)
    st.plotly_chart(reliability)

with right_chart:
    delay = px.scatter(
        summary,
        x="orders",
        y="average_delay_days",
        size="revenue",
        color=selected_dimension,
        hover_data=["on_time_rate", "revenue"],
        labels={
            "orders": "Order volume",
            "average_delay_days": "Average delay (days)",
            selected_dimension: dimension_labels[selected_dimension],
        },
        title="Delay severity versus order volume",
    )
    st.plotly_chart(delay)

st.subheader("Performance table")
display_summary = summary.rename(
    columns={
        selected_dimension: dimension_labels[selected_dimension],
        "orders": "Orders",
        "on_time_rate": "On-time delivery (%)",
        "average_delay_days": "Average delay (days)",
        "revenue": "Revenue ($)",
    }
)
st.dataframe(
    display_summary,
    width="stretch",
    hide_index=True,
    column_config={
        "On-time delivery (%)": st.column_config.ProgressColumn(
            "On-time delivery (%)", min_value=0, max_value=100, format="%.1f%%"
        ),
        "Revenue ($)": st.column_config.NumberColumn("Revenue ($)", format="$%.2f"),
    },
)

best = summary.loc[summary["on_time_rate"].idxmax()]
worst = summary.loc[summary["on_time_rate"].idxmin()]
st.subheader("What the comparison shows")
st.write(
    f"{best[selected_dimension]} leads with {best['on_time_rate']:.1f}% on-time delivery, "
    f"while {worst[selected_dimension]} is lowest at {worst['on_time_rate']:.1f}%. "
    "Use this gap to focus root-cause analysis and operational follow-up."
)

