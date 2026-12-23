from PyQt6.QtWidgets import QWidget, QHBoxLayout, QVBoxLayout, QLabel, QScrollArea, QFrame
from PyQt6.QtCore import Qt, pyqtSignal
from app.views.widgets.task_card import TaskCard


class KanbanColumnWidget(QWidget):
    task_dropped = pyqtSignal(int, int)

    def __init__(self, column_id, name, parent=None):
        super().__init__(parent)
        self.column_id = column_id
        self.setAcceptDrops(True)
        self.setFixedWidth(280)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(8, 8, 8, 8)
        self.layout.setSpacing(8)

        header = QFrame()
        header.setObjectName("kanban_header")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(10, 6, 10, 6)
        title = QLabel(name)
        title.setObjectName("kanban_title")
        header_layout.addWidget(title)
        header_layout.addStretch()
        self.layout.addWidget(header)

        self.tasks_layout = QVBoxLayout()
        self.tasks_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.layout.addLayout(self.tasks_layout)
        self.layout.addStretch()

    def add_task(self, task_card):
        self.tasks_layout.addWidget(task_card)

    def add_empty_label(self):
        empty = QLabel("Нет задач")
        empty.setObjectName("empty_column_label")
        empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.tasks_layout.addWidget(empty)

    def dragEnterEvent(self, event):
        if event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        if event.mimeData().hasText():
            task_id = int(event.mimeData().text())
            self.task_dropped.emit(task_id, self.column_id)
            event.acceptProposedAction()


class KanbanBoardZone(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        self.layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.container_layout = QHBoxLayout(self.container)
        self.container_layout.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.container_layout.setContentsMargins(10, 10, 10, 10)
        self.container_layout.setSpacing(10)
        self.scroll.setWidget(self.container)
        self.layout.addWidget(self.scroll)

    def load_data(self, columns_data, sections_data):
        for i in reversed(range(self.container_layout.count())):
            widget = self.container_layout.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        sections_dict = {s['section'].id: s['section'].name for s in sections_data}

        for col_data in columns_data:
            col_widget = KanbanColumnWidget(col_data['column']['id'], col_data['column']['name'])
            col_widget.task_dropped.connect(self.on_task_dropped)

            if not col_data['tasks']:
                col_widget.add_empty_label()
            else:
                for t_data in col_data['tasks']:
                    task = t_data['task']
                    progress = t_data['progress']
                    is_done = t_data.get('is_done', False)
                    section_color = t_data.get('section_color', '#FFFFFF')  # ← НОВОЕ
                    sec_name = sections_dict.get(task.section_id, "Без раздела")
                    card = TaskCard(
                        task, progress, sec_name,
                        is_done=is_done,
                        section_color=section_color,  # ← НОВОЕ
                    )
                    col_widget.add_task(card)
            self.container_layout.addWidget(col_widget)

    def on_task_dropped(self, task_id, new_column_id):
        parent = self.parent()
        while parent:
            if hasattr(parent, 'vm'):
                parent.vm.move_task(task_id, new_column_id)
                break
            parent = parent.parent()