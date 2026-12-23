from PyQt6.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from app.views.dialogs.base_dialog import ThemedDialog


class MessageDialog(ThemedDialog):
    def __init__(self, title, message, icon="info", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        content = QHBoxLayout()
        icon_lbl = QLabel("ℹ️" if icon == "info" else "⚠️")
        icon_lbl.setStyleSheet("font-size: 32px;")
        content.addWidget(icon_lbl)
        text = QLabel(message)
        text.setWordWrap(True)
        content.addWidget(text)
        content.addStretch()
        layout.addLayout(content)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_ok = QPushButton("OK")
        btn_ok.setObjectName("archive_btn")
        btn_ok.setMinimumWidth(80)
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_ok)
        layout.addLayout(btn_layout)

    @staticmethod
    def information(parent, title, message):
        MessageDialog(title, message, "info", parent).exec()

    @staticmethod
    def warning(parent, title, message):
        MessageDialog(title, message, "warning", parent).exec()