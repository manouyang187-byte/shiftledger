# views/pages/subsidy_page.py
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
    QGridLayout,
    QMessageBox,
    QScrollArea,
    QFrame,
    QSizePolicy,
)
from PyQt5.QtCore import Qt, pyqtSignal

from database.setup_service import SetupService
from ..utils_zh import confirm_zh

SUBSIDY_TAGS = [
    "餐补",
    "交通补贴",
    "全勤奖",
    "房补",
    "加班津贴",
    "绩效奖金",
    "话补",
    "夜班津贴",
    "高温补贴",
    "出差补贴",
    "过节费",
    "岗位津贴",
    "工龄奖",
    "技能津贴",
    "电脑补贴",
]

DEDUCTION_TAGS = [
    "迟到扣款",
    "请假扣款",
    "旷工扣款",
    "社保代扣",
    "公积金代扣",
    "个税代扣",
    "早退扣款",
    "违纪罚款",
    "水电费代扣",
    "餐费代扣",
    "损坏赔偿",
    "工服押金",
]


class SubsidyDialog(QDialog):
    saved = pyqtSignal()

    def __init__(self, parent=None, subsidy_row=None):
        super().__init__(parent)
        self._subsidy_id = subsidy_row["id"] if subsidy_row else None
        self.setWindowTitle("修改补贴与扣款" if subsidy_row else "添加补贴与扣款")
        self.setFixedWidth(380)
        self.init_ui()
        if subsidy_row:
            self.le_name.setText(subsidy_row["name"])
            idx = self.cb_type.findText(subsidy_row["subsidy_type"])
            if idx >= 0:
                self.cb_type.setCurrentIndex(idx)
            self.spin_amount.setValue(float(subsidy_row["default_amount"]))

    def init_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("类型:"))
        self.cb_type = QComboBox()
        self.cb_type.addItems(["补贴", "扣款"])
        self.cb_type.currentIndexChanged.connect(self._rebuild_tags)
        layout.addWidget(self.cb_type)

        layout.addWidget(QLabel("名称:"))
        self.le_name = QLineEdit()
        self.le_name.setPlaceholderText("选择下方常见项或手动输入")
        layout.addWidget(self.le_name)

        layout.addWidget(QLabel("默认金额 (元):"))
        self.spin_amount = QDoubleSpinBox()
        self.spin_amount.setRange(0, 10000)
        self.spin_amount.setValue(15.0)
        layout.addWidget(self.spin_amount)

        layout.addWidget(QLabel("常见补贴/扣款 (点击快速填入):"))
        self.tag_container = QWidget()
        self.tag_grid = QGridLayout(self.tag_container)
        self.tag_grid.setSpacing(5)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.tag_container)
        scroll.setMaximumHeight(180)
        layout.addWidget(scroll)

        self._rebuild_tags()

        layout.addStretch()
        btn_save = QPushButton("保存")
        btn_save.setStyleSheet("background-color: #409EFF; color: white;")
        btn_save.clicked.connect(self._on_save)
        layout.addWidget(btn_save)

    def _rebuild_tags(self):
        while self.tag_grid.count():
            item = self.tag_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        tags = SUBSIDY_TAGS if self.cb_type.currentText() == "补贴" else DEDUCTION_TAGS
        row, col = 0, 0
        for tag in tags:
            btn = QPushButton(tag)
            btn.setStyleSheet(
                "background-color: #F4F4F5; color: #606266; border: none; padding: 5px;"
            )
            btn.clicked.connect(lambda checked, text=tag: self.le_name.setText(text))
            self.tag_grid.addWidget(btn, row, col)
            col += 1
            if col > 3:
                col = 0
                row += 1

    def _on_save(self):
        name = self.le_name.text().strip()
        if not name:
            QMessageBox.warning(self, "提示", "请输入名称")
            return
        st = self.cb_type.currentText()
        amt = self.spin_amount.value()
        if self._subsidy_id is None:
            SetupService.add_subsidy(name, st, amt)
        else:
            SetupService.update_subsidy(self._subsidy_id, name, st, amt)
        self.saved.emit()
        self.accept()


