# From a calendar click to a report

[Overview](../README.md) · [Schema](database-design.md) · [Trade-offs](retrospective.md)

[MainWindow](../views/main_window.py) keeps four page instances in a QStackedWidget. The bottom navigation selects a page. This keeps the current selection alive, but it also means a report can outlive the data it displays.

```mermaid
flowchart TD
  A["Calendar selection"] --> B["Daily or batch form"]
  B --> C["WorkService"]
  D["Rate and adjustment editors"] --> E["SetupService"]
  E --> F[("SQLite")]
  C --> F
  F --> G["CalcService"]
  G --> H["Monthly overview"]
  G --> I["Charts and daily table"]
```

## Write one day

1. [CustomCalendar](../views/components/calendar_widget.py) translates clicks on day cells into date selections. [HomePage](../views/pages/home_page.py) opens the appropriate dialog.
2. [PunchFormWidget](../views/dialogs/quick_punch.py) supplies a rate, hours and selected adjustments to both entry dialogs. The daily editor also accepts a remark.
3. [WorkService.punch_day](../database/work_service.py) looks up the date. For an existing day it updates the parent and removes old details. For a new day it inserts the parent. It then inserts the selected details before committing.
4. Batch entry repeats the operation per date. Earlier days may already be committed if a later write fails.

## Read a range

[CalcService](../database/calc_service.py) joins days to rates and left-joins adjustment details and their templates. The left joins keep days without adjustments. A day with two adjustments produces two rows. Grouping by punch ID gives one base wage and two adjustment amounts.

For example, 8 hours at 20 plus 10 and minus 5 yield 165. A separate 4-hour day at 30 adds 120. The two days total 285 across 12 hours. Their weighted base rate is (160 + 120) / 12, excluding adjustments.

[StatPage](../views/pages/stat_page.py) presents summaries, Matplotlib charts and a table. Comparisons use the same number of days immediately before the selected interval. For a 31-day month, the comparison interval can span two months.
