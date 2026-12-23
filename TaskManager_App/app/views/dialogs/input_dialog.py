from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton)
from app.views.dialogs.base_dialog import ThemedDialog


class InputDialog(ThemedDialog):
    def __init__(self, title, label, default_text="", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(350)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.addWidget(QLabel(label))
        self.input = QLineEdit()
        self.input.setText(default_text)
        self.input.selectAll()
        layout.addWidget(self.input)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("archive_btn")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)
        btn_ok = QPushButton("OK")
        btn_ok.setObjectName("btn_delete_confirm")
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_ok)
        layout.addLayout(btn_layout)
        self.input.setFocus()

    def textValue(self):
        return self.input.text()

    @staticmethod
    def getText(parent, title, label, default_text=""):
        dlg = InputDialog(title, label, default_text, parent)
        result = dlg.exec()
        return (dlg.textValue(), result == QDialog.DialogCode.Accepted)