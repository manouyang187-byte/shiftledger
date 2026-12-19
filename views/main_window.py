# views/main_window.py
from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QStackedWidget, QButtonGroup
from PyQt5.QtCore import Qt
from .pages.home_page import HomePage
from .pages.stat_page import StatPage
from .pages.salary_page import SalaryPage
from .pages.subsidy_page import SubsidyPage


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("小宝记账帐")
        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # Page stack
        self.stack = QStackedWidget()
        self.page_home = HomePage(self)
        self.page_stat = StatPage(self)
        self.page_salary = SalaryPage(self)
        self.page_subsidy = SubsidyPage(self)

        self.stack.addWidget(self.page_home)
        self.stack.addWidget(self.page_stat)
        self.stack.addWidget(self.page_salary)
        self.stack.addWidget(self.page_subsidy)
        main_layout.addWidget(self.stack)

        # Bottom navigation
        nav_bar = QWidget()
        nav_bar.setStyleSheet(
            "background-color: white; border-top: 1px solid #EBEEF5;")
        nav_layout = QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(0, 10, 0, 10)

        self.btn_group = QButtonGroup(self)
        nav_items = ["首页", "统计", "薪水", "补贴"]
        for i, text in enumerate(nav_items):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setFlat(True)
            btn.setStyleSheet("""
                QPushButton { font-size: 14px; color: #606266; border: none; }
                QPushButton:checked { color: #409EFF; font-weight: bold; }
            """)
            self.btn_group.addButton(btn, i)
            nav_layout.addWidget(btn)
            if i == 0:
                btn.setChecked(True)

        self.btn_group.idClicked.connect(self.switch_page)
        main_layout.addWidget(nav_bar)

    def switch_page(self, index):
        self.stack.setCurrentIndex(index)
