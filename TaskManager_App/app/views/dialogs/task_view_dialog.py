from PyQt6.QtWidgets import (QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                             QListWidget, QListWidgetItem, QMessageBox)
from PyQt6.QtCore import Qt
from app.models.task_repo import TaskRepo
from app.models.tag_repo import TagRepo
from app.models.attachment_repo import AttachmentRepo
from app.models.section_repo import SectionRepo
from app.views.dialogs.base_dialog import ThemedDialog
from app.config import STORAGE_DIR
import os
import subprocess
import sys
from datetime import datetime


class TaskViewDialog(ThemedDialog):
    def __init__(self, task_id, parent=None):
        super().__init__(parent)
        self.task_id = task_id
        self.setWindowTitle("Просмотр задачи")
        self.setMinimumWidth(400)

        layout = QVBoxLayout(self)

        task = TaskRepo.get_by_id(task_id)
        if not task:
            layout.addWidget(QLabel("Задача не найдена"))
            btn_close = QPushButton("Закрыть")
            btn_close.clicked.connect(self.accept)
            layout.addWidget(btn_close)
            return

        # Название
        title = QLabel(f"<h2>{task.title}</h2>")
        title.setWordWrap(True)
        layout.addWidget(title)

        # Раздел
        sections = SectionRepo.get_all_active()
        sec_name = next((s.name for s in sections if s.id == task.section_id), "Без раздела")
        layout.addWidget(QLabel(f"<b>Раздел:</b> {sec_name}"))

        # Дедлайн
        if task.deadline:
            dt = None
            if isinstance(task.deadline, str):
                try:
                    dt = datetime.strptime(str(task.deadline)[:19], "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    dt = None
            else:
                dt = task.deadline

            if dt:
                layout.addWidget(QLabel(f"<b>Дедлайн:</b> {dt.strftime('%d.%m.%Y %H:%M')}"))
            else:
                layout.addWidget(QLabel(f"<b>Дедлайн:</b> {task.deadline}"))

        # Описание
        if task.description:
            layout.addWidget(QLabel("<b>Описание:</b>"))
            desc = QLabel(task.description)
            desc.setWordWrap(True)
            desc.setObjectName("task_description")
            layout.addWidget(desc)

        # Теги
        tags = TagRepo.get_for_task(task_id)
        if tags:
            tag_text = ", ".join([t.name for t in tags])
            layout.addWidget(QLabel(f"<b>Теги:</b> {tag_text}"))

        # --- ВЛОЖЕНИЯ ---
        attachments = AttachmentRepo.get_for_task(task_id)
        if attachments:
            layout.addWidget(QLabel("<b>Вложения:</b>"))
            self.att_list = QListWidget()
            self.att_list.setMaximumHeight(120)
            self.att_list.setObjectName("attachments_list")
            self.attachments = attachments
            for att in attachments:
                item = QListWidgetItem(att.original_name)
                item.setData(Qt.ItemDataRole.UserRole, att.stored_name)
                item.setData(Qt.ItemDataRole.UserRole + 1, att.id)  # ID вложения
                self.att_list.addItem(item)
            self.att_list.setCurrentRow(0)
            layout.addWidget(self.att_list)

            # Кнопки управления вложениями (ВНУТРИ if attachments — чтобы btn_layout всегда существовал)
            btn_layout = QHBoxLayout()
            btn_open = QPushButton("Открыть выбранный файл")
            btn_open.clicked.connect(self.open_selected_file)
            btn_layout.addWidget(btn_open)

            btn_detach = QPushButton("Открепить выбранный файл")
            btn_detach.setObjectName("archive_btn")
            btn_detach.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_detach.clicked.connect(self.detach_selected_file)
            btn_layout.addWidget(btn_detach)

            layout.addLayout(btn_layout)  # ← ТЕПЕРЬ ВНУТРИ if attachments

        # Кнопка закрытия
        btn_close = QPushButton("Закрыть")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)

    # ─── Методы работы с вложениями (ОДИН раз, без дубликатов) ───

    def open_selected_file(self):
        """Открывает выбранный файл в системе."""
        current_item = self.att_list.currentItem()
        if not current_item:
            QMessageBox.information(self, "Внимание", "Выберите файл для открытия.")
            return
        stored_name = current_item.data(Qt.ItemDataRole.UserRole)
        self._open_file(stored_name)

    def _open_file(self, stored_name):
        """Открывает файл по stored_name."""
        filepath = STORAGE_DIR / stored_name
        if filepath.exists():
            if sys.platform == 'win32':
                os.startfile(filepath)
            else:
                subprocess.call(('xdg-open', str(filepath)))
        else:
            QMessageBox.warning(self, "Ошибка", "Файл не найден в хранилище.")

    def detach_selected_file(self):
        """Открепляет выбранное вложение от задачи."""
        from app.utils.window_theme import theme_dialog

        current_item = self.att_list.currentItem()
        if not current_item:
            # ← ЭКЗЕМПЛЯРНЫЙ QMessageBox вместо статического information()
            msg = QMessageBox(self)
            msg.setWindowTitle("Внимание")
            msg.setText("Выберите файл для открепления.")
            msg.setIcon(QMessageBox.Icon.Information)
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            theme_dialog(msg, self.window())
            msg.exec()
            return

        # ← ЭКЗЕМПЛЯРНЫЙ QMessageBox вместо статического question()
        msg = QMessageBox(self)
        msg.setWindowTitle("Открепить файл")
        msg.setText(f"Удалить вложение «{current_item.text()}» из задачи?\n\n"
                    "⚠️ Файл будет удалён безвозвратно.")
        msg.setIcon(QMessageBox.Icon.Question)
        msg.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        theme_dialog(msg, self.window())
        reply = msg.exec()
        if reply != QMessageBox.StandardButton.Yes:
            return

        # Получаем ID вложения
        att_id = current_item.data(Qt.ItemDataRole.UserRole + 1)
        if att_id is None:
            # Fallback: ищем по stored_name
            stored_name = current_item.data(Qt.ItemDataRole.UserRole)
            from app.db.connection import get_connection
            with get_connection() as conn:
                row = conn.execute(
                    "SELECT id FROM attachments WHERE stored_name = ?", (stored_name,)
                ).fetchone()
                if row:
                    att_id = row["id"]

        if not att_id:
            # ← ЭКЗЕМПЛЯРНЫЙ QMessageBox вместо статического warning()
            msg = QMessageBox(self)
            msg.setWindowTitle("Ошибка")
            msg.setText("Не удалось найти вложение в базе.")
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            theme_dialog(msg, self.window())
            msg.exec()
            return

        try:
            from app.viewmodels.task_vm import TaskViewModel
            vm = TaskViewModel()
            vm.remove_attachment(att_id)

            # Удаляем элемент из списка
            row_idx = self.att_list.row(current_item)
            self.att_list.takeItem(row_idx)

            # Если список опустел — скрываем блок вложений и кнопки
            if self.att_list.count() == 0:
                self.att_list.setVisible(False)
                for btn in self.findChildren(QPushButton):
                    if btn.text() in ("Открыть выбранный файл", "Открепить выбранный файл"):
                        btn.setVisible(False)
                # Скрываем QLabel "Вложения:"
                for i in range(self.layout().count()):
                    it = self.layout().itemAt(i)
                    if it and it.widget() and isinstance(it.widget(), QLabel):
                        if "Вложения" in it.widget().text():
                            it.widget().setVisible(False)
                            break
        except Exception as e:
            # ← ЭКЗЕМПЛЯРНЫЙ QMessageBox вместо статического warning()
            msg = QMessageBox(self)
            msg.setWindowTitle("Ошибка")
            msg.setText(str(e))
            msg.setIcon(QMessageBox.Icon.Warning)
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            theme_dialog(msg, self.window())
            msg.exec()