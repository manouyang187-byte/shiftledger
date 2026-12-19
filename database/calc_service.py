import datetime
from typing import Any, Dict, List, Optional, Tuple

from .db import get_connection


def _month_bounds(year: int, month: int) -> Tuple[str, str]:
    start = datetime.date(year, month, 1)
    if month == 12:
        end = datetime.date(year + 1, 1, 1)
    else:
        end = datetime.date(year, month + 1, 1)
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def _parse_date(s: str) -> datetime.date:
    return datetime.datetime.strptime(s, "%Y-%m-%d").date()


class CalcService:
    @staticmethod
    def _rows_for_range(start: str, end: str) -> List[Dict[str, Any]]:
        conn = get_connection()
        try:
            cur = conn.execute(
                """
                SELECT
                    pr.id AS punch_id,
                    pr.work_date,
                    pr.hours,
                    pr.remark,
                    pr.settled,
                    s.hourly_rate,
                    st.subsidy_type,
                    ps.amount
                FROM punch_record pr
                JOIN salary s ON pr.salary_id = s.id
                LEFT JOIN punch_subsidy ps ON ps.punch_id = pr.id
                LEFT JOIN subsidy_template st ON st.id = ps.subsidy_id
                WHERE pr.work_date >= ? AND pr.work_date < ?
                ORDER BY pr.work_date ASC, pr.id ASC
                """,
                (start, end),
            )
            return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()

    @staticmethod
    def _aggregate_by_punch(rows: List[Dict[str, Any]]) -> Dict[int, Dict[str, Any]]:
        by_punch: Dict[int, Dict[str, Any]] = {}
        for r in rows:
            pid = int(r["punch_id"])
            if pid not in by_punch:
                by_punch[pid] = {
                    "work_date": r["work_date"],
                    "hours": float(r["hours"]),
                    "hourly_rate": float(r["hourly_rate"]),
                    "remark": r["remark"] or "",
                    "settled": bool(r["settled"]),
                    "subsidy_sum": 0.0,
                    "deduction_sum": 0.0,
                }
            st = r["subsidy_type"]
            amt = r["amount"]
            if st and amt is not None:
                amt = float(amt)
                if st == "补贴":
                    by_punch[pid]["subsidy_sum"] += amt
                elif st == "扣款":
                    by_punch[pid]["deduction_sum"] += amt
        return by_punch

    @staticmethod
    def get_month_summary(year: int, month: int) -> Dict[str, Any]:
        start, end = _month_bounds(year, month)
        rows = CalcService._rows_for_range(start, end)
        by_punch = CalcService._aggregate_by_punch(rows)

        total_hours = 0.0
        base_income = 0.0
        subsidy_net = 0.0
        total_income = 0.0

        for p in by_punch.values():
            h = p["hours"]
            rate = p["hourly_rate"]
            sub = p["subsidy_sum"]
            ded = p["deduction_sum"]
            base = h * rate
            day_income = base + sub - ded
            total_hours += h
            base_income += base
            subsidy_net += sub - ded
            total_income += day_income

        weighted_rate = (base_income / total_hours) if total_hours > 0 else 0.0

        return {
            "total_hours": total_hours,
            "weighted_hourly_rate": weighted_rate,
            "subsidy_net": subsidy_net,
            "total_income": total_income,
        }

    @staticmethod
    def get_day_summary(work_date: datetime.date) -> Optional[Dict[str, Any]]:
        d0 = work_date.strftime("%Y-%m-%d")
        d1 = (work_date + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        rows = CalcService._rows_for_range(d0, d1)
        by_punch = CalcService._aggregate_by_punch(rows)
        if not by_punch:
            return None
        p = next(iter(by_punch.values()))
        h = p["hours"]
        rate = p["hourly_rate"]
        base = h * rate
        sub = p["subsidy_sum"]
        ded = p["deduction_sum"]
        return {
            "total_hours": h,
            "weighted_hourly_rate": rate,
            "subsidy_net": sub - ded,
            "total_income": base + sub - ded,
        }

    @staticmethod
    def get_settlement_total_for_dates(dates: List[datetime.date]) -> float:
        if not dates:
            return 0.0
        total = 0.0
        for d in dates:
            d0 = d.strftime("%Y-%m-%d")
            d1 = (d + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
            rows = CalcService._rows_for_range(d0, d1)
            by_punch = CalcService._aggregate_by_punch(rows)
            for p in by_punch.values():
                h = p["hours"]
                rate = p["hourly_rate"]
                base = h * rate
                sub = p["subsidy_sum"]
                ded = p["deduction_sum"]
                total += base + sub - ded
        return total

    @staticmethod
    def get_range_summary(start: datetime.date, end: datetime.date) -> Dict[str, Any]:
        """Include both endpoints of the date range."""
        start_s = start.strftime("%Y-%m-%d")
        end_s = (end + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        rows = CalcService._rows_for_range(start_s, end_s)
        by_punch = CalcService._aggregate_by_punch(rows)

        total_hours = 0.0
        total_income = 0.0
        base_total = 0.0
        subsidy_total = 0.0
        deduction_total = 0.0
        days_worked = 0

        by_date: Dict[datetime.date, float] = {}
        for p in by_punch.values():
            d = _parse_date(p["work_date"])
            h = p["hours"]
            rate = p["hourly_rate"]
            sub = p["subsidy_sum"]
            ded = p["deduction_sum"]
            base = h * rate
            inc = base + sub - ded
            total_hours += h
            total_income += inc
            base_total += base
            subsidy_total += sub
            deduction_total += ded
            days_worked += 1
            by_date[d] = by_date.get(d, 0.0) + h

        avg_daily_income = (total_income / days_worked) if days_worked else 0.0
        avg_daily_hours = (total_hours / days_worked) if days_worked else 0.0

        streak = CalcService._max_consecutive_work_days(by_date.keys())

        prev_start, prev_end = CalcService._previous_period(start, end)
        prev_rows = CalcService._rows_for_range(
            prev_start.strftime("%Y-%m-%d"),
            (prev_end + datetime.timedelta(days=1)).strftime("%Y-%m-%d"),
        )
        prev_by = CalcService._aggregate_by_punch(prev_rows)
        prev_income = 0.0
        for p in prev_by.values():
            h = p["hours"]
            rate = p["hourly_rate"]
            prev_income += h * rate + p["subsidy_sum"] - p["deduction_sum"]

        pct = 0.0
        if prev_income > 1e-6:
            pct = (total_income - prev_income) / prev_income * 100.0
        elif total_income > 0 and prev_income <= 1e-6:
            pct = 100.0

        return {
            "total_income": total_income,
            "pct_vs_prev": pct,
            "avg_daily_income": avg_daily_income,
            "avg_daily_hours": avg_daily_hours,
            "max_streak": streak,
            "base_total": base_total,
            "subsidy_total": subsidy_total,
            "deduction_total": deduction_total,
            "total_hours": total_hours,
        }

    @staticmethod
    def _previous_period(
        start: datetime.date, end: datetime.date
    ) -> Tuple[datetime.date, datetime.date]:
        span = (end - start).days + 1
        prev_end = start - datetime.timedelta(days=1)
        prev_start = prev_end - datetime.timedelta(days=span - 1)
        return prev_start, prev_end

    @staticmethod
    def _max_consecutive_work_days(dates: Any) -> int:
        if not dates:
            return 0
        sorted_d = sorted(dates)
        best = 1
        cur = 1
        for i in range(1, len(sorted_d)):
            if (sorted_d[i] - sorted_d[i - 1]).days == 1:
                cur += 1
                best = max(best, cur)
            else:
                cur = 1
        return best

    @staticmethod
    def get_range_daily_hours(start: datetime.date, end: datetime.date) -> List[Tuple[datetime.date, float]]:
        start_s = start.strftime("%Y-%m-%d")
        end_s = (end + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        rows = CalcService._rows_for_range(start_s, end_s)
        by_punch = CalcService._aggregate_by_punch(rows)
        per_day: Dict[datetime.date, float] = {}
        for p in by_punch.values():
            d = _parse_date(p["work_date"])
            per_day[d] = per_day.get(d, 0.0) + p["hours"]
        out: List[Tuple[datetime.date, float]] = []
        d = start
        while d <= end:
            out.append((d, per_day.get(d, 0.0)))
            d += datetime.timedelta(days=1)
        return out

    @staticmethod
    def get_range_records_table(
        start: datetime.date, end: datetime.date
    ) -> List[Dict[str, Any]]:
        start_s = start.strftime("%Y-%m-%d")
        end_s = (end + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
        rows = CalcService._rows_for_range(start_s, end_s)
        by_punch = CalcService._aggregate_by_punch(rows)
        out: List[Dict[str, Any]] = []
        for p in by_punch.values():
            d = _parse_date(p["work_date"])
            h = p["hours"]
            rate = p["hourly_rate"]
            sub = p["subsidy_sum"]
            ded = p["deduction_sum"]
            inc = h * rate + sub - ded
            out.append(
                {
                    "date": d,
                    "hours": h,
                    "income": inc,
                }
            )
        out.sort(key=lambda x: x["date"], reverse=True)
        return out
