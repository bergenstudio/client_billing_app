from __future__ import annotations

from io import BytesIO
from typing import Any

import pandas as pd

from models import create_actual_item, create_estimate_item, list_estimate_items


ESTIMATE_FIELD_MAP = {
    "line_code": "line_code",
    "room": "room",
    "category": "category",
    "vendor": "vendor",
    "description": "description",
    "sku": "sku",
    "quantity": "quantity_est",
    "unit_price": "unit_price_est",
    "shipping": "shipping_est",
    "tax": "tax_est",
    "other": "other_est",
    "notes": "notes",
}

ACTUAL_FIELD_MAP = {
    "purchase_date": "purchase_date",
    "room": "room",
    "category": "category",
    "vendor": "vendor",
    "description": "description",
    "sku": "sku",
    "quantity": "quantity_actual",
    "unit_price": "unit_price_actual",
    "shipping": "shipping_actual",
    "tax": "tax_actual",
    "other": "other_actual",
    "notes": "notes",
    "matched_line_code": "matched_line_code",
}

NUMERIC_FIELDS = {
    "quantity_est",
    "unit_price_est",
    "shipping_est",
    "tax_est",
    "other_est",
    "quantity_actual",
    "unit_price_actual",
    "shipping_actual",
    "tax_actual",
    "other_actual",
}


def load_csv_preview(file_bytes: bytes) -> pd.DataFrame:
    return pd.read_csv(BytesIO(file_bytes))


def normalize_columns(df: pd.DataFrame, field_map: dict[str, str]) -> pd.DataFrame:
    normalized = df.rename(columns={column: column.strip().lower() for column in df.columns})
    rename_map = {column: field_map[column] for column in normalized.columns if column in field_map}
    normalized = normalized.rename(columns=rename_map)
    return normalized


def validate_import_df(df: pd.DataFrame, required_fields: list[str]) -> list[str]:
    errors: list[str] = []
    missing = [field for field in required_fields if field not in df.columns]
    if missing:
        errors.append(f"Missing required columns: {', '.join(missing)}")

    for field in NUMERIC_FIELDS.intersection(df.columns):
        try:
            df[field] = pd.to_numeric(df[field].fillna(0), errors="raise")
        except Exception:
            errors.append(f"Column '{field}' must be numeric.")
    return errors


def import_estimate_csv(project_id: int, df: pd.DataFrame) -> int:
    count = 0
    for row in df.to_dict("records"):
        if not str(row.get("description", "")).strip():
            continue
        create_estimate_item(project_id, row)
        count += 1
    return count


def import_actual_csv(project_id: int, df: pd.DataFrame) -> int:
    estimate_lookup = {
        (item.get("line_code") or "").strip(): item["id"] for item in list_estimate_items(project_id) if item.get("line_code")
    }
    count = 0
    for row in df.to_dict("records"):
        if not str(row.get("description", "")).strip():
            continue
        matched_line_code = str(row.get("matched_line_code", "")).strip()
        if matched_line_code and matched_line_code in estimate_lookup:
            row["matched_estimate_item_id"] = estimate_lookup[matched_line_code]
        create_actual_item(project_id, row)
        count += 1
    return count
