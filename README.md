# ShiftLedger

[简体中文](README.zh-CN.md) · [Architecture](docs/architecture.md) · [Database design](docs/database-design.md) · [Engineering notes](docs/retrospective.md)

ShiftLedger is a personal desktop ledger for hourly work. When rates change between shifts and small expenses come out of pay, a single monthly total is hard to check. The calendar connects each day's hours, rate and adjustments to a breakdown of estimated earnings.

**Working prototype** · Python 3.13 · PyQt5 · SQLite · Matplotlib · Chinese interface

## A month at a glance

| Monthly calendar | Hours and earnings |
| --- | --- |
| ![Calendar](docs/screenshots/calendar.png) | ![Report](docs/screenshots/reports.png) |
| ![Daily entry](docs/screenshots/entry.png) | ![Adjustments](docs/screenshots/adjustments.png) |

The second row shows the daily editor and adjustment templates. All screenshots use fictional records.

## Try it on Windows

From the repository root, with Python 3.13 and the Python launcher installed, run

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

1. Open **薪水** and create an hourly rate of 20. In **补贴**, create a meal allowance of 10 and a parking deduction of 5.
2. Choose a date on **首页**, open **快捷打卡**, enter 8 hours, select both adjustments and save. The expected amount is **8 × 20 + 10 − 5 = 165**.
3. Open **统计** and select the month containing the entry. Switch periods to refresh a stale report.

The app creates `data/baobaotimer.db` on first launch. Keep this file private. Close the app before copying it for backup. **清除数据库** removes entries and templates across all periods after confirmation. Optional lunar labels use `zhdate` when available. The core workflow runs without it.

## How it works

- **Calendar and forms** — Select one day or several dates. Single and batch entry share a form for hours, rates and adjustments. Mark selected workdays as settled for personal tracking.
- **Rate management** — Reorder or hide reusable rates and adjustment templates. Existing records retain their references.
- **Reports** — Explore weekly, monthly, yearly or custom ranges. Compare earnings with the preceding equal-length interval and inspect daily hours, income components and consecutive recorded days.

| Source | Responsibility |
| --- | --- |
| [main.py](main.py) and [MainWindow](views/main_window.py) | Initialize SQLite and Qt, then switch between four pages |
| [Components](views/components) and [dialogs](views/dialogs) | Handle date selection and collect entries |
| [Pages](views/pages) | Present the calendar, charts and template editors |
| [Database](database/db.py) and [setup](database/setup_service.py) | Create the schema and manage templates |
| [WorkService](database/work_service.py) | Save a day and replace its adjustment rows in a single transaction |
| [CalcService](database/calc_service.py) | Group joined rows by entry ID so multiple adjustments count the base wage only once |

## Scope and next steps

Hours are entered manually. Each date has one entry. Settlement is a local flag and does not transfer funds or freeze the amount. Editing a referenced rate or adjustment type can change historical totals. Batch updates commit one day at a time and can overwrite remarks.

Priorities for a future revision include preserving historical rates, storing money in minor units and adding regression tests around batch edits. See [verification and limitations](docs/retrospective.md) for the checks performed on this version.
