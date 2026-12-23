from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QLabel, QProgressBar, QPushButton,
                             QMenu, QMessageBox, QHBoxLayout, QDialog)
from PyQt6.QtCore import Qt, QMimeData, QPoint, pyqtSignal
from PyQt6.QtGui import QDrag, QAction, QPainter, QColor, QPen
import os
import subprocess
import sys
import datetime
from app.config import STORAGE_DIR


class DotsButton(QPushButton):
    """Кнопка с тремя точками, нарисованными вручную"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(24, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet("background: transparent; border: none;")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor("#F97316"))
        painter.setPen(Qt.PenStyle.NoPen)
        cx = self.width() // 2
        cy = self.height() // 2
        radius = 2
        spacing = 6
        painter.drawEllipse(QPoint(cx, cy - spacing), radius, radius)
        painter.drawEllipse(QPoint(cx, cy), radius, radius)
        painter.drawEllipse(QPoint(cx, cy + spacing), radius, radius)


class TaskCard(QFrame):
    restore_requested = pyqtSignal(int)

    def __init__(self, task, progress: int, section_name: str = "", tags: list = None,
                 parent=None, is_archive=False, is_done=False,
                 section_color: str = "#FFFFFF"):
        super().__init__(parent)
        self.task_id = task.id
        self.is_archive = is_archive
        self.is_done = is_done
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setCursor(Qt.CursorShape.OpenHandCursor)

        # Цветная полоска слева = цвет раздела
        self.setStyleSheet(
            f"TaskCard {{ "
            f"border-left: 5px solid {section_color}; "
            f"border-top: 1px solid transparent; "
            f"border-right: 1px solid transparent; "
            f"border-bottom: 1px solid transparent; "
            f"border-radius: 6px; "
            f"}}"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        # Верхняя панель: Название и кнопка меню (или кнопка восстановления)
        header_layout = QHBoxLayout()
        title = QLabel(task.title)
        title.setStyleSheet("font-weight: bold; border: none;")
        title.setWordWrap(True)
        header_layout.addWidget(title)
        header_layout.addStretch()

        if not is_archive:
            self.menu_btn = DotsButton()
            self.menu_btn.setObjectName("task_menu_btn")
            self.menu_btn.clicked.connect(self.show_menu)
            header_layout.addWidget(self.menu_btn)
        else:
            btn_restore = QPushButton("Восстановить задачу")
            btn_restore.setObjectName("archive_btn")
            btn_restore.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_restore.clicked.connect(lambda: self.restore_requested.emit(self.task_id))
            header_layout.addWidget(btn_restore)

        layout.addLayout(header_layout)

        # Пометка раздела
        if section_name:
            sec = QLabel(f"📁 {section_name}")
            sec.setProperty("class", "task_subtext")
            layout.addWidget(sec)

        # --- ДЕДЛАЙН ---
        if task.deadline:
            dl_dt = None
            if isinstance(task.deadline, str):
                try:
                    dl_dt = datetime.datetime.strptime(str(task.deadline)[:19], "%Y-%m-%d %H:%M:%S")
                except Exception:
                    pass
            else:
                dl_dt = task.deadline

            if dl_dt:
                dl_text = dl_dt.strftime('%d.%m.%Y')
                dl_time = dl_dt.strftime('%H:%M')
                now = datetime.datetime.now()
                delta_days = (dl_dt.date() - now.date()).days
                is_overdue = dl_dt < now

                if is_done:
                    if is_overdue:
                        if delta_days == 0:
                            dl = QLabel(f"❌ {dl_text} в {dl_time} (просрочено — сегодня)")
                        else:
                            overdue_days = abs(delta_days)
                            dl = QLabel(f"❌ {dl_text} в {dl_time} (просрочено на {overdue_days} дн.)")
                        dl.setStyleSheet("color: #DC3545; font-size: 11px; font-weight: bold; border: none;")
                        layout.addWidget(dl)
                    else:
                        dl = QLabel(f"⏰ {dl_text} в {dl_time}")
                        dl.setStyleSheet("color: #6C757D; font-size: 11px; border: none;")
                        layout.addWidget(dl)
                else:
                    if is_overdue:
                        if delta_days == 0:
                            dl = QLabel(f"❌ {dl_text} в {dl_time} (просрочено — сегодня)")
                        else:
                            overdue_days = abs(delta_days)
                            dl = QLabel(f"❌ {dl_text} (просрочено на {overdue_days} дн.)")
                        dl.setStyleSheet("color: #DC3545; font-size: 11px; font-weight: bold; border: none;")
                        layout.addWidget(dl)
                    else:
                        if delta_days == 0:
                            dl = QLabel(f"⏰ {dl_text} в {dl_time} (сегодня)")
                            dl.setStyleSheet("color: #DC3545; font-size: 11px; font-weight: bold; border: none;")
                        elif delta_days == 1:
                            dl = QLabel(f"⏰ {dl_text} в {dl_time} (завтра)")
                            dl.setStyleSheet("color: #F97316; font-size: 11px; font-weight: bold; border: none;")
                        else:
                            dl = QLabel(f"⏰ {dl_text} в {dl_time} (через {delta_days} дн.)")
                            dl.setStyleSheet("color: #F97316; font-size: 11px; font-weight: bold; border: none;")
                        layout.addWidget(dl)

        # Теги
        if tags:
            tg = QLabel(f"🏷️ {', '.join(tags)}")
            tg.setProperty("class", "task_subtext")
            layout.addWidget(tg)

        # Вложения
        from app.models.attachment_repo import AttachmentRepo
        attachments = AttachmentRepo.get_for_task(task.id)
        if attachments:
            for att in attachments:
                file_lbl = QLabel(f"📎 {att.original_name}")
                file_lbl.setProperty("class", "task_attachment")
                file_lbl.setCursor(Qt.CursorShape.PointingHandCursor)
                file_lbl.setToolTip("Нажмите, чтобы открыть файл")
                file_lbl.mousePressEvent = lambda event, stored_name=att.stored_name: self.open_attachment(stored_name)
                layout.addWidget(file_lbl)

        # Прогресс-бар
        pb = QProgressBar()
        pb.setValue(progress)
        pb.setTextVisible(False)
        pb.setFixedHeight(5)
        layout.addWidget(pb)

        lbl_prog = QLabel(f"{progress}%")
        lbl_prog.setProperty("class", "task_subtext")
        layout.addWidget(lbl_prog)

        # Кнопка "Отметить выполненной"
        if not is_archive:
            if task.deadline and not is_done:
                self.btn_done = QPushButton("Отметить выполненной")
                self.btn_done.setObjectName("btn_done")
                self.btn_done.setCursor(Qt.CursorShape.PointingHandCursor)
                self.btn_done.clicked.connect(self.mark_as_done)
                layout.addWidget(self.btn_done)
            elif task.deadline and is_done:
                lbl_done = QLabel("✅ Выполнено")
                lbl_done.setProperty("class", "task_done_label")
                layout.addWidget(lbl_done)

    # ─── Методы с ЗАЩИТОЙ от RuntimeError ───

    def _safe_window(self):
        """Безопасное получение главного окна. Возвращает None, если виджет удалён."""
        try:
            return self.window()
        except RuntimeError:
            return None

    def mark_as_done(self):
        try:
            main_window = self._safe_window()
            if not main_window:
                return
            from app.models.column_repo import ColumnRepo
            from app.viewmodels.board_vm import BoardViewModel
            cols = ColumnRepo.get_all()
            if cols:
                last_col = cols[-1]
                vm = BoardViewModel()
                vm.move_task(self.task_id, last_col.id)
                if hasattr(main_window, 'board_tab'):
                    main_window.board_tab.refresh_data()
                if hasattr(main_window, 'feed_tab'):
                    main_window.feed_tab.load_tasks()
                if hasattr(main_window, 'stats_tab'):
                    main_window.stats_tab.load_data()
        except RuntimeError:
            return

    def open_attachment(self, stored_name):
        try:
            main_window = self._safe_window()
            filepath = STORAGE_DIR / stored_name
            if filepath.exists():
                if sys.platform == 'win32':
                    os.startfile(filepath)
                else:
                    subprocess.call(('xdg-open', str(filepath)))
            else:
                if main_window:
                    QMessageBox.warning(main_window, "Ошибка", "Файл не найден в хранилище.")
        except RuntimeError:
            return

    def show_menu(self):
        try:
            menu = QMenu(self)
            action_edit = QAction("Редактировать", self)
            action_edit.triggered.connect(self.edit_task)
            menu.addAction(action_edit)
            action_archive = QAction("В архив", self)
            action_archive.triggered.connect(self.archive_task)
            menu.addAction(action_archive)
            action_delete = QAction("Удалить", self)
            action_delete.triggered.connect(self.delete_task)
            menu.addAction(action_delete)
            menu.exec(self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft()))
        except RuntimeError:
            return

    def edit_task(self):
        try:
            from app.views.dialogs.task_dialog import TaskDialog
            main_window = self._safe_window()
            if not main_window:
                return
            dialog = TaskDialog(main_window, task_id=self.task_id)
            if dialog.exec():
                self.refresh_views()
        except RuntimeError:
            return

    def archive_task(self):
        try:
            from app.viewmodels.task_vm import TaskViewModel
            vm = TaskViewModel()
            vm.archive_task(self.task_id)
            self.refresh_views()
        except RuntimeError:
            return

    def delete_task(self):
        try:
            main_window = self._safe_window()
            if not main_window:
                return
            from app.views.dialogs.confirm_dialog import ConfirmDialog
            if ConfirmDialog.question(
                main_window,
                'Удаление задачи',
                'Вы уверены, что хотите удалить задачу навсегда?\n\n'
                '⚠️ ВНИМАНИЕ: Все прикрепленные файлы будут также безвозвратно удалены!'
            ):
                from app.viewmodels.task_vm import TaskViewModel
                vm = TaskViewModel()
                vm.delete_task(self.task_id)
                self.refresh_views()
        except RuntimeError:
            return

    def refresh_views(self):
        """Обновляет все вкладки. Безопасно: не падает, если карточка уже удалена."""
        try:
            main_window = self._safe_window()
            if not main_window:
                return
            if hasattr(main_window, 'board_tab'):
                main_window.board_tab.refresh_data()
            if hasattr(main_window, 'feed_tab'):
                main_window.feed_tab.load_tasks()
            if hasattr(main_window, 'stats_tab'):
                if hasattr(main_window.stats_tab, 'refresh_data_only'):
                    main_window.stats_tab.refresh_data_only()
                else:
                    main_window.stats_tab.load_data()
        except RuntimeError:
            return

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.MouseButton.LeftButton:
            drag = QDrag(self)
            mime = QMimeData()
            mime.setText(str(self.task_id))
            drag.setMimeData(mime)
            pixmap = self.grab()
            drag.setPixmap(pixmap)
            drag.setHotSpot(event.position().toPoint())
            drag.exec(Qt.DropAction.MoveAction)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        """Двойной клик — открыть просмотр задачи. С защитой от краша."""
        if self.is_archive:
            return
        if event.button() == Qt.MouseButton.LeftButton:
            try:
                main_window = self._safe_window()
                if not main_window:
                    return
                from app.views.dialogs.task_view_dialog import TaskViewDialog
                dialog = TaskViewDialog(self.task_id, main_window)
                result = dialog.exec()
                if result == QDialog.DialogCode.Accepted:
                    self.refresh_views()
            except RuntimeError:
                return
            except Exception as e:
                # Логируем, но не крашим приложение
                import logging
                logging.error(f"Ошибка при открытии TaskViewDialog: {e}")