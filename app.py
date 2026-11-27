"""Application entry point and explicit multipage navigation."""

from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="Supply Chain Control Tower", page_icon="📦", layout="wide")

navigation = st.navigation(
    [
        st.Page(
            "pages/0_Executive_Overview.py",
            title="Executive Overview",
            icon="🏠",
            default=True,
        ),
        st.Page(
            "pages/1_Performance_Analysis.py",
            title="Performance Analysis",
            icon="📊",
        ),
        st.Page("pages/2_Risk_Monitor.py", title="Risk Monitor", icon="🚨"),
    ]
)
navigation.run()

