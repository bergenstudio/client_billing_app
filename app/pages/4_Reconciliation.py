from __future__ import annotations

import pandas as pd
import streamlit as st

from calculations import reconciliation_dataframe, reconciliation_summary
from exports import dataframe_to_csv_bytes
from models import list_actual_items, list_estimate_items
from ui import boot_app, dataframe_with_filters, project_selector


boot_app("Reconciliation")

st.title("Reconciliation")
project = project_selector()
if not project:
    st.stop()

estimate_items = list_estimate_items(project["id"])
actual_items = list_actual_items(project["id"])
recon_df = reconciliation_dataframe(estimate_items, actual_items)
summary = reconciliation_summary(recon_df)

cols = st.columns(7)
cols[0].metric("Estimated", f'${summary["total_estimated"]:,.2f}')
cols[1].metric("Actual", f'${summary["total_actual"]:,.2f}')
cols[2].metric("Variance", f'${summary["net_variance"]:,.2f}')
cols[3].metric("Price same", summary["count_price_same"])
cols[4].metric("Price different", summary["count_price_different"])
cols[5].metric("Not bought", summary["count_not_bought"])
cols[6].metric("Unexpected", summary["count_unexpected"])

if recon_df.empty:
    st.info("Add estimate items and actual purchases to view reconciliation.")
    st.stop()

view_name = st.radio("View", ["All items", "Only issues", "Grouped summary"], horizontal=True)

if view_name == "All items":
    filtered = dataframe_with_filters(recon_df, ["room", "category", "vendor"], include_status_filter=True)
    st.dataframe(
        filtered[
            [
                "room",
                "category",
                "vendor",
                "line_code",
                "estimate_description",
                "actual_description",
                "estimate_total",
                "actual_total",
                "difference_amount",
                "status",
                "notes",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )
elif view_name == "Only issues":
    issues_df = recon_df[recon_df["status"].isin(["price_different", "did_not_buy", "unexpected_purchase"])]
    filtered = dataframe_with_filters(issues_df, ["room", "category", "vendor"], include_status_filter=True)
    st.dataframe(filtered, use_container_width=True, hide_index=True)
else:
    grouped = (
        recon_df.groupby(["room", "category", "vendor", "status"], dropna=False)[
            ["estimate_total", "actual_total", "difference_amount"]
        ]
        .sum()
        .reset_index()
        .sort_values(["room", "category", "vendor", "status"])
    )
    st.dataframe(grouped, use_container_width=True, hide_index=True)

st.download_button(
    "Export full reconciliation CSV",
    dataframe_to_csv_bytes(recon_df),
    file_name=f'project_{project["id"]}_reconciliation.csv',
    mime="text/csv",
)

issues_df = recon_df[recon_df["status"].isin(["price_different", "did_not_buy", "unexpected_purchase"])]
st.download_button(
    "Export issues CSV",
    dataframe_to_csv_bytes(issues_df),
    file_name=f'project_{project["id"]}_reconciliation_issues.csv',
    mime="text/csv",
)
