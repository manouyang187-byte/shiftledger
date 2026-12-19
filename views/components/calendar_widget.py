# views/components/calendar_widget.py
import datetime
import calendar
from PyQt5.QtWidgets import (QWidget, QGridLayout, QLabel, QVBoxLayout,
                             QPushButton, QHBoxLayout, QFrame, QSizePolicy)
from PyQt5.QtCore import Qt, pyqtSignal

try:
    from zhdate import ZhDate

    def _lunar_day_cn(lunar_day: int) -> str:
        if lunar_day <= 0 or lunar_day > 30:
            return ""
        n = "一二三四五六七八九十"
        if 1 <= lunar_day <= 10:
            if lunar_day == 10:
                return "初十"
            return "初" + n[lunar_day - 1]
        if 11 <= lunar_day <= 19:
            return "十" + n[lunar_day - 11]
        if lunar_day == 20:
            return "二十"
        if 21 <= lunar_day <= 29:
            return "廿" + n[lunar_day - 21]
        if lunar_day == 30:
            return "三十"
        return ""

    def lunar_label_for_date(d: datetime.date) -> str:
        z = ZhDate.from_datetime(datetime.datetime(d.year, d.month, d.day))
        return _lunar_day_cn(z.lunar_day)
except Exception:
    def lunar_label_for_date(d: datetime.date) -> str:
        return ""

from database.work_service import WorkService


class DayCell(QFrame):
    clicked = pyqtSignal(object)

    def __init__(
        self,
        date_obj=None,
        lunar_text="",
        remark="",
        status="default",
        is_selected=False,
        selection_style="default",
    ):
        super().__init__()
        self.date_obj = date_obj
        self.status = status
        self.is_selected = is_selected
        self.selection_style = selection_style

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(40, 40)

        if self.date_obj:
            self.init_ui(lunar_text, remark)

        self.update_style()

    def init_ui(self, lunar, remark):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 3, 6, 3)
        layout.setSpacing(0)

        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(0, 0, 0, 0)

        self.lbl_day = QLabel(str(self.date_obj.day))
        self.lbl_lunar = QLabel(lunar)
        self.lbl_lunar.setAlignment(Qt.AlignRight | Qt.AlignTop)

        top_layout.addWidget(self.lbl_day)
        top_layout.addWidget(self.lbl_lunar)
        layout.addLayout(top_layout)

        self.lbl_remark = QLabel(remark)
        self.lbl_remark.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.lbl_remark)

    def update_style(self):
        if not self.date_obj:
            self.setStyleSheet("""
                DayCell {
                    background-color: #F4F4F5;
                    border-right: 1px solid black;
                    border-bottom: 1px solid black;
                }
            """)
            return

        bg_color = "white"
        text_color = "#303133"
        lunar_color = "#909399"
        remark_color = "#E6A23C"
        day_font_weight = "normal"

        if self.status == "punched":
            bg_color = "#E1F3D8"
        elif self.status == "settled":
            bg_color = "#67C23A"
            text_color = "white"
            lunar_color = "#E1F3D8"
        elif self.status == "future":
            bg_color = "#F4F4F5"
            text_color = "#C0C4CC"

        if self.is_selected:
            if self.selection_style == "batch_punch":
                bg_color = "#C8E6C9"
                text_color = "#303133"
                lunar_color = "#606266"
                remark_color = "#303133"
            elif self.selection_style == "batch_settle":
                bg_color = "#1B5E20"
                text_color = "white"
                lunar_color = "#E8F5E9"
                remark_color = "white"
            else:
                bg_color = "#8CC5FF"
                text_color = "white"
                lunar_color = "#F4F4F5"
                remark_color = "white"

        if (
            self.date_obj == datetime.date.today()
            and not self.is_selected
            and self.status != "settled"
        ):
            text_color = "red"
            day_font_weight = "bold"

        self.lbl_day.setStyleSheet(
            f"color: {text_color}; font-size: 16px; font-weight: {day_font_weight}; background: transparent; border: none;"
        )
        self.lbl_lunar.setStyleSheet(
            f"color: {lunar_color}; font-size: 10px; background: transparent; border: none;"
        )
        self.lbl_remark.setStyleSheet(
            f"color: {remark_color}; font-size: 10px; background: transparent; border: none;"
        )

        self.setStyleSheet(f"""
            DayCell {{
                background-color: {bg_color};
                border-right: 1px solid black;
                border-bottom: 1px solid black;
            }}
        """)

    def mousePressEvent(self, event):
        if self.date_obj:
            self.clicked.emit(self.date_obj)


