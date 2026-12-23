from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton)
from PyQt6.QtCore import Qt
from app.views.dialogs.base_dialog import ThemedDialog


class InfoDialog(ThemedDialog):
    """Кастомный диалог информации с тёмным заголовком Windows."""
    
    def __init__(self, title: str, message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(420)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # Иконка + текст
        content_layout = QHBoxLayout()
        icon = QLabel("ℹ️")
        icon.setStyleSheet("font-size: 32px;")
        content_layout.addWidget(icon)
        
        text = QLabel(message)
        text.setWordWrap(True)
        text.setStyleSheet("font-size: 13px;")
        content_layout.addWidget(text)
        content_layout.addStretch()
        layout.addLayout(content_layout)
        
        # Кнопка OK
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        btn_ok = QPushButton("OK")
        btn_ok.setObjectName("archive_btn")
        btn_ok.setMinimumWidth(80)
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_ok)
        
        layout.addLayout(btn_layout)
    
    @staticmethod
    def show(parent, title: str, message: str):
        """Статический метод, заменяющий QMessageBox.information()."""
        dialog = InfoDialog(title, message, parent)
        dialog.exec()