class SubsidyPage(QWidget):
    def __init__(self, parent_window):
        super().__init__()
        self._rows_container = None
        self._rows_layout = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        self.lbl_title = QLabel("已创建的补贴与扣款")
        self.lbl_title.setStyleSheet(
            "font-size: 16px; font-weight: bold; padding: 8px 0; color: #303133;"
        )
        self.lbl_title.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        layout.addWidget(self.lbl_title, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet(
            "QScrollArea { border: 1px solid #EBEEF5; border-radius: 4px; background: #FFFFFF; }"
        )

        self._rows_container = QWidget()
        self._rows_layout = QVBoxLayout(self._rows_container)
        self._rows_layout.setContentsMargins(4, 4, 4, 4)
        self._rows_layout.setSpacing(6)
        self._rows_layout.addStretch(1)

        scroll.setWidget(self._rows_container)
        layout.addWidget(scroll, 1)

        btn_add = QPushButton("+ 添加补贴与扣款")
        btn_add.setStyleSheet(
            "background-color: #E6A23C; color: white; height: 40px; font-size: 16px;"
        )
        btn_add.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        btn_add.clicked.connect(self.open_add_dialog)
        layout.addWidget(btn_add, 0)

        self.refresh_list()

    @staticmethod
    def _name_badge(row: dict) -> QLabel:
        """Use white on dark green for allowances and dark gray on light red for deductions."""
        lbl = QLabel(row["name"])
        lbl.setWordWrap(False)
        if row["subsidy_type"] == "补贴":
            lbl.setStyleSheet(
                """
                QLabel {
                    background-color: #2E7D32;
                    color: #FFFFFF;
                    padding: 6px 10px;
                    border-radius: 4px;
                    font-size: 14px;
                }
                """
            )
        else:
            lbl.setStyleSheet(
                """
                QLabel {
                    background-color: #FFCDD2;
                    color: #303133;
                    padding: 6px 12px;
                    border-radius: 4px;
                    font-size: 14px;
                }
                """
            )
        lbl.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        return lbl

    def refresh_list(self):
        while self._rows_layout.count() > 1:
            item = self._rows_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        for row in SetupService.get_all_subsidies():
            fr = self._make_row_frame(row)
            self._rows_layout.insertWidget(self._rows_layout.count() - 1, fr)

    def _make_row_frame(self, row: dict) -> QFrame:
        sid = int(row["id"])
        fr = QFrame()
        fr.setObjectName("subsidyRow")
        fr.setStyleSheet(
            "#subsidyRow { background: #FFFFFF; border: 1px solid #EBEEF5; border-radius: 4px; }"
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

        _arrow_sz = 26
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

        name_badge = self._name_badge(row)
        h.addWidget(arrow_wrap)
        h.addWidget(name_badge, 0)
        h.addStretch(1)

        lbl_amt = QLabel(f"{row['default_amount']:.1f} 元")
        lbl_amt.setWordWrap(False)
        lbl_amt.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl_amt.setMinimumWidth(72)
        lbl_amt.setStyleSheet("color: #303133; font-size: 14px;")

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

        h.addWidget(lbl_amt)
        h.addWidget(btn_edit)
        h.addWidget(btn_del)
        return fr

    def _move_row(self, subsidy_id: int, delta: int) -> None:
        ids = [int(r["id"]) for r in SetupService.get_all_subsidies()]
        if subsidy_id not in ids:
            return
        i = ids.index(subsidy_id)
        j = i + delta
        if j < 0 or j >= len(ids):
            return
        ids[i], ids[j] = ids[j], ids[i]
        SetupService.update_subsidy_sort_order(ids)
        self.refresh_list()

    def _open_edit_dialog(self, subsidy_id: int):
        row = SetupService.get_subsidy_by_id(subsidy_id)
        if not row:
            return
        dialog = SubsidyDialog(self, subsidy_row=row)
        dialog.saved.connect(self.refresh_list)
        dialog.exec_()

    def _confirm_hide(self, subsidy_id: int):
        if not confirm_zh(
            self,
            "确认",
            "该条目将从列表中移除（历史打卡中的引用仍保留）。是否继续？",
            default_no=True,
        ):
            return
        SetupService.hide_subsidy(subsidy_id)
        self.refresh_list()

    def open_add_dialog(self):
        dialog = SubsidyDialog(self, subsidy_row=None)
        dialog.saved.connect(self.refresh_list)
        dialog.exec_()
