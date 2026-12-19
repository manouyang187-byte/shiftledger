# views/pages/home_page.py
import datetime

from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QGridLayout,
    QSizePolicy,
)

from PyQt5.QtCore import Qt

from ..components.calendar_widget import CustomCalendar
from ..dialogs.quick_punch import QuickPunchDialog, BatchPunchDialog, BatchSettleDialog
from database.calc_service import CalcService

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


class HomePage(QWidget):
    def __init__(self, parent_window):
        super().__init__()
        self.parent_window = parent_window
        self.selected_date = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        top_bar = QHBoxLayout()
        self.lbl_date = QLabel()
        self.lbl_date.setStyleSheet("font-size: 18px; font-weight: bold;")
        self._refresh_header_date()

        btn_batch_punch = QPushButton("批量打卡")
        btn_batch_settle = QPushButton("批量结算")

        btn_batch_punch.clicked.connect(
            lambda: BatchPunchDialog(self).exec_()
        )
        btn_batch_settle.clicked.connect(
            lambda: BatchSettleDialog(self).exec_()
        )

        top_bar.addWidget(self.lbl_date)
        top_bar.addStretch()
        top_bar.addWidget(btn_batch_punch)
        top_bar.addWidget(btn_batch_settle)
        layout.addLayout(top_bar)

        self.board_container = QWidget()
        self.board_container.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed
        )

        board_layout = QGridLayout(self.board_container)
        board_layout.setVerticalSpacing(2)

        labels = ["总工时", "时薪", "补贴+扣款", "总收入"]
        self.board_values = []
        for i in range(4):
            lbl_title = QLabel(labels[i])
            lbl_title.setStyleSheet("color: #909399; font-size: 13px;")
            lbl_val = QLabel("—")
            lbl_val.setStyleSheet(
                "font-size: 16px; font-weight: bold; color: #303133;"
            )
            board_layout.addWidget(lbl_title, 0, i, Qt.AlignCenter)
            board_layout.addWidget(lbl_val, 1, i, Qt.AlignCenter)
            self.board_values.append(lbl_val)

        layout.addWidget(self.board_container)

        self.calendar = CustomCalendar(mode="single")
        self.calendar.selection_changed.connect(self.on_selection_changed)
        self.calendar.month_changed.connect(self.on_month_changed)
        layout.addWidget(self.calendar)

        self.btn_quick = QPushButton("快捷打卡")
        self.btn_quick.setStyleSheet(
            "background-color: #409EFF; color: white; height: 40px; font-size: 16px;"
        )
        self.btn_quick.clicked.connect(self.open_quick_punch)
        layout.addWidget(self.btn_quick)

        self.on_selection_changed(sorted(list(self.calendar.selected_dates)))
        self.refresh_dashboard()

    def _refresh_header_date(self):
        t = datetime.date.today()
        self.lbl_date.setText(
            f"{t.year}年{t.month}月{t.day}日 {WEEKDAYS[t.weekday()]}"
        )

    def on_month_changed(self, year: int, month: int):
        self.refresh_dashboard()

    def on_selection_changed(self, selected_dates):
        if selected_dates:
            self.selected_date = selected_dates[0]
            self.btn_quick.setText(
                f"快捷打卡 (已选: {self.selected_date.month}月{self.selected_date.day}日)"
            )
        else:
            self.selected_date = None
            self.btn_quick.setText("快捷打卡")
        self.refresh_dashboard()

    def refresh_dashboard(self):
        y = self.calendar.current_year
        m = self.calendar.current_month
        s = CalcService.get_month_summary(y, m)
        th = s["total_hours"]
        rate = s["weighted_hourly_rate"]
        net = s["subsidy_net"]
        inc = s["total_income"]

        self.board_values[0].setText(f"{th:.1f}h")
        self.board_values[1].setText(f"￥{rate:.2f}")
        sign = "+" if net >= 0 else ""
        self.board_values[2].setText(f"{sign}￥{net:.2f}")
        self.board_values[3].setText(f"￥{inc:.2f}")

    def open_quick_punch(self):
        if self.selected_date:
            dialog = QuickPunchDialog(self.selected_date, self)
            dialog.exec_()
