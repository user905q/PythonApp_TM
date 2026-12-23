from PyQt6.QtWidgets import (QVBoxLayout, QHBoxLayout, QListWidget,
                             QListWidgetItem, QPushButton, QInputDialog,
                             QMessageBox, QDialog)
from PyQt6.QtCore import pyqtSignal
from app.models.column_repo import ColumnRepo
from app.views.dialogs.base_dialog import ThemedDialog
from app.utils.window_theme import theme_dialog


class ColumnsDialog(ThemedDialog):
    columns_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Управление колонками")
        self.setMinimumSize(300, 400)
        layout = QVBoxLayout(self)
        self.list_widget = QListWidget()
        layout.addWidget(self.list_widget)
        btn_layout = QHBoxLayout()
        btn_add = QPushButton("Добавить")
        btn_add.clicked.connect(self.add_column)
        btn_rename = QPushButton("Переименовать")
        btn_rename.clicked.connect(self.rename_column)
        btn_delete = QPushButton("Удалить")
        btn_delete.clicked.connect(self.delete_column)
        btn_layout.addWidget(btn_add)
        btn_layout.addWidget(btn_rename)
        btn_layout.addWidget(btn_delete)
        layout.addLayout(btn_layout)
        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)
        self.load_columns()

    def load_columns(self):
        self.list_widget.clear()
        for c in ColumnRepo.get_all():
            item = QListWidgetItem(c.name)
            item.setData(1, c.id)
            self.list_widget.addItem(item)

    def add_column(self):
        dlg = QInputDialog(self)
        dlg.setWindowTitle("Новая колонка")
        dlg.setLabelText("Введите название:")
        theme_dialog(dlg, self.window())
        if dlg.exec() == QDialog.DialogCode.Accepted:
            name = dlg.textValue()
            if name:
                try:
                    ColumnRepo.create_column(name)
                    self.load_columns()
                    self.columns_changed.emit()
                except Exception as e:
                    self._show_error(str(e))

    def rename_column(self):
        item = self.list_widget.currentItem()
        if not item:
            return
        dlg = QInputDialog(self)
        dlg.setWindowTitle("Переименовать")
        dlg.setLabelText("Новое название:")
        dlg.setTextValue(item.text())
        theme_dialog(dlg, self.window())
        if dlg.exec() == QDialog.DialogCode.Accepted:
            new_name = dlg.textValue()
            if new_name:
                try:
                    ColumnRepo.rename_column(item.data(1), new_name)
                    self.load_columns()
                    self.columns_changed.emit()
                except Exception as e:
                    self._show_error(str(e))

    def delete_column(self):
        item = self.list_widget.currentItem()
        if not item:
            return
        try:
            ColumnRepo.delete_column(item.data(1))
            self.load_columns()
            self.columns_changed.emit()
            self._show_info("Колонка удалена. Задачи перенесены в первую колонку.")
        except Exception as e:
            self._show_error(str(e))

    def _show_info(self, message):
        msg = QMessageBox(self)
        msg.setWindowTitle("Успех")
        msg.setText(message)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        theme_dialog(msg, self.window())
        msg.exec()

    def _show_error(self, message):
        msg = QMessageBox(self)
        msg.setWindowTitle("Ошибка")
        msg.setText(message)
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        theme_dialog(msg, self.window())
        msg.exec()