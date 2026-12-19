# views/pages/stat_page.py
import calendar
import datetime
from typing import Tuple

import matplotlib

matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "sans-serif"]
matplotlib.rcParams["axes.unicode_minus"] = False

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QTabWidget,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPushButton,
    QDialog,
    QCalendarWidget,
    QSpinBox,
    QFormLayout,
    QMessageBox,
    QSizePolicy,
)
from PyQt5.QtCore import Qt, QDate

from database.calc_service import CalcService
from database.db import clear_all_user_data
from ..dialogs.quick_punch import QuickPunchDialog
from ..utils_zh import confirm_zh

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


def _week_range(d: datetime.date) -> Tuple[datetime.date, datetime.date]:
    start = d - datetime.timedelta(days=d.weekday())
    end = start + datetime.timedelta(days=6)
    return start, end


def _month_range(d: datetime.date) -> Tuple[datetime.date, datetime.date]:
    last = calendar.monthrange(d.year, d.month)[1]
    return datetime.date(d.year, d.month, 1), datetime.date(d.year, d.month, last)


def _year_range(y: int) -> Tuple[datetime.date, datetime.date]:
    return datetime.date(y, 1, 1), datetime.date(y, 12, 31)


def _shift_month(d: datetime.date, delta: int) -> datetime.date:
    y, m = d.year, d.month + delta
    while m > 12:
        m -= 12
        y += 1
    while m < 1:
        m += 12
        y -= 1
    last = calendar.monthrange(y, m)[1]
    day = min(d.day, last)
    return datetime.date(y, m, day)


