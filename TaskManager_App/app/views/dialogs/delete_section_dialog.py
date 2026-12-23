from PyQt6.QtWidgets import (QVBoxLayout, QHBoxLayout, QLabel,
                             QRadioButton, QPushButton, QButtonGroup, QFrame)
from PyQt6.QtCore import Qt
from app.views.dialogs.base_dialog import ThemedDialog


class DeleteSectionDialog(ThemedDialog):
    def __init__(self, section_name: str, attachments_count: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Удаление раздела")
        self.setMinimumWidth(460)
        self.has_attachments = attachments_count > 0
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        title = QLabel(f"Раздел: <b>{section_name}</b>")
        title.setStyleSheet("font-size: 14px;")
        layout.addWidget(title)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet("color: #CED4DA;")
        layout.addWidget(line)
        layout.addWidget(QLabel("<b>Что сделать с задачами внутри?</b>"))
        self.rb_delete_tasks = QRadioButton("Удалить вместе с задачами")
        self.rb_keep_tasks = QRadioButton("Задачи → в «Задачи без раздела»")
        self.rb_keep_tasks.setChecked(True)
        self.group_tasks = QButtonGroup(self)
        self.group_tasks.addButton(self.rb_delete_tasks)
        self.group_tasks.addButton(self.rb_keep_tasks)
        layout.addWidget(self.rb_delete_tasks)
        layout.addWidget(self.rb_keep_tasks)
        if self.has_attachments:
            layout.addWidget(QLabel(
                f"<b>В разделе {attachments_count} файл(ов). Что сделать с вложениями?</b>"))
            self.rb_delete_files = QRadioButton("Удалить файлы из папки storage/")
            self.rb_keep_files = QRadioButton("Оставить файлы на диске")
            self.rb_keep_files.setChecked(True)
            self.group_files = QButtonGroup(self)
            self.group_files.addButton(self.rb_delete_files)
            self.group_files.addButton(self.rb_keep_files)
            layout.addWidget(self.rb_delete_files)
            layout.addWidget(self.rb_keep_files)
        else:
            self.rb_delete_files = None
            self.rb_keep_files = None
        layout.addStretch()
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        btn_cancel = QPushButton("Отмена")
        btn_cancel.setObjectName("archive_btn")
        btn_cancel.clicked.connect(self.reject)
        btn_ok = QPushButton("Удалить раздел")
        btn_ok.setObjectName("btn_delete_confirm")
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_cancel)
        btn_layout.addWidget(btn_ok)
        layout.addLayout(btn_layout)

    def result_delete_tasks(self) -> bool:
        return self.rb_delete_tasks.isChecked()

    def result_delete_files(self) -> bool:
        if not self.has_attachments:
            return False
        return self.rb_delete_files.isChecked()