# views/pages/salary_page.py
"""Keep the heading visible during reordering by avoiding QListWidget.setItemWidget layout recalculations."""
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QDialog,
    QLabel,
    QLineEdit,
    QComboBox,
    QDoubleSpinBox,
    QMessageBox,
    QScrollArea,
    QFrame,
    QSizePolicy,
)
from PyQt5.QtCore import Qt, pyqtSignal

from database.setup_service import SetupService
from ..utils_zh import confirm_zh


class SalaryDialog(QDialog):
    """Add or edit an hourly rate."""

    saved = pyqtSignal()

    def __init__(self, parent=None, salary_row=None):
        super().__init__(parent)
        self._salary_id = salary_row["id"] if salary_row else None
        self.setWindowTitle("修改薪水" if salary_row else "添加薪水")
        self.setFixedSize(300, 250)
        self.init_ui()
        if salary_row:
            self.le_name.setText(salary_row["name"])
            idx = self.cb_type.findText(salary_row["salary_type"])
            if idx >= 0:
                self.cb_type.setCurrentIndex(idx)
            self.spin_rate.setValue(float(salary_row["hourly_rate"]))

    def init_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("薪水名称:"))
        self.le_name = QLineEdit()
        self.le_name.setPlaceholderText("如：基础正班")
        layout.addWidget(self.le_name)

        layout.addWidget(QLabel("薪水类型:"))
        self.cb_type = QComboBox()
        self.cb_type.addItems(["正班", "加班"])
        layout.addWidget(self.cb_type)

        layout.addWidget(QLabel("时薪 (元/小时):"))
        self.spin_rate = QDoubleSpinBox()
        self.spin_rate.setRange(0, 1000)
        self.spin_rate.setValue(20.0)
        layout.addWidget(self.spin_rate)

        layout.addStretch()
        btn_save = QPushButton("保存")
        btn_save.setStyleSheet("background-color: #409EFF; color: white;")
        btn_save.clicked.connect(self._on_save)
        layout.addWidget(btn_save)

    def _on_save(self):
        name = self.le_name.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入薪水名称")
            return
        st = self.cb_type.currentText()
        rate = self.spin_rate.value()
        if self._salary_id is None:
            SetupService.add_salary(name, st, rate)
        else:
            SetupService.update_salary(self._salary_id, name, st, rate)
        self.saved.emit()
        self.accept()


