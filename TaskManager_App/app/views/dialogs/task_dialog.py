from PyQt6.QtWidgets import (QVBoxLayout, QLineEdit, QTextEdit, QComboBox,
                             QPushButton, QLabel, QHBoxLayout, QMessageBox, QDateTimeEdit,
                             QListWidget, QFileDialog, QInputDialog, QWidget, QScrollArea,
                             QListWidgetItem, QCheckBox)
from PyQt6.QtCore import QDateTime, Qt
from app.viewmodels.task_vm import TaskViewModel
from app.models.section_repo import SectionRepo
from app.models.task_repo import TaskRepo
from app.models.entities import Task
from app.config import STORAGE_DIR
from app.views.dialogs.base_dialog import ThemedDialog
from app.utils.window_theme import theme_dialog
from PyQt6.QtWidgets import QInputDialog, QDialog


class TaskDialog(ThemedDialog):
    def __init__(self, parent=None, task_id=None):
        super().__init__(parent)
        self.task_id = task_id
        self.vm = TaskViewModel()
        self.vm.error_occurred.connect(self.show_error)

        # ← НОВОЕ: список тегов, выбранных до сохранения задачи (для режима создания)
        self.pending_tag_ids = []
        self.pending_tag_names = {}

        self.setWindowTitle("Создание задачи" if not task_id else "Редактирование задачи")
        self.setMinimumWidth(450)

        layout = QVBoxLayout(self)

        # Название
        layout.addWidget(QLabel("Название (обязательно):"))
        self.title_input = QLineEdit()
        layout.addWidget(self.title_input)

        # Описание
        layout.addWidget(QLabel("Описание:"))
        self.desc_input = QTextEdit()
        self.desc_input.setMaximumHeight(80)
        layout.addWidget(self.desc_input)

        # Раздел
        layout.addWidget(QLabel("Раздел:"))
        self.section_combo = QComboBox()
        layout.addWidget(self.section_combo)
        self.load_sections()

        # Дедлайн (опционально)
        deadline_layout = QHBoxLayout()
        self.use_deadline_cb = QCheckBox("Указать дедлайн")
        self.use_deadline_cb.setChecked(True)
        self.use_deadline_cb.stateChanged.connect(self.toggle_deadline)
        deadline_layout.addWidget(self.use_deadline_cb)

        self.deadline_input = QDateTimeEdit()
        self.deadline_input.setCalendarPopup(True)
        self.deadline_input.setDateTime(QDateTime.currentDateTime().addDays(1))
        deadline_layout.addWidget(self.deadline_input)

        layout.addLayout(deadline_layout)

        # Теги
        layout.addWidget(QLabel("Добавить тег:"))
        tag_layout = QHBoxLayout()
        self.tags_combo = QComboBox()
        tag_layout.addWidget(self.tags_combo)
        btn_new_tag = QPushButton("Создать")
        btn_new_tag.clicked.connect(self.create_tag)
        btn_add_tag = QPushButton("Добавить")
        btn_add_tag.clicked.connect(self.add_tag_to_task)
        tag_layout.addWidget(btn_new_tag)
        tag_layout.addWidget(btn_add_tag)
        layout.addLayout(tag_layout)
        self.load_tags()

        # Привязанные теги
        layout.addWidget(QLabel("Привязанные теги:"))
        self.tags_scroll = QScrollArea()
        self.tags_scroll.setWidgetResizable(True)
        self.tags_scroll.setMinimumHeight(80)
        self.tags_scroll.setMaximumHeight(120)
        self.tags_scroll.setStyleSheet("QScrollArea { background: transparent; border: 1px solid #444444; border-radius: 4px; }")

        self.tags_container = QWidget()
        self.tags_container.setStyleSheet("background: transparent;")
        self.tags_layout = QVBoxLayout(self.tags_container)
        self.tags_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.tags_scroll.setWidget(self.tags_container)
        layout.addWidget(self.tags_scroll)
        self.load_current_tags()

        # Вложения
        layout.addWidget(QLabel("Вложения:"))
        btn_attach = QPushButton("Прикрепить файл")
        btn_attach.clicked.connect(self.attach_file)
        layout.addWidget(btn_attach)

        self.attachments_list = QListWidget()
        self.attachments_list.setObjectName("attachments_list")
        self.attachments_list.setMaximumHeight(100)
        layout.addWidget(self.attachments_list)

        # Заполнение полей, если это редактирование
        if self.task_id:
            task = TaskRepo.get_by_id(self.task_id)
            if task:
                self.title_input.setText(task.title)
                self.desc_input.setText(task.description or "")

                if task.deadline:
                    self.use_deadline_cb.setChecked(True)
                    self.deadline_input.setDateTime(QDateTime.fromString(str(task.deadline), Qt.DateFormat.ISODate))
                else:
                    self.use_deadline_cb.setChecked(False)
                    self.toggle_deadline(0)

                index = self.section_combo.findData(task.section_id)
                if index >= 0:
                    self.section_combo.setCurrentIndex(index)

                # Загружаем существующие вложения (скрытые данные UUID, чтобы не копировать заново)
                from app.models.attachment_repo import AttachmentRepo
                attachments = AttachmentRepo.get_for_task(self.task_id)
                for att in attachments:
                    item = QListWidgetItem(att.original_name)
                    item.setData(Qt.ItemDataRole.UserRole, att.stored_name)
                    self.attachments_list.addItem(item)

        # Кнопки
        btn_layout = QHBoxLayout()
        btn_save = QPushButton("Сохранить")
        btn_save.clicked.connect(self.save)
        btn_cancel = QPushButton("Отмена")
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

    # ─────────────────────────── вспомогательное ───────────────────────────

    def _refresh_all_views(self):
        """Гарантированно обновляет все вкладки после изменения данных."""
        main_window = self.window()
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

    def toggle_deadline(self, state):
        self.deadline_input.setVisible(state == Qt.CheckState.Checked.value)

    def load_sections(self):
        sections = SectionRepo.get_all_active()
        sys_id = next((s.id for s in sections if s.is_system), None)
        self.section_combo.addItem("Без раздела", sys_id)
        for s in sections:
            if not s.is_system:
                self.section_combo.addItem(s.name, s.id)

    def load_tags(self):
        self.tags_combo.clear()
        tags = self.vm.get_all_tags()
        for t in tags:
            self.tags_combo.addItem(t.name, t.id)

    def create_tag(self):
        # Экземплярный QInputDialog вместо статического getText()
        dlg = QInputDialog(self)
        dlg.setWindowTitle("Новый тег")
        dlg.setLabelText("Введите имя тега:")
        theme_dialog(dlg, self.window())  # ← применяем тему ДО exec
        if dlg.exec() == QDialog.DialogCode.Accepted:
            name = dlg.textValue()
            if name:
                from app.models.tag_repo import TagRepo
                try:
                    tag_id = TagRepo.create(name)
                    self.load_tags()
                    idx = self.tags_combo.findData(tag_id)
                    if idx >= 0:
                        self.tags_combo.setCurrentIndex(idx)
                except Exception as e:
                    self.show_error(str(e))

    # ─────────────────────────── теги ───────────────────────────

    def load_current_tags(self):
        """Рисует список привязанных тегов (или pending-теги для новой задачи)."""
        for i in reversed(range(self.tags_layout.count())):
            widget = self.tags_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        from app.models.tag_repo import TagRepo

        if self.task_id:
            # режим редактирования — берём из БД
            tags = self.vm.get_tags_for_task(self.task_id)
            items = [(t.id, t.name) for t in tags]
        else:
            # режим создания — берём из pending
            items = [(tid, self.pending_tag_names.get(tid, "?")) for tid in self.pending_tag_ids]

        for tag_id, tag_name in items:
            widget = QWidget()
            h_layout = QHBoxLayout(widget)
            h_layout.setContentsMargins(5, 2, 5, 2)

            lbl = QLabel(tag_name)
            lbl.setStyleSheet("background: transparent;")
            btn_del = QPushButton("X")
            btn_del.setFixedSize(20, 20)
            btn_del.setStyleSheet("background: #ef4444; color: white; border-radius: 10px; font-weight: bold;")
            btn_del.clicked.connect(lambda checked, tid=tag_id: self.remove_tag(tid))

            h_layout.addWidget(lbl)
            h_layout.addStretch()
            h_layout.addWidget(btn_del)
            self.tags_layout.addWidget(widget)

    def add_tag_to_task(self):
        """Привязывает тег: сразу в БД (редактирование) или в pending (создание)."""
        tag_id = self.tags_combo.currentData()
        tag_name = self.tags_combo.currentText()
        if not tag_id:
            return

        if self.task_id:
            # задача уже существует — пишем сразу
            from app.models.tag_repo import TagRepo
            try:
                TagRepo.add_to_task(self.task_id, tag_id)
            except Exception as e:
                self.show_error(str(e))
                return
        else:
            # задача ещё не создана — кладём в pending (без дубликатов)
            if tag_id in self.pending_tag_ids:
                return
            self.pending_tag_ids.append(tag_id)
            self.pending_tag_names[tag_id] = tag_name

        self.load_current_tags()

    def remove_tag(self, tag_id):
        if self.task_id:
            self.vm.remove_tag_from_task(self.task_id, tag_id)
        else:
            if tag_id in self.pending_tag_ids:
                self.pending_tag_ids.remove(tag_id)
                self.pending_tag_names.pop(tag_id, None)
        self.load_current_tags()

    # ─────────────────────────── вложения ───────────────────────────

    def attach_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выбрать файл")
        if file_path:
            item = QListWidgetItem(file_path)
            # UserRole пустой → файл новый, его надо скопировать
            self.attachments_list.addItem(item)

    # ─────────────────────────── сохранение ───────────────────────────

    def save(self):
        title = self.title_input.text()
        desc = self.desc_input.toPlainText()
        section_id = self.section_combo.currentData()

        deadline_dt = None
        if self.use_deadline_cb.isChecked():
            deadline_dt = self.deadline_input.dateTime().toPyDateTime()

        if self.task_id:
            # ═══ ОБНОВЛЕНИЕ ═══
            try:
                self.vm.update_task(self.task_id, title, desc, section_id, deadline_dt)

                # Сохраняем только НОВЫЕ файлы (без UserRole)
                for i in range(self.attachments_list.count()):
                    item = self.attachments_list.item(i)
                    if not item.data(Qt.ItemDataRole.UserRole):
                        filepath = item.text()
                        self.vm.add_attachment(self.task_id, filepath)

                self._refresh_all_views()   # ← НОВОЕ: мгновенное обновление
                self.accept()
            except Exception as e:
                self.show_error(str(e))
        else:
            # ═══ СОЗДАНИЕ ═══
            task = Task(title=title, description=desc, section_id=section_id, deadline=deadline_dt)
            try:
                new_task_id = TaskRepo.create(task)

                # ← НОВОЕ: привязываем pending-теги к только что созданной задаче
                if new_task_id and self.pending_tag_ids:
                    from app.models.tag_repo import TagRepo
                    for tag_id in self.pending_tag_ids:
                        try:
                            TagRepo.add_to_task(new_task_id, tag_id)
                        except Exception:
                            pass  # один упавший тег не должен ломать всё

                # Привязка новых вложений
                for i in range(self.attachments_list.count()):
                    filepath = self.attachments_list.item(i).text()
                    self.vm.add_attachment(new_task_id, filepath)

                self._refresh_all_views()   # ← НОВОЕ: мгновенное обновление
                self.accept()
            except Exception as e:
                self.show_error(str(e))

    def show_error(self, msg):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Ошибка")
        msg_box.setText(msg)
        msg_box.setIcon(QMessageBox.Icon.Warning)
        msg_box.setStandardButtons(QMessageBox.StandardButton.Ok)
        theme_dialog(msg_box, self.window())  # ← применяем тему ДО exec
        msg_box.exec()