from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QGridLayout)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from app.views.dialogs.base_dialog import ThemedDialog


class ColorDialog(ThemedDialog):
    """Кастомный диалог выбора цвета с тёмным заголовком."""
    
    BASIC_COLORS = [
        "#000000", "#8B0000", "#006400", "#8B4513", "#008000", "#00FF00", "#7FFF00", "#ADFF2F",
        "#00008B", "#800080", "#008080", "#808080", "#808000", "#00FFFF", "#00BFFF", "#ADD8E6",
        "#0000FF", "#FF00FF", "#FFA500", "#FFFF00", "#FF0000", "#FF69B4", "#FFB6C1", "#FFC0CB",
        "#4B0082", "#FF0000", "#556B2F", "#FF8C00", "#9ACD32", "#32CD32", "#20B2AA", "#7FFFD4",
        "#0000FF", "#FF1493", "#483D8B", "#00CED1", "#5F9EA0", "#FFA07A", "#FA8072", "#E9967A",
        "#0000FF", "#FF00FF", "#EE82EE", "#DDA0DD", "#B0E0E6", "#87CEFA", "#87CEEB", "#FFFFFF",
    ]
    
    def __init__(self, initial_color: str = "#3B82F6", parent=None):
        super().__init__(parent)
        self.setWindowTitle("Выберите цвет")
        self.setMinimumWidth(500)
        self.selected_color = initial_color
        
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        
        # Сетка цветов
        grid = QGridLayout()
        grid.setSpacing(4)
        
        for i, color in enumerate(self.BASIC_COLORS):
            btn = QPushButton()
            btn.setFixedSize(30, 30)
            btn.setStyleSheet(f"background-color: {color}; border: 1px solid #444;")
            btn.clicked.connect(lambda checked, c=color: self._select_color(c))
            grid.addWidget(btn, i // 8, i % 8)
        
        layout.addLayout(grid)
        
        # Текущий цвет
        color_layout = QHBoxLayout()
        self.color_preview = QPushButton()
        self.color_preview.setFixedSize(50, 30)
        self.color_preview.setStyleSheet(f"background-color: {initial_color}; border: 1px solid #444;")
        color_layout.addWidget(self.color_preview)
        
        self.color_label = QLabel(initial_color)
        color_layout.addWidget(self.color_label)
        color_layout.addStretch()
        layout.addLayout(color_layout)
        
        # Кнопки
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
        
        self._select_color(initial_color)
    
    def _select_color(self, color: str):
        self.selected_color = color
        self.color_preview.setStyleSheet(f"background-color: {color}; border: 1px solid #444;")
        self.color_label.setText(color)
    
    def currentColor(self):
        return QColor(self.selected_color)
    
    @staticmethod
    def getColor(initial_color: str, parent=None) -> tuple:
        """Заменяет QColorDialog.getColor()."""
        dialog = ColorDialog(initial_color, parent)
        result = dialog.exec()
        return (dialog.currentColor(), result == QDialog.DialogCode.Accepted)