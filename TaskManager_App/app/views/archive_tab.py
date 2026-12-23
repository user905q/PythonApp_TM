from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QScrollArea, QLabel,
                             QPushButton, QHBoxLayout, QSizePolicy)
from PyQt6.QtCore import Qt
from app.viewmodels.archive_vm import ArchiveViewModel
from app.views.widgets.task_card import TaskCard
from app.db.connection import get_connection
from app.models.column_repo import ColumnRepo


class ArchiveTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.vm = ArchiveViewModel()
        self.vm.data_changed.connect(self.refresh_data)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.container_layout = QVBoxLayout(self.container)
        self.container_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.container_layout.setContentsMargins(10, 10, 10, 10)
        self.container_layout.setSpacing(8)
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)
        self.refresh_data()

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def refresh_data(self):
        self._clear_layout(self.container_layout)
        sections, tasks = self.vm.get_archive_data()
        if not sections and not tasks:
            self.container_layout.addStretch()
            empty_label = QLabel("Архив пуст")
            empty_label.setObjectName("empty_archive_label")
            empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            self.container_layout.addWidget(empty_label)
            self.container_layout.addStretch()
            return
        for s in sections:
            widget = QWidget()
            widget.setObjectName("archive_item")
            h_layout = QHBoxLayout(widget)
            h_layout.setContentsMargins(8, 8, 8, 8)
            lbl = QLabel(f"📁 Раздел: <b>{s.name}</b>")
            btn = QPushButton("Восстановить раздел")
            btn.setObjectName("archive_btn")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, sec_id=s.id: self.restore_section(sec_id))
            h_layout.addWidget(lbl)
            h_layout.addStretch()
            h_layout.addWidget(btn)
            self.container_layout.addWidget(widget, alignment=Qt.AlignmentFlag.AlignTop)
        from app.models.tag_repo import TagRepo
        from app.models.section_repo import SectionRepo
        all_sections = {sec.id: sec.name for sec in SectionRepo.get_all_active()}
        all_sections_color = {sec.id: sec.color for sec in SectionRepo.get_all_active()}
        with get_connection() as conn:
            cols = conn.execute("SELECT * FROM board_columns ORDER BY position").fetchall()
            total_cols = len(cols)
        for t in tasks:
            tags = [tag.name for tag in TagRepo.get_for_task(t.id)]
            sec_name = all_sections.get(t.section_id, "Без раздела")
            section_color = all_sections_color.get(t.section_id, "#FFFFFF")
            prog = 0
            with get_connection() as conn:
                tc = conn.execute(
                    "SELECT column_id FROM task_columns WHERE task_id = ?", (t.id,)
                ).fetchone()
                if tc:
                    col_pos = next((c["position"] for c in cols if c["id"] == tc["column_id"]), 0)
                    prog = ColumnRepo.calculate_progress(col_pos + 1, total_cols)
            card = TaskCard(t, progress=prog, section_name=sec_name, tags=tags,
                           is_archive=True, is_done=True, section_color=section_color)
            card.restore_requested.connect(self.restore_task)
            self.container_layout.addWidget(card, alignment=Qt.AlignmentFlag.AlignTop)

    def restore_section(self, section_id):
        self.vm.restore_section(section_id)
        self.refresh_data()
        window = self.window()
        if hasattr(window, 'tabs'):
            window.tabs.widget(0).refresh_data()

    def restore_task(self, task_id):
        self.vm.restore_task(task_id)
        self.refresh_data()
        window = self.window()
        if hasattr(window, 'tabs'):
            window.tabs.widget(0).refresh_data()