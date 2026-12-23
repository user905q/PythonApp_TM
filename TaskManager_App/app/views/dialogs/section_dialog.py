from PyQt6.QtWidgets import (QVBoxLayout, QLineEdit, QPushButton,
                             QLabel, QHBoxLayout, QMessageBox,
                             QColorDialog, QDialog)
from PyQt6.QtGui import QColor
from app.viewmodels.section_vm import SectionViewModel
from app.models.section_repo import SectionRepo
from app.views.dialogs.base_dialog import ThemedDialog
from app.utils.window_theme import theme_dialog


class SectionDialog(ThemedDialog):
    def __init__(self, parent=None, section_id=None):
        super().__init__(parent)
        self.section_id = section_id
        self.vm = SectionViewModel()
        self.vm.error_occurred.connect(self.show_error)
        self.setWindowTitle("Создание раздела" if not section_id else "Редактирование раздела")
        self.setMinimumWidth(300)
        self.current_color = "#3B82F6"
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Название раздела:"))
        self.name_input = QLineEdit()
        layout.addWidget(self.name_input)
        color_layout = QHBoxLayout()
        color_layout.addWidget(QLabel("Цвет раздела:"))
        self.color_btn = QPushButton()
        self.color_btn.setFixedSize(50, 25)
        self.color_btn.clicked.connect(self.choose_color)сдуф
        color_layout.addWidget(self.color_btn)
        color_layout.addStretch()
        layout.addLayout(color_layout)
        if self.section_id:
            sections = SectionRepo.get_all_active()
            sec = next((s for s in sections if s.id == self.section_id), None)
            if sec:
                self.name_input.setText(sec.name)
                self.current_color = sec.color
        self.update_color_btn()
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Сохранить")
        btn_save.clicked.connect(self.save)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

    def update_color_btn(self):
        self.color_btn.setStyleSheet(f"background-color: {self.current_color}; border: 1px solid #ccc;")

    def choose_color(self):
        dlg = QColorDialog(QColor(self.current_color), self)
        dlg.setWindowTitle("Выберите цвет")
        theme_dialog(dlg, self.window())
        if dlg.exec() == QDialog.DialogCode.Accepted:
            color = dlg.currentColor()
            if color.isValid():
                self.current_color = color.name()
                self.update_color_btn()

    def save(self):
        name = self.name_input.text()
        if self.section_id:
            self.vm.update_section(self.section_id, name, self.current_color)
        else:
            self.vm.create_section(name, self.current_color)
        self.accept()

    def show_error(self, msg):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Ошибка")
        msg_box.setText(msg)
        msg_box.setIcon(QMessageBox.Icon.Warning)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        theme_dialog(msg_box, self.window())
        msg_box.exec()