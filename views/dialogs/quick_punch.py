# views/dialogs/quick_punch.py
import datetime
from typing import Dict, List, Optional, Tuple

from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QDoubleSpinBox,
    QPushButton,
    QLineEdit,
    QScrollArea,
    QWidget,
    QCheckBox,
    QMessageBox,
    QSizePolicy,
)
from PyQt5.QtCore import Qt

from database.setup_service import SetupService
from database.work_service import WorkService
from database.calc_service import CalcService
from ..components.calendar_widget import CustomCalendar
from ..utils_zh import confirm_zh

WEEKDAYS = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]


class PunchFormWidget(QWidget):
    """Select a saved rate, enter hours and choose adjustments."""

    def __init__(self, parent=None, extra_salary_ids=None, extra_subsidy_ids=None):
        super().__init__(parent)
        self._extra_salary_ids = extra_salary_ids
        self._extra_subsidy_ids = extra_subsidy_ids
        self._subsidy_rows: Dict[int, Tuple[QCheckBox, QDoubleSpinBox]] = {}
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(QLabel("薪水标准:"))
        self.cb_salary = QComboBox()
        layout.addWidget(self.cb_salary)

        layout.addWidget(QLabel("工作时长:"))
        self.spin_hours = QDoubleSpinBox()
        self.spin_hours.setRange(0, 24)
        self.spin_hours.setSingleStep(0.5)
        self.spin_hours.setValue(8.0)
        self.spin_hours.setSuffix(" h")
        self.spin_hours.setStyleSheet("font-size: 18px;")
        layout.addWidget(self.spin_hours)

        self.subsidy_area = QWidget()
        self.subsidy_layout = QVBoxLayout(self.subsidy_area)
        self.subsidy_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.subsidy_area)
        scroll.setMinimumHeight(120)
        scroll.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        layout.addWidget(QLabel("当日补贴/扣款（勾选并填写金额）:"))
        layout.addWidget(scroll)

        self.refresh_lists()

    def refresh_lists(self, extra_salary_ids=None, extra_subsidy_ids=None):
        if extra_salary_ids is not None:
            self._extra_salary_ids = extra_salary_ids
        if extra_subsidy_ids is not None:
            self._extra_subsidy_ids = extra_subsidy_ids
        self.cb_salary.clear()
        for s in SetupService.get_salaries_for_dropdown(self._extra_salary_ids):
            label = f"{s['name']} ({s['hourly_rate']:.1f}元/h · {s['salary_type']})"
            self.cb_salary.addItem(label, s["id"])

        while self.subsidy_layout.count():
            item = self.subsidy_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self._subsidy_rows.clear()

        for sub in SetupService.get_subsidies_for_dropdown(self._extra_subsidy_ids):
            row = QHBoxLayout()
            cb = QCheckBox(f"{sub['name']} [{sub['subsidy_type']}]")
            sp = QDoubleSpinBox()
            sp.setRange(0, 100000)
            sp.setValue(float(sub["default_amount"]))
            sp.setEnabled(False)
            cb.stateChanged.connect(lambda st, spin=sp: spin.setEnabled(st == Qt.Checked))
            row.addWidget(cb)
            row.addWidget(sp)
            wrap = QWidget()
            wrap.setLayout(row)
            self.subsidy_layout.addWidget(wrap)
            self._subsidy_rows[int(sub["id"])] = (cb, sp)

    def get_salary_id(self) -> Optional[int]:
        if self.cb_salary.count() == 0:
            return None
        return int(self.cb_salary.currentData())

    def get_hours(self) -> float:
        return float(self.spin_hours.value())

    def get_subsidies(self) -> List[Tuple[int, float]]:
        out: List[Tuple[int, float]] = []
        for sid, (cb, sp) in self._subsidy_rows.items():
            if cb.isChecked():
                out.append((sid, float(sp.value())))
        return out

    def apply_punch_detail(self, detail: dict) -> None:
        sid = int(detail["salary_id"])
        for i in range(self.cb_salary.count()):
            if int(self.cb_salary.itemData(i)) == sid:
                self.cb_salary.setCurrentIndex(i)
                break
        self.spin_hours.setValue(float(detail["hours"]))
        sel = {int(x[0]): float(x[1]) for x in detail.get("subsidies", [])}
        for sub_id, (cb, sp) in self._subsidy_rows.items():
            if sub_id in sel:
                cb.setChecked(True)
                sp.setValue(sel[sub_id])
            else:
                cb.setChecked(False)


