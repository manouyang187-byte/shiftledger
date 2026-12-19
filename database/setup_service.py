from typing import Any, Dict, List, Optional

from .db import get_connection


class SetupService:
    @staticmethod
    def get_all_salaries() -> List[Dict[str, Any]]:
        """List visible rates in display order."""
        conn = get_connection()
        try:
            cur = conn.execute(
                """
                SELECT id, name, salary_type, hourly_rate
                FROM salary
                WHERE hidden = 0
                ORDER BY sort_order ASC, id ASC
                """
            )
            return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()

    @staticmethod
    def get_salary_by_id(salary_id: int) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            cur = conn.execute(
                "SELECT id, name, salary_type, hourly_rate FROM salary WHERE id = ?",
                (int(salary_id),),
            )
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def get_salaries_for_dropdown(extra_ids: Optional[List[int]] = None) -> List[Dict[str, Any]]:
        """Include hidden rates needed to edit existing entries alongside visible rates."""
        visible = SetupService.get_all_salaries()
        vis_ids = {r["id"] for r in visible}
        out = list(visible)
        if extra_ids:
            for eid in extra_ids:
                if eid in vis_ids:
                    continue
                row = SetupService.get_salary_by_id(eid)
                if row:
                    out.append(row)
        return out

    @staticmethod
    def add_salary(name: str, salary_type: str, hourly_rate: float) -> int:
        conn = get_connection()
        try:
            cur = conn.execute(
                """
                INSERT INTO salary (name, salary_type, hourly_rate, hidden, sort_order)
                VALUES (
                    ?, ?, ?, 0,
                    (SELECT COALESCE(MAX(sort_order), 0) + 1 FROM salary)
                )
                """,
                (name.strip(), salary_type, float(hourly_rate)),
            )
            conn.commit()
            return int(cur.lastrowid)
        finally:
            conn.close()

    @staticmethod
    def update_salary(
        salary_id: int, name: str, salary_type: str, hourly_rate: float
    ) -> None:
        conn = get_connection()
        try:
            conn.execute(
                """
                UPDATE salary
                SET name = ?, salary_type = ?, hourly_rate = ?
                WHERE id = ?
                """,
                (name.strip(), salary_type, float(hourly_rate), int(salary_id)),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def hide_salary(salary_id: int) -> None:
        """Hide the rate while keeping its ID available to existing entries."""
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE salary SET hidden = 1 WHERE id = ?",
                (int(salary_id),),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def update_salary_sort_order(ordered_ids: List[int]) -> None:
        conn = get_connection()
        try:
            for i, sid in enumerate(ordered_ids):
                conn.execute(
                    "UPDATE salary SET sort_order = ? WHERE id = ?",
                    (i + 1, int(sid)),
                )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def get_all_subsidies() -> List[Dict[str, Any]]:
        """List visible adjustment templates in display order."""
        conn = get_connection()
        try:
            cur = conn.execute(
                """
                SELECT id, name, subsidy_type, default_amount
                FROM subsidy_template
                WHERE hidden = 0
                ORDER BY sort_order ASC, id ASC
                """
            )
            return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()

    @staticmethod
    def get_subsidy_by_id(subsidy_id: int) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            cur = conn.execute(
                """
                SELECT id, name, subsidy_type, default_amount
                FROM subsidy_template WHERE id = ?
                """,
                (int(subsidy_id),),
            )
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    @staticmethod
    def get_subsidies_for_dropdown(
        extra_ids: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        visible = SetupService.get_all_subsidies()
        vis_ids = {r["id"] for r in visible}
        out = list(visible)
        if extra_ids:
            for eid in extra_ids:
                if eid in vis_ids:
                    continue
                row = SetupService.get_subsidy_by_id(eid)
                if row:
                    out.append(row)
        return out

    @staticmethod
    def add_subsidy(name: str, subsidy_type: str, default_amount: float) -> int:
        conn = get_connection()
        try:
            cur = conn.execute(
                """
                INSERT INTO subsidy_template (
                    name, subsidy_type, default_amount, hidden, sort_order
                )
                VALUES (
                    ?, ?, ?, 0,
                    (SELECT COALESCE(MAX(sort_order), 0) + 1 FROM subsidy_template)
                )
                """,
                (name.strip(), subsidy_type, float(default_amount)),
            )
            conn.commit()
            return int(cur.lastrowid)
        finally:
            conn.close()

    @staticmethod
    def update_subsidy(
        subsidy_id: int, name: str, subsidy_type: str, default_amount: float
    ) -> None:
        conn = get_connection()
        try:
            conn.execute(
                """
                UPDATE subsidy_template
                SET name = ?, subsidy_type = ?, default_amount = ?
                WHERE id = ?
                """,
                (name.strip(), subsidy_type, float(default_amount), int(subsidy_id)),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def hide_subsidy(subsidy_id: int) -> None:
        conn = get_connection()
        try:
            conn.execute(
                "UPDATE subsidy_template SET hidden = 1 WHERE id = ?",
                (int(subsidy_id),),
            )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def update_subsidy_sort_order(ordered_ids: List[int]) -> None:
        conn = get_connection()
        try:
            for i, sid in enumerate(ordered_ids):
                conn.execute(
                    "UPDATE subsidy_template SET sort_order = ? WHERE id = ?",
                    (i + 1, int(sid)),
                )
            conn.commit()
        finally:
            conn.close()
