# Verification and limitations

[Overview](../README.md) · [Data model](database-design.md)

## Checks performed

These were manual and scripted smoke checks on Windows with Python 3.13, PyQt5 5.15.11 and Matplotlib 3.10.8 using an existing Python environment. The checks used temporary SQLite files and fictional data. They do not establish clean-install or cross-platform compatibility.

| Scenario | Observed result |
| --- | --- |
| Open the Qt window and visit all four pages | Calendar, reports, rates and adjustments rendered. The daily dialog loaded saved selections. |
| Enter 8 hours at 20 with +10 and −5 on 29 February 2024, then 4 hours at 30 on 1 March | The inclusive range returned 285. |
| Replace the first day using a missing adjustment ID | SQLite raised an integrity error. Re-reading the range still returned 285. |
| Delete both days | No linked adjustment rows remained. |

## Decisions worth revisiting

1. **Historical accuracy.** Create a new rate when pay changes. Editing a shared rate can reprice settled work. A future schema could preserve the effective values for each day.
2. **Batch behavior.** Overwriting days can clear remarks while retaining settlement flags. Settlement previews can include already settled or zero-hour entries. The update targets positive hours. A shared eligibility rule and explicit overwrite preview would make the outcome clearer.
3. **Reporting.** Changing pages can leave cached figures on screen. Reselect the period after editing. Consecutive recorded dates can include zero-hour days. A positive total following a zero baseline displays +100%, a display convention rather than a measurable growth rate.
4. **Reliability.** Add automated tests for leap days, duplicate dates, rollback, batch failures and settlement eligibility. Define a monetary rounding policy before using this for formal accounting.

## Distribution

This snapshot contains source and demonstration images. No Python environment, database, installer, icon or bundled dependency is distributed. The setup instructions cover running from source. Review the applicable PyQt5 and Qt license terms before distributing a packaged build. No project license has been selected.