class QuickPunchDialog(QDialog):
    def __init__(self, day: datetime.date, parent=None, home_page=None):
        super().__init__(parent)
        self.day = day
        self._home = home_page if home_page is not None else parent
        self._detail = WorkService.get_punch_detail(self.day)
        self.setWindowTitle("快捷打卡")
        self.setMinimumWidth(340)
        self.init_ui()
        self._load_existing()

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.lbl_title = QLabel()
        self.lbl_title.setAlignment(Qt.AlignCenter)
        self.lbl_title.setStyleSheet("font-size: 16px; font-weight: bold;")
        layout.addWidget(self.lbl_title)
        self._update_title()

        extra = [self._detail["salary_id"]] if self._detail else None
        extra_sub = (
            [int(x[0]) for x in self._detail.get("subsidies", [])]
            if self._detail
            else None
        )
        self.form = PunchFormWidget(
            self, extra_salary_ids=extra, extra_subsidy_ids=extra_sub
        )
        layout.addWidget(self.form)

        self.le_remark = QLineEdit()
        self.le_remark.setPlaceholderText("请输入备注 (如：晚班、代班)")
        layout.addWidget(QLabel("备注:"))
        layout.addWidget(self.le_remark)

        btn_layout = QHBoxLayout()
        self.btn_del = QPushButton("删除该日记录")
        self.btn_del.setStyleSheet("background: #F56C6C; color: white;")
        self.btn_del.clicked.connect(self._on_delete)
        self.btn_save = QPushButton("保存")
        self.btn_save.setStyleSheet("background: #67C23A; color: white;")
        self.btn_save.clicked.connect(self._on_save)

        btn_layout.addWidget(self.btn_del)
        btn_layout.addWidget(self.btn_save)
        layout.addLayout(btn_layout)

    def _update_title(self):
        d = self.day
        self.lbl_title.setText(
            f"{d.year}年{d.month}月{d.day}日 {WEEKDAYS[d.weekday()]}"
        )

    def _load_existing(self):
        if self._detail:
            self.form.apply_punch_detail(self._detail)
            self.le_remark.setText(self._detail.get("remark", ""))
            self.btn_del.setVisible(True)
        else:
            self.btn_del.setVisible(False)

    def _on_save(self):
        sid = self.form.get_salary_id()
        if sid is None:
            QMessageBox.warning(self, "提示", "请先在「薪水」页添加至少一条薪水标准。")
            return
        subs = self.form.get_subsidies()
        WorkService.punch_day(
            self.day,
            sid,
            self.form.get_hours(),
            self.le_remark.text().strip(),
            subs,
            settled=None,
        )
        self._notify_home()
        self.accept()

    def _on_delete(self):
        if not confirm_zh(
            self,
            "确认",
            "确定删除该日打卡记录？",
            default_no=True,
        ):
            return
        WorkService.delete_punch(self.day)
        self._notify_home()
        self.accept()

    def _notify_home(self):
        if self._home is not None:
            if hasattr(self._home, "calendar"):
                self._home.calendar.render_calendar()
            if hasattr(self._home, "refresh_dashboard"):
                self._home.refresh_dashboard()


class BatchPunchDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._home = parent
        self.setWindowTitle("批量打卡")
        self.setMinimumWidth(400)
        self.selected_dates: List[datetime.date] = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.calendar = CustomCalendar(mode="multiple", selection_style="batch_punch")
        self.calendar.selection_changed.connect(self.update_selection)
        layout.addWidget(self.calendar)

        self.lbl_status = QLabel("已选 0 天")
        self.lbl_status.setStyleSheet("color: #E6A23C; font-weight: bold;")
        layout.addWidget(self.lbl_status, alignment=Qt.AlignCenter)

        self.form = PunchFormWidget(self)
        layout.addWidget(self.form)

        btn_confirm = QPushButton("保存选中的日期打卡")
        btn_confirm.setStyleSheet("background: #409EFF; color: white;")
        btn_confirm.clicked.connect(self._on_confirm)
        layout.addWidget(btn_confirm)

    def update_selection(self, dates):
        self.selected_dates = dates
        self.lbl_status.setText(f"已选 {len(dates)} 天")

    def _on_confirm(self):
        if not self.selected_dates:
            QMessageBox.warning(self, "提示", "请先勾选日期")
            return
        sid = self.form.get_salary_id()
        if sid is None:
            QMessageBox.warning(self, "提示", "请先在「薪水」页添加至少一条薪水标准。")
            return

        dates_sorted = sorted(self.selected_dates)
        existing_list = WorkService.dates_with_punch(dates_sorted)
        existing_set = set(existing_list)
        to_write = list(dates_sorted)
        if existing_set:
            mb = QMessageBox(self)
            mb.setWindowTitle("提示")
            mb.setText(
                f"包含已打卡的日期（{len(existing_set)} 天），是否覆盖原记录？"
            )
            btn_skip = mb.addButton("跳过已打卡", QMessageBox.AcceptRole)
            btn_all = mb.addButton("全部覆盖", QMessageBox.AcceptRole)
            btn_cancel = mb.addButton("取消", QMessageBox.RejectRole)
            mb.exec_()
            clicked = mb.clickedButton()
            if clicked == btn_cancel:
                return
            if clicked == btn_skip:
                to_write = [d for d in dates_sorted if d not in existing_set]
                if not to_write:
                    QMessageBox.information(self, "提示", "没有可写入的日期。")
                    return
            elif clicked == btn_all:
                to_write = dates_sorted

        hours = self.form.get_hours()
        subs = self.form.get_subsidies()
        remark = ""
        for d in to_write:
            WorkService.punch_day(d, sid, hours, remark, subs, settled=None)

        if self._home is not None:
            if hasattr(self._home, "calendar"):
                self._home.calendar.render_calendar()
            if hasattr(self._home, "refresh_dashboard"):
                self._home.refresh_dashboard()
        self.accept()


class BatchSettleDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._home = parent
        self.setWindowTitle("批量结算")
        self.setMinimumWidth(400)
        self.selected_dates: List[datetime.date] = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        self.calendar = CustomCalendar(mode="multiple", selection_style="batch_settle")
        self.calendar.selection_changed.connect(self.update_summary)
        layout.addWidget(self.calendar)

        self.lbl_summary = QLabel("已选 0 天，预计结算总金额：￥0")
        self.lbl_summary.setStyleSheet(
            "color: #F56C6C; font-weight: bold; padding: 10px;"
        )
        layout.addWidget(self.lbl_summary, alignment=Qt.AlignCenter)

        btn_confirm = QPushButton("确认结算")
        btn_confirm.setStyleSheet("background: #67C23A; color: white;")
        btn_confirm.clicked.connect(self._on_confirm)
        layout.addWidget(btn_confirm)

    def update_summary(self, dates):
        self.selected_dates = dates
        total = CalcService.get_settlement_total_for_dates(dates)
        self.lbl_summary.setText(
            f"已选 {len(dates)} 天，预计结算总金额：￥{total:.2f}"
        )

    def _on_confirm(self):
        if not self.selected_dates:
            QMessageBox.warning(self, "提示", "请先勾选要结算的日期")
            return
        WorkService.batch_settle(self.selected_dates)
        if self._home is not None:
            if hasattr(self._home, "calendar"):
                self._home.calendar.render_calendar()
            if hasattr(self._home, "refresh_dashboard"):
                self._home.refresh_dashboard()
        self.accept()
