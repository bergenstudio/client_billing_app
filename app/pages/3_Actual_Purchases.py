from __future__ import annotations

import pandas as pd
import streamlit as st

from exports import dataframe_to_csv_bytes
from imports import ACTUAL_FIELD_MAP, import_actual_csv, load_csv_preview, normalize_columns, validate_import_df
from models import create_actual_item, delete_actual_item, list_actual_items, list_estimate_items, update_estimate_match
from ui import boot_app, dataframe_with_filters, project_selector, render_project_metrics


boot_app("Actual Purchases")

st.title("Actual Purchases")

if st.session_state.pop("reset_actual_form", False):
    st.session_state["actual_purchase_date"] = ""
    st.session_state["actual_room"] = ""
    st.session_state["actual_category"] = ""
    st.session_state["actual_vendor"] = ""
    st.session_state["actual_description"] = ""
    st.session_state["actual_sku"] = ""
    st.session_state["actual_quantity"] = 1.0
    st.session_state["actual_unit_price"] = 0.0
    st.session_state["actual_shipping"] = 0.0
    st.session_state["actual_tax"] = 0.0
    st.session_state["actual_other"] = 0.0
    st.session_state["actual_match_label"] = ""
    st.session_state["actual_notes"] = ""

st.session_state.setdefault("actual_quantity", 1.0)
st.session_state.setdefault("actual_unit_price", 0.0)
st.session_state.setdefault("actual_shipping", 0.0)
st.session_state.setdefault("actual_tax", 0.0)
st.session_state.setdefault("actual_other", 0.0)

project = project_selector()
if not project:
    st.stop()

render_project_metrics(project["id"])
estimate_items = list_estimate_items(project["id"])
estimate_options = {"": None}
for item in estimate_items:
    label = f'{item["id"]}: {item.get("line_code") or "no-code"} | {item["description"]}'
    estimate_options[label] = item["id"]

with st.expander("Add actual purchase", expanded=True):
    st.caption("Fields marked with * are required.")
    with st.form("actual_item_form"):
        col1, col2, col3 = st.columns(3)
        purchase_date = col1.text_input("Purchase date", key="actual_purchase_date")
        room = col1.text_input("Room", key="actual_room")
        category = col1.text_input("Category", key="actual_category")
        vendor = col2.text_input("Vendor", key="actual_vendor")
        description = col2.text_input("Description *", key="actual_description")
        sku = col2.text_input("SKU", key="actual_sku")
        quantity_actual = col3.number_input("Quantity", min_value=0.0, step=1.0, key="actual_quantity")
        unit_price_actual = col3.number_input("Unit price", min_value=0.0, step=1.0, key="actual_unit_price")
        shipping_actual = col3.number_input("Shipping", min_value=0.0, step=1.0, key="actual_shipping")
        tax_actual = col3.number_input("Tax", min_value=0.0, step=1.0, key="actual_tax")
        other_actual = col3.number_input("Other", min_value=0.0, step=1.0, key="actual_other")
        matched_label = st.selectbox("Match to estimate item", options=list(estimate_options.keys()), key="actual_match_label")
        notes = st.text_area("Notes", key="actual_notes")
        submitted = st.form_submit_button("Add actual purchase")
        if submitted:
            if not description.strip():
                st.error("Description is required.")
            else:
                create_actual_item(
                    project["id"],
                    {
                        "purchase_date": purchase_date,
                        "room": room,
                        "category": category,
                        "vendor": vendor,
                        "description": description,
                        "sku": sku,
                        "quantity_actual": quantity_actual,
                        "unit_price_actual": unit_price_actual,
                        "shipping_actual": shipping_actual,
                        "tax_actual": tax_actual,
                        "other_actual": other_actual,
                        "matched_estimate_item_id": estimate_options[matched_label],
                        "notes": notes,
                    },
                )
                st.session_state["reset_actual_form"] = True
                st.success("Actual purchase added.")
                st.rerun()

st.subheader("CSV import")
actual_file = st.file_uploader("Upload actual purchases CSV", type=["csv"], key="actual_csv")
if actual_file is not None:
    preview_df = normalize_columns(load_csv_preview(actual_file.getvalue()), ACTUAL_FIELD_MAP)
    errors = validate_import_df(preview_df, ["description"])
    st.dataframe(preview_df.head(20), use_container_width=True, hide_index=True)
    if errors:
        for error in errors:
            st.error(error)
    elif st.button("Import actual CSV"):
        imported = import_actual_csv(project["id"], preview_df)
        st.success(f"Imported {imported} actual rows.")
        st.rerun()

st.divider()
items = list_actual_items(project["id"])
df = pd.DataFrame(items)

if df.empty:
    st.info("No actual purchases yet.")
else:
    st.subheader("Actual purchases")
    filtered = dataframe_with_filters(df, ["room", "category", "vendor"])
    matched_filter = st.selectbox("Matched filter", ["all", "matched", "unmatched"])
    if matched_filter == "matched":
        filtered = filtered[filtered["matched_estimate_item_id"].notna()]
    elif matched_filter == "unmatched":
        filtered = filtered[filtered["matched_estimate_item_id"].isna()]

    display_columns = [
        "id",
        "purchase_date",
        "room",
        "category",
        "vendor",
        "description",
        "sku",
        "quantity_actual",
        "unit_price_actual",
        "shipping_actual",
        "tax_actual",
        "other_actual",
        "line_total_actual",
        "matched_estimate_item_id",
        "matched_line_code",
        "notes",
    ]
    st.dataframe(filtered[display_columns], use_container_width=True, hide_index=True)

    st.download_button(
        "Export actuals CSV",
        dataframe_to_csv_bytes(filtered[display_columns]),
        file_name=f'project_{project["id"]}_actual_items.csv',
        mime="text/csv",
    )

    st.subheader("Manual matching")
    actual_options = {f'{item["id"]}: {item["description"]}': item["id"] for item in items}
    actual_label = st.selectbox("Actual item", [""] + list(actual_options.keys()))
    match_label = st.selectbox("Estimate match", options=list(estimate_options.keys()), key="manual_match")
    if actual_label and st.button("Save match"):
        update_estimate_match(actual_options[actual_label], estimate_options[match_label])
        st.success("Match updated.")
        st.rerun()

    delete_label = st.selectbox("Delete actual item", [""] + list(actual_options.keys()), key="delete_actual")
    if delete_label and st.button("Delete selected actual item"):
        delete_actual_item(actual_options[delete_label])
        st.success("Actual item deleted.")
        st.rerun()