class SalaryPage(QWidget):
    def __init__(self, parent_window):
        super().__init__()
        self._rows_container = None
        self._rows_layout = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        self.lbl_title = QLabel("已创建的薪水标准")
        self.lbl_title.setStyleSheet(
            "font-size: 16px; font-weight: bold; padding: 8px 0; color: #303133;"
        )
        self.lbl_title.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        layout.addWidget(self.lbl_title, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: 1px solid #EBEEF5; border-radius: 4px; background: #FFFFFF; }")

        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(4, 4, 4, 4)
        self._rows_layout.setSpacing(6)
        self._rows_layout.addStretch(1)

        scroll.setWidget(self._rows_container)
        layout.addWidget(scroll, 1)

        btn_add = QPushButton("+ 添加薪水")
        btn_add.setStyleSheet(
            "background-color: #67C23A; color: white; height: 40px; font-size: 16px;"
        )
        btn_add.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        btn_add.clicked.connect(self.open_add_dialog)
        layout.addWidget(btn_add, 0)

        self.refresh_list()

    def refresh_list(self):
        while self._rows_layout.count() > 1:
            item = self._rows_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        rows = SetupService.get_all_salaries()
        for row in rows:
            fr = self._make_row_frame(row)
            self._rows_layout.insertWidget(self._rows_layout.count() - 1, fr)

    def _make_row_frame(self, row: dict) -> QFrame:
        sid = int(row["id"])
        fr = QFrame()
        fr.setObjectName("salaryRow")
        fr.setStyleSheet(
            "#salaryRow { background: #FFFFFF; border: 1px solid #EBEEF5; border-radius: 4px; }"
        )
        fr.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)

        h = QHBoxLayout(fr)
        h.setContentsMargins(8, 8, 8, 8)
        h.setSpacing(8)

        arrow_wrap = QWidget()
        arrow_wrap.setFixedWidth(28)
        av = QVBoxLayout(arrow_wrap)
        av.setContentsMargins(0, 0, 0, 0)
        av.setSpacing(0)

        arrow_style = """
            QPushButton {
                color: #000000;
                background: transparent;
                border: none;
                padding: 0px;
                font-size: 14px;
            }
            QPushButton:hover { background: #F0F0F0; border-radius: 2px; }
            QPushButton:pressed { background: #E8E8E8; }
        """

        _arrow_sz = 26
        btn_up = QPushButton("▲")
        btn_up.setCursor(Qt.PointingHandCursor)
        btn_up.setFixedSize(_arrow_sz, _arrow_sz)
        btn_up.setStyleSheet(arrow_style)
        btn_down = QPushButton("▼")
        btn_down.setCursor(Qt.PointingHandCursor)
        btn_down.setFixedSize(_arrow_sz, _arrow_sz)
        btn_down.setStyleSheet(arrow_style)
        btn_up.clicked.connect(lambda checked, s=sid: self._move_row(s, -1))
        btn_down.clicked.connect(lambda checked, s=sid: self._move_row(s, 1))
        av.addWidget(btn_up)
        av.addWidget(btn_down)

        lbl_name = QLabel(row["name"])
        lbl_name.setWordWrap(False)
        lbl_name.setStyleSheet("color: #303133; font-size: 14px;")
        lbl_name.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        lbl_rate = QLabel(f"{row['hourly_rate']:.1f} 元/h")
        lbl_rate.setWordWrap(False)
        lbl_rate.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl_rate.setMinimumWidth(88)
        lbl_rate.setStyleSheet("color: #303133; font-size: 14px;")

        btn_edit = QPushButton("修改")
        btn_edit.setFixedWidth(48)
        btn_edit.setStyleSheet(
            "background-color: #67C23A; color: white; border: none; "
            "border-radius: 4px; padding: 4px;"
        )
        btn_del = QPushButton("删除")
        btn_del.setFixedWidth(48)
        btn_del.setStyleSheet(
            "background-color: #F56C6C; color: white; border: none; "
            "border-radius: 4px; padding: 4px;"
        )
        btn_edit.clicked.connect(lambda checked, s=sid: self._open_edit_dialog(s))
        btn_del.clicked.connect(lambda checked, s=sid: self._confirm_hide(s))

        h.addWidget(arrow_wrap)
        h.addWidget(lbl_name, 1)
        h.addWidget(lbl_rate)
        h.addWidget(btn_edit)
        h.addWidget(btn_del)
        return fr

    def _move_row(self, salary_id: int, delta: int) -> None:
        ids = [int(r["id"]) for r in SetupService.get_all_salaries()]
        if salary_id not in ids:
            return
        i = ids.index(salary_id)
        j = i + delta
        if j < 0 or j >= len(ids):
            return
        ids[i], ids[j] = ids[j], ids[i]
        SetupService.update_salary_sort_order(ids)
        self.refresh_list()

    def _open_edit_dialog(self, salary_id: int):
        row = SetupService.get_salary_by_id(salary_id)
        if not row:
            return
        dialog = SalaryDialog(self, salary_row=row)
        dialog.saved.connect(self.refresh_list)
        dialog.exec_()

    def _confirm_hide(self, salary_id: int):
        if not confirm_zh(
            self,
            "确认",
            "该条目将从薪水列表中移除（历史打卡数据仍保留）。是否继续？",
            default_no=True,
        ):
            return
        SetupService.hide_salary(salary_id)
        self.refresh_list()

    def open_add_dialog(self):
        dialog = SalaryDialog(self, salary_row=None)
        dialog.saved.connect(self.refresh_list)
        dialog.exec_()