class StatPage(QWidget):
    def __init__(self, parent_window):
        super().__init__()
        self.main_window = parent_window
        self.mode = 0
        today = datetime.date.today()
        self.anchor_date = today
        self.anchor_year = today.year
        self.custom_start, self.custom_end = _week_range(today)
        self.init_ui()
        self._apply_mode_range()
        self.refresh_all()

    def init_ui(self):
        layout = QVBoxLayout(self)

        # Keep the database reset action visible across all report tabs.
        clear_row = QHBoxLayout()
        self.btn_clear_db = QPushButton("清除数据库")
        self.btn_clear_db.setStyleSheet(
            "color: #F56C6C; font-weight: bold; padding: 6px 12px; "
            "border: 1px solid #FBC4C4; border-radius: 4px; background: #FEF0F0;"
        )
        self.btn_clear_db.setToolTip("清空打卡、薪水、补贴等全部业务数据")
        self.btn_clear_db.clicked.connect(self._on_clear_database)
        clear_row.addWidget(self.btn_clear_db)
        clear_row.addStretch()
        layout.addLayout(clear_row)

        self.tabs = QTabWidget()
        self.tabs.addTab(QWidget(), "按周")
        self.tabs.addTab(QWidget(), "按月")
        self.tabs.addTab(QWidget(), "按年")
        self.tabs.addTab(QWidget(), "自定义")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(self.tabs)

        time_layout = QHBoxLayout()
        self.btn_prev = QPushButton("<")
        self.btn_next = QPushButton(">")
        self.btn_pick = QPushButton("选择时间")
        self.lbl_time = QLabel("")
        self.lbl_time.setAlignment(Qt.AlignCenter)
        self.lbl_time.setStyleSheet("font-weight: bold;")
        time_layout.addWidget(self.btn_prev)
        time_layout.addWidget(self.lbl_time, stretch=1)
        time_layout.addWidget(self.btn_next)
        time_layout.addWidget(self.btn_pick)
        layout.addLayout(time_layout)

        self.btn_prev.clicked.connect(self._on_prev)
        self.btn_next.clicked.connect(self._on_next)
        self.btn_pick.clicked.connect(self._on_pick)

        self.income_lbl = QLabel("￥0.00 (+0%)")
        self.income_lbl.setStyleSheet(
            "font-size: 24px; color: #F56C6C; font-weight: bold; padding: 10px;"
        )
        layout.addWidget(self.income_lbl, alignment=Qt.AlignCenter)

        self.detail_lbl = QLabel("")
        self.detail_lbl.setStyleSheet("color: #606266;")
        layout.addWidget(self.detail_lbl, alignment=Qt.AlignCenter)

        charts = QHBoxLayout()
        self.bar_canvas = FigureCanvas(Figure(figsize=(4.2, 3)))
        self.bar_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.pie_canvas = FigureCanvas(Figure(figsize=(3.5, 3)))
        self.pie_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        charts.addWidget(self.bar_canvas, stretch=3)
        charts.addWidget(self.pie_canvas, stretch=2)
        layout.addLayout(charts)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["日期", "星期", "工时", "总收入"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.cellClicked.connect(self._on_table_click)
        layout.addWidget(self.table)
        self._table_dates = []

    def _on_tab_changed(self, index: int):
        self.mode = index
        self._apply_mode_range()
        self.refresh_all()

    def _on_clear_database(self):
        if not confirm_zh(
            self,
            "确认",
            "确定清除所有数据？此操作不可恢复。",
            default_no=True,
        ):
            return
        clear_all_user_data()
        QMessageBox.information(self, "完成", "已清除所有数据。")
        self.refresh_all()
        home = getattr(self.main_window, "page_home", None)
        if home is not None:
            if hasattr(home, "calendar"):
                home.calendar.render_calendar()
            if hasattr(home, "refresh_dashboard"):
                home.refresh_dashboard()
        sal = getattr(self.main_window, "page_salary", None)
        if sal is not None and hasattr(sal, "refresh_list"):
            sal.refresh_list()
        sub = getattr(self.main_window, "page_subsidy", None)
        if sub is not None and hasattr(sub, "refresh_list"):
            sub.refresh_list()

    def _apply_mode_range(self):
        if self.mode == 0:
            self.range_start, self.range_end = _week_range(self.anchor_date)
        elif self.mode == 1:
            self.range_start, self.range_end = _month_range(self.anchor_date)
        elif self.mode == 2:
            self.range_start, self.range_end = _year_range(self.anchor_year)
        else:
            self.range_start, self.range_end = self.custom_start, self.custom_end

    def _set_time_label(self):
        if self.mode == 0:
            s, e = self.range_start, self.range_end
            self.lbl_time.setText(
                f"{s.year}/{s.month}/{s.day} - {e.year}/{e.month}/{e.day} (周)"
            )
        elif self.mode == 1:
            d = self.anchor_date
            self.lbl_time.setText(f"{d.year}年{d.month}月")
        elif self.mode == 2:
            self.lbl_time.setText(f"{self.anchor_year}年")
        else:
            s, e = self.range_start, self.range_end
            self.lbl_time.setText(f"{s} ~ {e}")

    def _on_prev(self):
        if self.mode == 0:
            self.anchor_date -= datetime.timedelta(days=7)
        elif self.mode == 1:
            self.anchor_date = _shift_month(self.anchor_date, -1)
        elif self.mode == 2:
            self.anchor_year -= 1
        else:
            span = (self.custom_end - self.custom_start).days + 1
            self.custom_start -= datetime.timedelta(days=span)
            self.custom_end -= datetime.timedelta(days=span)
        self._apply_mode_range()
        self.refresh_all()

    def _on_next(self):
        if self.mode == 0:
            self.anchor_date += datetime.timedelta(days=7)
        elif self.mode == 1:
            self.anchor_date = _shift_month(self.anchor_date, 1)
        elif self.mode == 2:
            self.anchor_year += 1
        else:
            span = (self.custom_end - self.custom_start).days + 1
            self.custom_start += datetime.timedelta(days=span)
            self.custom_end += datetime.timedelta(days=span)
        self._apply_mode_range()
        self.refresh_all()

    def _on_pick(self):
        if self.mode == 0:
            dlg = QDialog(self)
            dlg.setWindowTitle("选择周")
            lay = QVBoxLayout(dlg)
            cal = QCalendarWidget()
            cal.setSelectedDate(
                QDate(
                    self.anchor_date.year,
                    self.anchor_date.month,
                    self.anchor_date.day,
                )
            )
            lay.addWidget(cal)
            ok = QPushButton("确定")
            ok.clicked.connect(dlg.accept)
            lay.addWidget(ok)
            if dlg.exec_() == QDialog.Accepted:
                qd = cal.selectedDate()
                self.anchor_date = datetime.date(qd.year(), qd.month(), qd.day())
                self._apply_mode_range()
                self.refresh_all()
        elif self.mode == 1:
            dlg = QDialog(self)
            dlg.setWindowTitle("选择年月")
            form = QFormLayout()
            sp_y = QSpinBox()
            sp_y.setRange(2000, 2100)
            sp_y.setValue(self.anchor_date.year)
            sp_m = QSpinBox()
            sp_m.setRange(1, 12)
            sp_m.setValue(self.anchor_date.month)
            form.addRow("年", sp_y)
            form.addRow("月", sp_m)
            lay = QVBoxLayout(dlg)
            lay.addLayout(form)
            ok = QPushButton("确定")
            ok.clicked.connect(dlg.accept)
            lay.addWidget(ok)
            if dlg.exec_() == QDialog.Accepted:
                last = calendar.monthrange(sp_y.value(), sp_m.value())[1]
                day = min(self.anchor_date.day, last)
                self.anchor_date = datetime.date(sp_y.value(), sp_m.value(), day)
                self._apply_mode_range()
                self.refresh_all()
        elif self.mode == 2:
            dlg = QDialog(self)
            dlg.setWindowTitle("选择年")
            lay = QVBoxLayout(dlg)
            sp_y = QSpinBox()
            sp_y.setRange(2000, 2100)
            sp_y.setValue(self.anchor_year)
            lay.addWidget(sp_y)
            ok = QPushButton("确定")
            ok.clicked.connect(dlg.accept)
            lay.addWidget(ok)
            if dlg.exec_() == QDialog.Accepted:
                self.anchor_year = sp_y.value()
                self._apply_mode_range()
                self.refresh_all()
        else:
            dlg = QDialog(self)
            dlg.setWindowTitle("自定义区间")
            lay = QVBoxLayout(dlg)
            cal1 = QCalendarWidget()
            cal2 = QCalendarWidget()
            lay.addWidget(QLabel("起始日期"))
            lay.addWidget(cal1)
            lay.addWidget(QLabel("结束日期"))
            lay.addWidget(cal2)
            ok = QPushButton("确定")
            ok.clicked.connect(dlg.accept)
            lay.addWidget(ok)
            if dlg.exec_() == QDialog.Accepted:
                q1 = cal1.selectedDate()
                q2 = cal2.selectedDate()
                d1 = datetime.date(q1.year(), q1.month(), q1.day())
                d2 = datetime.date(q2.year(), q2.month(), q2.day())
                if d2 <= d1:
                    QMessageBox.warning(self, "提示", "结束日期必须大于起始日期")
                    return
                self.custom_start, self.custom_end = d1, d2
                self._apply_mode_range()
                self.refresh_all()

    def refresh_all(self):
        self._set_time_label()
        self._refresh_dashboard()
        self._refresh_charts()
        self._refresh_table()

    def _refresh_dashboard(self):
        s, e = self.range_start, self.range_end
        summary = CalcService.get_range_summary(s, e)
        inc = summary["total_income"]
        pct = summary["pct_vs_prev"]
        sign = "+" if pct >= 0 else ""
        self.income_lbl.setText(f"￥{inc:.2f} ({sign}{pct:.1f}%)")
        self.detail_lbl.setText(
            f"平均日薪: ￥{summary['avg_daily_income']:.2f} | "
            f"平均日工时: {summary['avg_daily_hours']:.2f}h | "
            f"最高连勤: {summary['max_streak']}天"
        )

    def _refresh_charts(self):
        s, e = self.range_start, self.range_end
        summary = CalcService.get_range_summary(s, e)
        daily = CalcService.get_range_daily_hours(s, e)

        self.bar_canvas.figure.clear()
        ax = self.bar_canvas.figure.add_subplot(111)
        n = len(daily)
        ys = [h for _, h in daily]
        ax.bar(range(n), ys, color="#409EFF")
        ax.set_xticks(range(n))
        ax.tick_params(axis="x", labelbottom=False)
        ax.set_ylabel("工时 (h)")
        ax.set_title("每日工时")
        self.bar_canvas.figure.tight_layout()
        self.bar_canvas.draw()

        self.pie_canvas.figure.clear()
        axp = self.pie_canvas.figure.add_subplot(111)
        base = max(summary["base_total"], 0.0)
        sub = max(summary["subsidy_total"], 0.0)
        ded = max(summary["deduction_total"], 0.0)
        sizes = [base, sub, ded]
        labels = ["基础薪水", "补贴", "扣款"]
        pie_colors = ["#A8D4F5", "#B8E6B8", "#F5B8B8"]
        if sum(sizes) < 1e-6:
            sizes = [1.0]
            labels = ["无数据"]
            pie_colors = ["#E0E0E0"]
        axp.pie(
            sizes,
            labels=labels,
            autopct="%1.0f%%",
            textprops={"fontsize": 8},
            colors=pie_colors,
        )
        axp.set_title("总收入构成")
        self.pie_canvas.figure.tight_layout()
        self.pie_canvas.draw()

    def _refresh_table(self):
        s, e = self.range_start, self.range_end
        rows = CalcService.get_range_records_table(s, e)
        self.table.setRowCount(len(rows))
        self._table_dates = []
        for r, row in enumerate(rows):
            d = row["date"]
            self._table_dates.append(d)
            self.table.setItem(r, 0, QTableWidgetItem(d.strftime("%Y-%m-%d")))
            self.table.setItem(r, 1, QTableWidgetItem(WEEKDAYS[d.weekday()]))
            self.table.setItem(r, 2, QTableWidgetItem(f"{row['hours']:.1f}h"))
            self.table.setItem(r, 3, QTableWidgetItem(f"￥{row['income']:.2f}"))

    def _on_table_click(self, row: int, _col: int):
        if row < 0 or row >= len(getattr(self, "_table_dates", [])):
            return
        d = self._table_dates[row]
        home = self.main_window.page_home
        dlg = QuickPunchDialog(d, self, home_page=home)
        dlg.exec_()
        if hasattr(home, "calendar"):
            home.calendar.render_calendar()
        if hasattr(home, "refresh_dashboard"):
            home.refresh_dashboard()
        self.refresh_all()
