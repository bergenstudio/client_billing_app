from __future__ import annotations

import pandas as pd
import streamlit as st

from exports import dataframe_to_csv_bytes
from imports import ESTIMATE_FIELD_MAP, import_estimate_csv, load_csv_preview, normalize_columns, validate_import_df
from models import create_estimate_item, delete_estimate_item, list_estimate_items
from ui import boot_app, dataframe_with_filters, project_selector, render_project_metrics


boot_app("Estimate Items")

st.title("Estimate Items")

if st.session_state.pop("reset_estimate_form", False):
    st.session_state["estimate_line_code"] = ""
    st.session_state["estimate_room"] = ""
    st.session_state["estimate_category"] = ""
    st.session_state["estimate_vendor"] = ""
    st.session_state["estimate_description"] = ""
    st.session_state["estimate_sku"] = ""
    st.session_state["estimate_quantity"] = 1.0
    st.session_state["estimate_unit_price"] = 0.0
    st.session_state["estimate_shipping"] = 0.0
    st.session_state["estimate_tax"] = 0.0
    st.session_state["estimate_other"] = 0.0
    st.session_state["estimate_notes"] = ""

st.session_state.setdefault("estimate_quantity", 1.0)
st.session_state.setdefault("estimate_unit_price", 0.0)
st.session_state.setdefault("estimate_shipping", 0.0)
st.session_state.setdefault("estimate_tax", 0.0)
st.session_state.setdefault("estimate_other", 0.0)

project = project_selector()
if not project:
    st.stop()

render_project_metrics(project["id"])

with st.expander("Add estimate item", expanded=True):
    st.caption("Fields marked with * are required.")
    with st.form("estimate_item_form"):
        col1, col2, col3 = st.columns(3)
        line_code = col1.text_input("Line code", key="estimate_line_code")
        room = col1.text_input("Room", key="estimate_room")
        category = col1.text_input("Category", key="estimate_category")
        vendor = col2.text_input("Vendor", key="estimate_vendor")
        description = col2.text_input("Description *", key="estimate_description")
        sku = col2.text_input("SKU", key="estimate_sku")
        quantity_est = col3.number_input("Quantity", min_value=0.0, step=1.0, key="estimate_quantity")
        unit_price_est = col3.number_input("Unit price", min_value=0.0, step=1.0, key="estimate_unit_price")
        shipping_est = col3.number_input("Shipping", min_value=0.0, step=1.0, key="estimate_shipping")
        tax_est = col3.number_input("Tax", min_value=0.0, step=1.0, key="estimate_tax")
        other_est = col3.number_input("Other", min_value=0.0, step=1.0, key="estimate_other")
        notes = st.text_area("Notes", key="estimate_notes")
        submitted = st.form_submit_button("Add estimate item")
        if submitted:
            if not description.strip():
                st.error("Description is required.")
            else:
                create_estimate_item(
                    project["id"],
                    {
                        "line_code": line_code,
                        "room": room,
                        "category": category,
                        "vendor": vendor,
                        "description": description,
                        "sku": sku,
                        "quantity_est": quantity_est,
                        "unit_price_est": unit_price_est,
                        "shipping_est": shipping_est,
                        "tax_est": tax_est,
                        "other_est": other_est,
                        "notes": notes,
                    },
                )
                st.session_state["reset_estimate_form"] = True
                st.success("Estimate item added.")
                st.rerun()

st.subheader("CSV import")
estimate_file = st.file_uploader("Upload estimate CSV", type=["csv"], key="estimate_csv")
if estimate_file is not None:
    preview_df = normalize_columns(load_csv_preview(estimate_file.getvalue()), ESTIMATE_FIELD_MAP)
    errors = validate_import_df(preview_df, ["description"])
    st.dataframe(preview_df.head(20), use_container_width=True, hide_index=True)
    if errors:
        for error in errors:
            st.error(error)
    elif st.button("Import estimate CSV"):
        imported = import_estimate_csv(project["id"], preview_df)
        st.success(f"Imported {imported} estimate rows.")
        st.rerun()

st.divider()
items = list_estimate_items(project["id"])
df = pd.DataFrame(items)

if df.empty:
    st.info("No estimate items yet.")
else:
    st.subheader("Estimate items")
    filtered = dataframe_with_filters(df, ["room", "category", "vendor"])
    display_columns = [
        "id",
        "line_code",
        "room",
        "category",
        "vendor",
        "description",
        "sku",
        "quantity_est",
        "unit_price_est",
        "shipping_est",
        "tax_est",
        "other_est",
        "line_total_est",
        "notes",
    ]
    st.dataframe(filtered[display_columns], use_container_width=True, hide_index=True)

    st.download_button(
        "Export estimate CSV",
        dataframe_to_csv_bytes(filtered[display_columns]),
        file_name=f'project_{project["id"]}_estimate_items.csv',
        mime="text/csv",
    )

    item_ids = {f'{row["id"]}: {row["description"]}': row["id"] for row in items}
    delete_label = st.selectbox("Delete estimate item", [""] + list(item_ids.keys()))
    if delete_label and st.button("Delete selected estimate item"):
        delete_estimate_item(item_ids[delete_label])
        st.success("Estimate item deleted.")
        st.rerun()
