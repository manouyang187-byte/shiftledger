from views.main_window import MainWindow
from database.db import init_db
import sys
import os
import PyQt5
from PyQt5.QtWidgets import QApplication

# Resolve Qt platform plugins in both source and PyInstaller builds.
if getattr(sys, "frozen", False):
    plugin_path = os.path.join(
        sys._MEIPASS, "PyQt5", "Qt5", "plugins", "platforms"
    )
else:
    plugin_path = os.path.join(
        os.path.dirname(PyQt5.__file__), "Qt5", "plugins", "platforms"
    )
os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = plugin_path


if __name__ == '__main__':
    init_db()
    app = QApplication(sys.argv)
    # Apply shared application styles.
    app.setStyleSheet("""
        QMainWindow { background-color: #F5F7FA; }
        QPushButton { border-radius: 4px; padding: 6px; }
        QTabBar::tab { padding: 8px 16px; background: #E4E7ED; margin-right: 2px; }
        QTabBar::tab:selected { background: #409EFF; color: white; }
    """)
    window = MainWindow()
    window.resize(450, 500)  # Use a portrait window layout.
    window.show()
    sys.exit(app.exec_())
