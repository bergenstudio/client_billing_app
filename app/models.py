from __future__ import annotations

from datetime import datetime
from typing import Any

from calculations import actual_total, estimate_total, reconciliation_dataframe, reconciliation_summary
from db import get_connection


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def rows_to_dicts(rows: list[Any]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def list_clients() -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM clients ORDER BY name COLLATE NOCASE").fetchall()
    return rows_to_dicts(rows)


def create_client(name: str, email: str = "", phone: str = "", notes: str = "") -> int:
    timestamp = now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO clients (name, email, phone, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name.strip(), email.strip(), phone.strip(), notes.strip(), timestamp, timestamp),
        )
        return int(cursor.lastrowid)


def list_projects(status_filter: str = "all") -> list[dict[str, Any]]:
    query = """
        SELECT p.*, c.name AS client_name
        FROM projects p
        JOIN clients c ON c.id = p.client_id
    """
    params: list[Any] = []
    if status_filter != "all":
        query += " WHERE p.status = ?"
        params.append(status_filter)
    query += " ORDER BY c.name COLLATE NOCASE, p.name COLLATE NOCASE"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return rows_to_dicts(rows)


def create_project(
    client_id: int,
    name: str,
    location: str = "",
    status: str = "active",
    start_date: str = "",
    end_date: str = "",
    notes: str = "",
) -> int:
    timestamp = now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO projects
            (client_id, name, location, status, start_date, end_date, notes, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                client_id,
                name.strip(),
                location.strip(),
                status,
                start_date or None,
                end_date or None,
                notes.strip(),
                timestamp,
                timestamp,
            ),
        )
        return int(cursor.lastrowid)


def get_project(project_id: int) -> dict[str, Any] | None:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT p.*, c.name AS client_name
            FROM projects p
            JOIN clients c ON c.id = p.client_id
            WHERE p.id = ?
            """,
            (project_id,),
        ).fetchone()
    return dict(row) if row else None


def list_estimate_items(project_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT *
            FROM estimate_items
            WHERE project_id = ?
            ORDER BY COALESCE(room, ''), COALESCE(category, ''), COALESCE(vendor, ''), id
            """,
            (project_id,),
        ).fetchall()
    items = rows_to_dicts(rows)
    for item in items:
        item["line_total_est"] = round(estimate_total(item), 2)
    return items


def list_actual_items(project_id: int) -> list[dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT a.*, e.line_code AS matched_line_code
            FROM actual_items a
            LEFT JOIN estimate_items e ON e.id = a.matched_estimate_item_id
            WHERE a.project_id = ?
            ORDER BY COALESCE(a.purchase_date, ''), a.id
            """,
            (project_id,),
        ).fetchall()
    items = rows_to_dicts(rows)
    for item in items:
        item["line_total_actual"] = round(actual_total(item), 2)
    return items


def create_estimate_item(project_id: int, payload: dict[str, Any]) -> int:
    timestamp = now_iso()
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO estimate_items (
                project_id, line_code, room, category, vendor, description, sku,
                quantity_est, unit_price_est, shipping_est, tax_est, other_est, notes,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                payload.get("line_code") or None,
                payload.get("room") or None,
                payload.get("category") or None,
                payload.get("vendor") or None,
                payload["description"].strip(),
                payload.get("sku") or None,
                float(payload.get("quantity_est") or 0),
                float(payload.get("unit_price_est") or 0),
                float(payload.get("shipping_est") or 0),
                float(payload.get("tax_est") or 0),
                float(payload.get("other_est") or 0),
                payload.get("notes") or None,
                timestamp,
                timestamp,
            ),
        )
        return int(cursor.lastrowid)


def create_actual_item(project_id: int, payload: dict[str, Any]) -> int:
    timestamp = now_iso()
    matched_id = payload.get("matched_estimate_item_id")
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO actual_items (
                project_id, matched_estimate_item_id, purchase_date, room, category, vendor,
                description, sku, quantity_actual, unit_price_actual, shipping_actual,
                tax_actual, other_actual, notes, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                int(matched_id) if matched_id else None,
                payload.get("purchase_date") or None,
                payload.get("room") or None,
                payload.get("category") or None,
                payload.get("vendor") or None,
                payload["description"].strip(),
                payload.get("sku") or None,
                float(payload.get("quantity_actual") or 0),
                float(payload.get("unit_price_actual") or 0),
                float(payload.get("shipping_actual") or 0),
                float(payload.get("tax_actual") or 0),
                float(payload.get("other_actual") or 0),
                payload.get("notes") or None,
                timestamp,
                timestamp,
            ),
        )
        return int(cursor.lastrowid)


def update_estimate_match(actual_item_id: int, matched_estimate_item_id: int | None) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE actual_items
            SET matched_estimate_item_id = ?, updated_at = ?
            WHERE id = ?
            """,
            (matched_estimate_item_id, now_iso(), actual_item_id),
        )


def delete_estimate_item(item_id: int) -> None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE actual_items SET matched_estimate_item_id = NULL, updated_at = ? WHERE matched_estimate_item_id = ?",
            (now_iso(), item_id),
        )
        conn.execute("DELETE FROM estimate_items WHERE id = ?", (item_id,))


def delete_actual_item(item_id: int) -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM actual_items WHERE id = ?", (item_id,))


def project_metrics(project_id: int) -> dict[str, Any]:
    estimate_items = list_estimate_items(project_id)
    actual_items = list_actual_items(project_id)
    recon_df = reconciliation_dataframe(estimate_items, actual_items)
    summary = reconciliation_summary(recon_df)
    summary["unmatched_actual_count"] = sum(1 for item in actual_items if not item.get("matched_estimate_item_id"))
    summary["unpurchased_estimate_count"] = sum(1 for row in recon_df.to_dict("records") if row["status"] == "did_not_buy")
    return summary
