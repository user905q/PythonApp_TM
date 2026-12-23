from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QMessageBox)
from PyQt6.QtCore import Qt
from app.views.dialogs.base_dialog import ThemedDialog


class ConfirmDialog(ThemedDialog):
    """Кастомный диалог подтверждения с тёмным заголовком Windows."""
    
    def __init__(self, title: str, message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(400)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # Иконка + текст
        content_layout = QHBoxLayout()
        icon = QLabel("⚠️")
        icon.setStyleSheet("font-size: 32px;")
        content_layout.addWidget(icon)
        
        text = QLabel(message)
        text.setWordWrap(True)
        text.setStyleSheet("font-size: 13px;")
        content_layout.addWidget(text)
        content_layout.addStretch()
        layout.addLayout(content_layout)
        
        # Кнопки
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        self.btn_no = QPushButton("Нет")
        self.btn_no.setObjectName("archive_btn")
        self.btn_no.clicked.connect(self.reject)
        btn_layout.addWidget(self.btn_no)
        
        self.btn_yes = QPushButton("Да")
        self.btn_yes.setObjectName("btn_delete_confirm")
        self.btn_yes.clicked.connect(self.accept)
        btn_layout.addWidget(self.btn_yes)
        
        layout.addLayout(btn_layout)
    
    @staticmethod
    def question(parent, title: str, message: str) -> bool:
        """Статический метод, заменяющий QMessageBox.question()."""
        dialog = ConfirmDialog(title, message, parent)
        result = dialog.exec()
        return result == QDialog.DialogCode.Accepted