import datetime
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .db import get_connection


def _date_str(d: datetime.date) -> str:
    return d.strftime("%Y-%m-%d")


class WorkService:
    @staticmethod
    def get_month_records(year: int, month: int) -> Dict[datetime.date, Dict[str, Any]]:
        conn = get_connection()
        try:
            start = datetime.date(year, month, 1)
            if month == 12:
                end = datetime.date(year + 1, 1, 1)
            else:
                end = datetime.date(year, month + 1, 1)
            cur = conn.execute(
                """
                SELECT work_date, remark, settled
                FROM punch_record
                WHERE work_date >= ? AND work_date < ?
                """,
                (_date_str(start), _date_str(end)),
            )
            out: Dict[datetime.date, Dict[str, Any]] = {}
            for row in cur.fetchall():
                wd = datetime.datetime.strptime(row["work_date"], "%Y-%m-%d").date()
                out[wd] = {
                    "punched": True,
                    "settled": bool(row["settled"]),
                    "remark": row["remark"] or "",
                }
            return out
        finally:
            conn.close()

    @staticmethod
    def get_punch_detail(work_date: datetime.date) -> Optional[Dict[str, Any]]:
        conn = get_connection()
        try:
            cur = conn.execute(
                """
                SELECT pr.id, pr.work_date, pr.salary_id, pr.hours, pr.remark, pr.settled
                FROM punch_record pr
                WHERE pr.work_date = ?
                """,
                (_date_str(work_date),),
            )
            row = cur.fetchone()
            if not row:
                return None
            pid = row["id"]
            sub_cur = conn.execute(
                """
                SELECT subsidy_id, amount FROM punch_subsidy WHERE punch_id = ?
                """,
                (pid,),
            )
            subsidies = [(int(r["subsidy_id"]), float(r["amount"])) for r in sub_cur.fetchall()]
            return {
                "id": pid,
                "work_date": work_date,
                "salary_id": int(row["salary_id"]),
                "hours": float(row["hours"]),
                "remark": row["remark"] or "",
                "settled": bool(row["settled"]),
                "subsidies": subsidies,
            }
        finally:
            conn.close()

    @staticmethod
    def punch_day(
        work_date: datetime.date,
        salary_id: int,
        hours: float,
        remark: str,
        subsidies: Sequence[Tuple[int, float]],
        settled: Optional[bool] = None,
    ) -> None:
        conn = get_connection()
        try:
            cur = conn.execute(
                "SELECT id, settled FROM punch_record WHERE work_date = ?",
                (_date_str(work_date),),
            )
            existing = cur.fetchone()
            if existing:
                pid = int(existing["id"])
                prev_settled = bool(existing["settled"])
                new_settled = prev_settled if settled is None else bool(settled)
                conn.execute(
                    """
                    UPDATE punch_record
                    SET salary_id = ?, hours = ?, remark = ?, settled = ?
                    WHERE id = ?
                    """,
                    (salary_id, float(hours), remark or "", int(new_settled), pid),
                )
                conn.execute("DELETE FROM punch_subsidy WHERE punch_id = ?", (pid,))
            else:
                new_settled = 0 if settled is None else int(bool(settled))
                cur = conn.execute(
                    """
                    INSERT INTO punch_record (work_date, salary_id, hours, remark, settled)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        _date_str(work_date),
                        salary_id,
                        float(hours),
                        remark or "",
                        new_settled,
                    ),
                )
                pid = int(cur.lastrowid)

            for sid, amt in subsidies:
                conn.execute(
                    """
                    INSERT INTO punch_subsidy (punch_id, subsidy_id, amount)
                    VALUES (?, ?, ?)
                    """,
                    (pid, int(sid), float(amt)),
                )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def delete_punch(work_date: datetime.date) -> bool:
        conn = get_connection()
        try:
            cur = conn.execute(
                "DELETE FROM punch_record WHERE work_date = ?", (_date_str(work_date),)
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    @staticmethod
    def batch_settle(dates: Iterable[datetime.date]) -> None:
        conn = get_connection()
        try:
            for d in dates:
                conn.execute(
                    """
                    UPDATE punch_record SET settled = 1 WHERE work_date = ? AND hours > 0
                    """,
                    (_date_str(d),),
                )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def dates_with_punch(dates: Sequence[datetime.date]) -> List[datetime.date]:
        if not dates:
            return []
        conn = get_connection()
        try:
            keys = [_date_str(d) for d in dates]
            qmarks = ",".join("?" * len(keys))
            cur = conn.execute(
                f"SELECT work_date FROM punch_record WHERE work_date IN ({qmarks})",
                keys,
            )
            found = set()
            for row in cur.fetchall():
                found.add(datetime.datetime.strptime(row["work_date"], "%Y-%m-%d").date())
            return sorted([d for d in dates if d in found])
        finally:
            conn.close()
