from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
                             QComboBox, QPushButton, QListWidget, QListWidgetItem, QLabel)
from PyQt6.QtCore import Qt, QSize
from app.viewmodels.feed_vm import FeedViewModel
from app.models.section_repo import SectionRepo
from app.models.tag_repo import TagRepo
from app.db.connection import get_connection
from app.models.column_repo import ColumnRepo
from app.views.widgets.task_card import TaskCard


class FeedTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.vm = FeedViewModel()
        layout = QVBoxLayout(self)

        filter_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по названию...")
        self.search_input.returnPressed.connect(self.load_tasks)
        filter_layout.addWidget(self.search_input)

        self.section_combo = QComboBox()
        filter_layout.addWidget(self.section_combo)

        self.tag_combo = QComboBox()
        filter_layout.addWidget(self.tag_combo)

        self.date_combo = QComboBox()
        self.date_combo.addItem("Все даты", None)
        self.date_combo.addItem("Сегодня", "today")
        self.date_combo.addItem("Вчера", "yesterday")
        self.date_combo.addItem("За неделю", "week")
        filter_layout.addWidget(self.date_combo)

        self.btn_search = QPushButton("Найти")
        self.btn_search.clicked.connect(self.load_tasks)
        filter_layout.addWidget(self.btn_search)
        layout.addLayout(filter_layout)

        self.tasks_list = QListWidget()
        self.tasks_list.setStyleSheet("QListWidget { border: none; background: transparent; }")
        layout.addWidget(self.tasks_list)

        self.update_filters()
        self.load_tasks()

    def update_filters(self):
        current_sec = self.section_combo.currentData()
        self.section_combo.blockSignals(True)
        self.section_combo.clear()
        self.section_combo.addItem("Все разделы", None)
        for s in SectionRepo.get_all_active():
            if s.is_system:
                self.section_combo.addItem("Задачи без раздела", s.id)
            else:
                self.section_combo.addItem(s.name, s.id)
        index = self.section_combo.findData(current_sec)
        if index >= 0:
            self.section_combo.setCurrentIndex(index)
        self.section_combo.blockSignals(False)

        current_tag = self.tag_combo.currentData()
        self.tag_combo.blockSignals(True)
        self.tag_combo.clear()
        self.tag_combo.addItem("Все теги", None)
        for t in TagRepo.get_all():
            self.tag_combo.addItem(t.name, t.id)
        index = self.tag_combo.findData(current_tag)
        if index >= 0:
            self.tag_combo.setCurrentIndex(index)
        self.tag_combo.blockSignals(False)

    def load_tasks(self):
        self.tasks_list.clear()
        search_text = self.search_input.text()
        section_id = self.section_combo.currentData()
        tag_id = self.tag_combo.currentData()
        date_filter = self.date_combo.currentData()

        tasks = self.vm.get_filtered_tasks(
            search_text=search_text,
            section_id=section_id,
            tag_id=tag_id,
            date_filter=date_filter,
        )
        if not tasks:
            self.tasks_list.addItem("По запросу ничего не найдено")
            return

        sections = {s.id: s.name for s in SectionRepo.get_all_active()}
        sections_color = {s.id: s.color for s in SectionRepo.get_all_active()} 

        with get_connection() as conn:
            cols = conn.execute("SELECT * FROM board_columns ORDER BY position").fetchall()
            total_cols = len(cols)

        for t in tasks:
            item = QListWidgetItem()
            sec_name = sections.get(t.section_id, "Без раздела")
            section_color = sections_color.get(t.section_id, "#FFFFFF") 

            prog = 0
            col_pos = 0
            with get_connection() as conn:
                tc = conn.execute(
                    "SELECT column_id FROM task_columns WHERE task_id = ?", (t.id,)
                ).fetchone()
                if tc:
                    col_pos = next((c["position"] for c in cols if c["id"] == tc["column_id"]), 0)
                    prog = ColumnRepo.calculate_progress(col_pos + 1, total_cols)

            is_done = (col_pos == total_cols - 1) if total_cols > 1 else True
            tags = [tag.name for tag in TagRepo.get_for_task(t.id)]

            card = TaskCard(
                t, progress=prog, section_name=sec_name, tags=tags,
                is_done=is_done, section_color=section_color,
            )
            item.setSizeHint(card.sizeHint() + QSize(0, 10))
            self.tasks_list.addItem(item)
            self.tasks_list.setItemWidget(item, card)