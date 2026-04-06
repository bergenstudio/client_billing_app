from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd


PRICE_SAME = "price_same"
PRICE_DIFFERENT = "price_different"
DID_NOT_BUY = "did_not_buy"
UNEXPECTED_PURCHASE = "unexpected_purchase"


def estimate_total(item: dict[str, Any]) -> float:
    return (
        float(item.get("quantity_est", 0) or 0) * float(item.get("unit_price_est", 0) or 0)
        + float(item.get("shipping_est", 0) or 0)
        + float(item.get("tax_est", 0) or 0)
        + float(item.get("other_est", 0) or 0)
    )


def actual_total(item: dict[str, Any]) -> float:
    return (
        float(item.get("quantity_actual", 0) or 0) * float(item.get("unit_price_actual", 0) or 0)
        + float(item.get("shipping_actual", 0) or 0)
        + float(item.get("tax_actual", 0) or 0)
        + float(item.get("other_actual", 0) or 0)
    )


def safe_difference_pct(estimate_amount: float, actual_amount: float) -> float | None:
    if estimate_amount == 0:
        return None
    return (actual_amount - estimate_amount) / estimate_amount


def build_reconciliation_rows(
    estimate_items: list[dict[str, Any]],
    actual_items: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    actuals_by_estimate: dict[int, list[dict[str, Any]]] = {}
    unexpected_actuals: list[dict[str, Any]] = []

    for item in actual_items:
        matched_id = item.get("matched_estimate_item_id")
        if matched_id:
            actuals_by_estimate.setdefault(int(matched_id), []).append(item)
        else:
            unexpected_actuals.append(item)

    rows: list[dict[str, Any]] = []

    for estimate in estimate_items:
        matched_actuals = actuals_by_estimate.get(int(estimate["id"]), [])
        est_total = estimate_total(estimate)
        act_total = sum(actual_total(item) for item in matched_actuals)

        if not matched_actuals:
            status = DID_NOT_BUY
            actual_description = ""
        elif abs(act_total - est_total) < 0.005:
            status = PRICE_SAME
            actual_description = " | ".join(item["description"] for item in matched_actuals)
        else:
            status = PRICE_DIFFERENT
            actual_description = " | ".join(item["description"] for item in matched_actuals)

        rows.append(
            {
                "estimate_item_id": estimate["id"],
                "actual_item_ids": ", ".join(str(item["id"]) for item in matched_actuals),
                "line_code": estimate.get("line_code") or "",
                "room": estimate.get("room") or "",
                "category": estimate.get("category") or "",
                "vendor": estimate.get("vendor") or "",
                "estimate_description": estimate["description"],
                "actual_description": actual_description,
                "estimate_total": round(est_total, 2),
                "actual_total": round(act_total, 2),
                "difference_amount": round(act_total - est_total, 2),
                "difference_pct": safe_difference_pct(est_total, act_total),
                "status": status,
                "notes": estimate.get("notes") or "",
            }
        )

    for actual in unexpected_actuals:
        act_total = actual_total(actual)
        rows.append(
            {
                "estimate_item_id": None,
                "actual_item_ids": str(actual["id"]),
                "line_code": "",
                "room": actual.get("room") or "",
                "category": actual.get("category") or "",
                "vendor": actual.get("vendor") or "",
                "estimate_description": "",
                "actual_description": actual["description"],
                "estimate_total": 0.0,
                "actual_total": round(act_total, 2),
                "difference_amount": round(act_total, 2),
                "difference_pct": None,
                "status": UNEXPECTED_PURCHASE,
                "notes": actual.get("notes") or "",
            }
        )

    return rows


def reconciliation_dataframe(
    estimate_items: list[dict[str, Any]],
    actual_items: list[dict[str, Any]],
) -> pd.DataFrame:
    rows = build_reconciliation_rows(estimate_items, actual_items)
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(
            columns=[
                "room",
                "category",
                "vendor",
                "estimate_description",
                "actual_description",
                "estimate_total",
                "actual_total",
                "difference_amount",
                "status",
                "notes",
            ]
        )
    return df


def reconciliation_summary(df: pd.DataFrame) -> dict[str, Any]:
    status_counts = Counter(df["status"]) if not df.empty else Counter()
    return {
        "total_estimated": round(float(df["estimate_total"].sum()) if not df.empty else 0.0, 2),
        "total_actual": round(float(df["actual_total"].sum()) if not df.empty else 0.0, 2),
        "net_variance": round(float(df["difference_amount"].sum()) if not df.empty else 0.0, 2),
        "count_price_same": status_counts.get(PRICE_SAME, 0),
        "count_price_different": status_counts.get(PRICE_DIFFERENT, 0),
        "count_not_bought": status_counts.get(DID_NOT_BUY, 0),
        "count_unexpected": status_counts.get(UNEXPECTED_PURCHASE, 0),
    }
