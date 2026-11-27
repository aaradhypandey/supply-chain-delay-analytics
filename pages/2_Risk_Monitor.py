"""Operational queue for transparent delay-risk prioritization."""

from __future__ import annotations

import plotly.express as px
import streamlit as st

from src.ui import apply_sidebar_filters, compact_currency, load_orders, stop_if_empty

orders = load_orders()
filtered, _ = apply_sidebar_filters(orders, "risk")
stop_if_empty(filtered)

st.title("Risk Monitor")
st.caption("Prioritize operational review using explainable order-time risk signals.")

risk_choice = st.segmented_control(
    "Risk bands",
    options=["All", "High", "Medium", "Low"],
    default="All",
)
risk_orders = filtered if risk_choice == "All" else filtered[filtered["risk_band"] == risk_choice]
stop_if_empty(risk_orders)

high_risk = risk_orders[risk_orders["risk_band"] == "High"]
metric_columns = st.columns(4)
metric_columns[0].metric("Orders in queue", f"{len(risk_orders):,}")
metric_columns[1].metric("High-risk orders", f"{len(high_risk):,}")
metric_columns[2].metric("Revenue represented", compact_currency(risk_orders["revenue"].sum()))
metric_columns[3].metric("Average risk score", f"{risk_orders['risk_score'].mean():.2f}")

chart_left, chart_right = st.columns(2)
with chart_left:
    distribution = (
        risk_orders.groupby("risk_band", as_index=False, observed=True)
        .agg(orders=("order_id", "count"))
        .sort_values("risk_band")
    )
    figure = px.bar(
        distribution,
        x="risk_band",
        y="orders",
        color="risk_band",
        color_discrete_map={"Low": "#16A34A", "Medium": "#F59E0B", "High": "#DC2626"},
        category_orders={"risk_band": ["Low", "Medium", "High"]},
        labels={"risk_band": "Risk band", "orders": "Orders"},
        title="Risk distribution",
    )
    figure.update_layout(showlegend=False)
    st.plotly_chart(figure)

with chart_right:
    figure = px.scatter(
        risk_orders,
        x="revenue",
        y="risk_score",
        color="risk_band",
        size="quantity",
        hover_name="order_id",
        hover_data=["region", "product_category", "shipping_mode"],
        color_discrete_map={"Low": "#16A34A", "Medium": "#F59E0B", "High": "#DC2626"},
        labels={"revenue": "Order revenue ($)", "risk_score": "Risk score"},
        title="Risk versus order value",
    )
    st.plotly_chart(figure)

st.subheader("Prioritized review queue")
review_columns = [
    "order_id",
    "order_date",
    "region",
    "product_category",
    "shipping_mode",
    "quantity",
    "revenue",
    "risk_score",
    "risk_band",
    "delay_days",
]
priority_orders = risk_orders.sort_values(
    ["risk_score", "revenue"], ascending=[False, False]
)[review_columns]
st.dataframe(
    priority_orders.head(100),
    width="stretch",
    hide_index=True,
    column_config={
        "risk_score": st.column_config.ProgressColumn(
            "Risk score", min_value=0.0, max_value=1.0, format="%.2f"
        ),
        "order_date": st.column_config.DateColumn("Order date", format="YYYY-MM-DD"),
        "revenue": st.column_config.NumberColumn("Revenue", format="$%.2f"),
    },
)
st.download_button(
    "Download filtered risk queue",
    data=priority_orders.to_csv(index=False).encode("utf-8"),
    file_name="supply_chain_risk_queue.csv",
    mime="text/csv",
)

with st.expander("Risk methodology and limitations"):
    st.write(
        "The score uses only information available when an order is placed: destination region, "
        "shipping mode, product category, quantity, and promised lead time. Higher weights reflect "
        "operational patterns built into the synthetic data generator. Actual delivery outcomes are "
        "not inputs, which avoids target leakage."
    )
    st.write(
        "This is an explainable prioritization rule—not a trained predictive model. Production use "
        "would require historical real-world data, calibration, threshold evaluation, drift checks, "
        "and monitoring for unequal performance across business segments."
    )

