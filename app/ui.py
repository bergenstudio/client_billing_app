from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from db import init_db
from models import get_project, list_clients, list_projects, project_metrics


def boot_app(page_title: str) -> None:
    st.set_page_config(page_title=page_title, layout="wide")
    init_db()


def project_selector() -> dict[str, Any] | None:
    st.sidebar.header("Project")
    projects = list_projects("all")
    if not projects:
        st.info("Create a client and project on the Projects page to get started.")
        return None

    options = {f'{project["client_name"]} / {project["name"]}': project["id"] for project in projects}
    current_id = st.sidebar.selectbox("Select project", options=list(options.keys()))
    project = get_project(options[current_id])
    if project:
        st.sidebar.caption(f'Status: {project["status"]}')
        if project.get("location"):
            st.sidebar.caption(f'Location: {project["location"]}')
    return project


def render_project_metrics(project_id: int) -> None:
    metrics = project_metrics(project_id)
    cols = st.columns(5)
    cols[0].metric("Estimated", f'${metrics["total_estimated"]:,.2f}')
    cols[1].metric("Actual", f'${metrics["total_actual"]:,.2f}')
    cols[2].metric("Variance", f'${metrics["net_variance"]:,.2f}')
    cols[3].metric("Unmatched actuals", metrics["unmatched_actual_count"])
    cols[4].metric("Not bought", metrics["unpurchased_estimate_count"])


def dataframe_with_filters(
    df: pd.DataFrame,
    filter_columns: list[str],
    include_status_filter: bool = False,
) -> pd.DataFrame:
    filtered = df.copy()
    columns = st.columns(len(filter_columns) + (1 if include_status_filter else 0))

    for idx, column in enumerate(filter_columns):
        options = ["All"] + sorted({str(value) for value in filtered[column].fillna("") if str(value).strip()})
        selection = columns[idx].selectbox(column.replace("_", " ").title(), options, key=f"filter_{column}")
        if selection != "All":
            filtered = filtered[filtered[column].fillna("").astype(str) == selection]

    if include_status_filter:
        options = ["All"] + sorted(filtered["status"].dropna().unique().tolist()) if not filtered.empty else ["All"]
        selection = columns[-1].selectbox("Status", options, key="filter_status")
        if selection != "All":
            filtered = filtered[filtered["status"] == selection]

    return filtered


def client_options() -> dict[str, int]:
    clients = list_clients()
    return {client["name"]: client["id"] for client in clients}
