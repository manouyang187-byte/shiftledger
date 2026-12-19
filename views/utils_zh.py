"""Use Chinese confirmation labels regardless of the system language."""
from PyQt5.QtWidgets import QMessageBox


def confirm_zh(parent, title: str, text: str, default_no: bool = True) -> bool:
    msg = QMessageBox(parent)
    msg.setWindowTitle(title)
    msg.setText(text)
    btn_yes = msg.addButton("是", QMessageBox.YesRole)
    btn_no = msg.addButton("否", QMessageBox.NoRole)
    if default_no:
        msg.setDefaultButton(btn_no)
    else:
        msg.setDefaultButton(btn_yes)
    msg.exec_()
    return msg.clickedButton() == btn_yes
