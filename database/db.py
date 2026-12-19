import sqlite3
import sys
from pathlib import Path


def _project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


_DB_PATH = _project_root() / "data" / "baobaotimer.db"


def get_connection() -> sqlite3.Connection:
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(_DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS salary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                salary_type TEXT NOT NULL,
                hourly_rate REAL NOT NULL,
                hidden INTEGER NOT NULL DEFAULT 0,
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS subsidy_template (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                subsidy_type TEXT NOT NULL,
                default_amount REAL NOT NULL,
                hidden INTEGER NOT NULL DEFAULT 0,
                sort_order INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE IF NOT EXISTS punch_record (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                work_date TEXT NOT NULL UNIQUE,
                salary_id INTEGER NOT NULL,
                hours REAL NOT NULL,
                remark TEXT,
                settled INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (salary_id) REFERENCES salary(id)
            );

            CREATE TABLE IF NOT EXISTS punch_subsidy (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                punch_id INTEGER NOT NULL,
                subsidy_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                FOREIGN KEY (punch_id) REFERENCES punch_record(id) ON DELETE CASCADE,
                FOREIGN KEY (subsidy_id) REFERENCES subsidy_template(id)
            );

            CREATE INDEX IF NOT EXISTS idx_punch_date ON punch_record(work_date);
            CREATE INDEX IF NOT EXISTS idx_punch_sub_punch ON punch_subsidy(punch_id);
            """
        )
        conn.commit()
        _migrate(conn)
        conn.commit()
    finally:
        conn.close()


def _migrate(conn: sqlite3.Connection) -> None:
    cur = conn.execute("PRAGMA table_info(salary)")
    cols = {row[1] for row in cur.fetchall()}
    if "hidden" not in cols:
        conn.execute(
            "ALTER TABLE salary ADD COLUMN hidden INTEGER NOT NULL DEFAULT 0"
        )
    if "sort_order" not in cols:
        conn.execute(
            "ALTER TABLE salary ADD COLUMN sort_order INTEGER NOT NULL DEFAULT 0"
        )
    conn.execute("UPDATE salary SET sort_order = id WHERE sort_order = 0")

    cur = conn.execute("PRAGMA table_info(subsidy_template)")
    sub_cols = {row[1] for row in cur.fetchall()}
    if "hidden" not in sub_cols:
        conn.execute(
            "ALTER TABLE subsidy_template ADD COLUMN hidden INTEGER NOT NULL DEFAULT 0"
        )
    if "sort_order" not in sub_cols:
        conn.execute(
            "ALTER TABLE subsidy_template ADD COLUMN sort_order INTEGER NOT NULL DEFAULT 0"
        )
    conn.execute("UPDATE subsidy_template SET sort_order = id WHERE sort_order = 0")


def clear_all_user_data() -> None:
    """Delete all rates, adjustment templates, daily entries and adjustment details."""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM punch_subsidy")
        conn.execute("DELETE FROM punch_record")
        conn.execute("DELETE FROM salary")
        conn.execute("DELETE FROM subsidy_template")
        conn.execute(
            "DELETE FROM sqlite_sequence WHERE name IN "
            "('salary','subsidy_template','punch_record','punch_subsidy')"
        )
        conn.commit()
    finally:
        conn.close()
