from __future__ import annotations

import pandas as pd
import streamlit as st

from models import create_client, create_project, list_clients, list_projects, project_metrics
from ui import boot_app


boot_app("Projects")

st.title("Projects")

if st.session_state.pop("reset_client_form", False):
    for key in ["client_name", "client_email", "client_phone", "client_notes"]:
        st.session_state[key] = ""

if st.session_state.pop("reset_project_form", False):
    st.session_state["project_name"] = ""
    st.session_state["project_location"] = ""
    st.session_state["project_status"] = "active"
    st.session_state["project_start_date"] = ""
    st.session_state["project_end_date"] = ""
    st.session_state["project_notes"] = ""

clients = list_clients()
projects = list_projects("all")

left, right = st.columns([1, 1])

with left:
    st.subheader("New client")
    st.caption("Fields marked with * are required.")
    with st.form("new_client"):
        name = st.text_input("Client name *", key="client_name")
        email = st.text_input("Email", key="client_email")
        phone = st.text_input("Phone", key="client_phone")
        notes = st.text_area("Notes", key="client_notes")
        submitted = st.form_submit_button("Create client")
        if submitted:
            if not name.strip():
                st.error("Client name is required.")
            else:
                create_client(name, email, phone, notes)
                st.session_state["reset_client_form"] = True
                st.success("Client created.")
                st.rerun()

with right:
    st.subheader("New project")
    if not clients:
        st.info("Create a client first.")
    else:
        client_options = {client["name"]: client["id"] for client in clients}
        st.caption("Fields marked with * are required.")
        with st.form("new_project"):
            client_name = st.selectbox("Client *", options=list(client_options.keys()), key="project_client_name")
            project_name = st.text_input("Project name *", key="project_name")
            location = st.text_input("Location", key="project_location")
            status = st.selectbox("Status", ["active", "completed"], key="project_status")
            start_date = st.text_input("Start date", key="project_start_date")
            end_date = st.text_input("End date", key="project_end_date")
            notes = st.text_area("Notes", key="project_notes")
            submitted = st.form_submit_button("Create project")
            if submitted:
                if not project_name.strip():
                    st.error("Project name is required.")
                else:
                    create_project(
                        client_id=client_options[client_name],
                        name=project_name,
                        location=location,
                        status=status,
                        start_date=start_date,
                        end_date=end_date,
                        notes=notes,
                    )
                    st.session_state["reset_project_form"] = True
                    st.success("Project created.")
                    st.rerun()

st.divider()

status_filter = st.selectbox("Filter projects", ["all", "active", "completed"])
filtered_projects = list_projects(status_filter)

if not filtered_projects:
    st.info("No projects yet.")
else:
    rows = []
    for project in filtered_projects:
        metrics = project_metrics(project["id"])
        rows.append(
            {
                "client": project["client_name"],
                "project": project["name"],
                "location": project["location"] or "",
                "status": project["status"],
                "estimated_total": metrics["total_estimated"],
                "actual_total": metrics["total_actual"],
                "variance": metrics["net_variance"],
                "unmatched_actual_count": metrics["unmatched_actual_count"],
                "unpurchased_estimate_count": metrics["unpurchased_estimate_count"],
            }
        )

    st.subheader("Project list")
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