class CustomCalendar(QWidget):
    selection_changed = pyqtSignal(list)
    month_changed = pyqtSignal(int, int)

    def __init__(self, mode="single", selection_style="default"):
        super().__init__()
        self.mode = mode
        self.selection_style = selection_style
        self.selected_dates = set()

        today = datetime.date.today()
        self.current_year = today.year
        self.current_month = today.month

        if self.mode == "single":
            self.selected_dates = {today}

        self.init_ui()
        self.render_calendar()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        ctrl_layout = QHBoxLayout()
        self.btn_prev = QPushButton("上个月")
        self.btn_today = QPushButton("今天")
        self.btn_next = QPushButton("下个月")

        self.lbl_title = QLabel()
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setStyleSheet("font-size: 15px; font-weight: bold;")

        ctrl_layout.addWidget(self.btn_prev)
        ctrl_layout.addWidget(self.lbl_title)
        ctrl_layout.addWidget(self.btn_today)
        ctrl_layout.addWidget(self.btn_next)
        main_layout.addLayout(ctrl_layout)

        self.btn_prev.clicked.connect(self.go_prev_month)
        self.btn_next.clicked.connect(self.go_next_month)
        self.btn_today.clicked.connect(self.go_today)

        self.grid_container = QFrame()
        self.grid_container.setStyleSheet(
            "QFrame { border-top: 1px solid black; border-left: 1px solid black; background-color: white; }"
        )
        self.grid_layout = QGridLayout(self.grid_container)
        self.grid_layout.setSpacing(0)
        self.grid_layout.setContentsMargins(0, 0, 0, 0)

        main_layout.addWidget(self.grid_container)

    def render_calendar(self):
        self.lbl_title.setText(f"{self.current_year}年 {self.current_month}月")

        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        days = ["一", "二", "三", "四", "五", "六", "日"]
        for col, d in enumerate(days):
            lbl = QLabel(d)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setStyleSheet(
                "background-color: #F5F7FA; font-weight: bold; padding: 8px 0; border-right: 1px solid black; border-bottom: 1px solid black;"
            )
            self.grid_layout.addWidget(lbl, 0, col)

        first_weekday, num_days = calendar.monthrange(
            self.current_year, self.current_month
        )

        row = 1
        col = first_weekday
        today = datetime.date.today()

        records = WorkService.get_month_records(self.current_year, self.current_month)

        for i in range(first_weekday):
            self.grid_layout.addWidget(DayCell(), row, i)

        for day in range(1, num_days + 1):
            date_obj = datetime.date(self.current_year, self.current_month, day)

            lunar_text = lunar_label_for_date(date_obj)

            status = "default"
            remark = ""
            if date_obj > today:
                status = "future"
            else:
                info = records.get(date_obj)
                if info:
                    remark = info.get("remark", "") or ""
                    if info.get("settled"):
                        status = "settled"
                    else:
                        status = "punched"

            is_sel = date_obj in self.selected_dates
            cell = DayCell(
                date_obj,
                lunar_text,
                remark,
                status,
                is_selected=is_sel,
                selection_style=self.selection_style,
            )

            cell.clicked.connect(self.on_day_clicked)
            self.grid_layout.addWidget(cell, row, col)

            col += 1
            if col > 6:
                col = 0
                row += 1

        while row < 7:
            while col < 7:
                self.grid_layout.addWidget(DayCell(), row, col)
                col += 1
            col = 0
            row += 1

    def on_day_clicked(self, date_obj):
        if self.mode == "single":
            if date_obj in self.selected_dates:
                self.selected_dates.clear()
            else:
                self.selected_dates = {date_obj}
        elif self.mode == "multiple":
            if date_obj in self.selected_dates:
                self.selected_dates.remove(date_obj)
            else:
                self.selected_dates.add(date_obj)

        self.render_calendar()
        self.selection_changed.emit(sorted(list(self.selected_dates)))

    def go_prev_month(self):
        if self.current_month == 1:
            self.current_month = 12
            self.current_year -= 1
        else:
            self.current_month -= 1
        self.render_calendar()
        self.month_changed.emit(self.current_year, self.current_month)

    def go_next_month(self):
        if self.current_month == 12:
            self.current_month = 1
            self.current_year += 1
        else:
            self.current_month += 1
        self.render_calendar()
        self.month_changed.emit(self.current_year, self.current_month)

    def go_today(self):
        today = datetime.date.today()
        self.current_year = today.year
        self.current_month = today.month
        if self.mode == "single":
            self.selected_dates = {today}
        else:
            self.selected_dates.add(today)
        self.render_calendar()
        self.selection_changed.emit(sorted(list(self.selected_dates)))
        self.month_changed.emit(self.current_year, self.current_month)
