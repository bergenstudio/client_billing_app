from __future__ import annotations

import pandas as pd
import streamlit as st

from calculations import reconciliation_dataframe, reconciliation_summary
from exports import dataframe_to_csv_bytes
from models import list_actual_items, list_estimate_items
from ui import boot_app, project_selector


boot_app("Reports")

st.title("Reports")
project = project_selector()
if not project:
    st.stop()

estimate_items = list_estimate_items(project["id"])
actual_items = list_actual_items(project["id"])
recon_df = reconciliation_dataframe(estimate_items, actual_items)
summary = reconciliation_summary(recon_df)

summary_df = pd.DataFrame(
    [
        {"metric": "total_estimated", "value": summary["total_estimated"]},
        {"metric": "total_actual", "value": summary["total_actual"]},
        {"metric": "net_variance", "value": summary["net_variance"]},
        {"metric": "count_price_same", "value": summary["count_price_same"]},
        {"metric": "count_price_different", "value": summary["count_price_different"]},
        {"metric": "count_not_bought", "value": summary["count_not_bought"]},
        {"metric": "count_unexpected", "value": summary["count_unexpected"]},
    ]
)

st.subheader("Project summary")
st.dataframe(summary_df, use_container_width=True, hide_index=True)

issues_df = recon_df[recon_df["status"].isin(["price_different", "did_not_buy", "unexpected_purchase"])]
st.subheader("Issues only")
st.dataframe(issues_df, use_container_width=True, hide_index=True)

st.download_button(
    "Download project summary CSV",
    dataframe_to_csv_bytes(summary_df),
    file_name=f'project_{project["id"]}_summary.csv',
    mime="text/csv",
)

st.download_button(
    "Download issues-only CSV",
    dataframe_to_csv_bytes(issues_df),
    file_name=f'project_{project["id"]}_issues.csv',
    mime="text/csv",
)
