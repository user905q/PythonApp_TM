from PyQt6.QtWidgets import (QFrame, QVBoxLayout, QLabel, QPushButton,
                             QHBoxLayout, QMenu, QMessageBox, QWidget)
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QAction, QPainter, QColor, QPen
from app.models.entities import Section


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


class SectionCard(QFrame):
    def __init__(self, section: Section, progress: int, parent=None):
        super().__init__(parent)
        self.section_id = section.id
        self.section_name = section.name
        self.is_system = section.is_system
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setStyleSheet(f"SectionCard {{ border-top: 4px solid {section.color}; }}")

        layout = QVBoxLayout(self)
        header_layout = QHBoxLayout()
        title = QLabel(section.name)
        title.setStyleSheet("font-weight: bold; font-size: 14px; border: none;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        prog_lbl = QLabel(f"{progress}%")
        prog_lbl.setProperty("class", "section_progress")
        header_layout.addWidget(prog_lbl)
        if not self.is_system:
            self.menu_btn = DotsButton()
            self.menu_btn.setFixedSize(24, 24)
            self.menu_btn.setObjectName("section_menu_btn")
            self.menu_btn.clicked.connect(self.show_menu)
            header_layout.addWidget(self.menu_btn)
        layout.addLayout(header_layout)

        btn_add = QPushButton("+ задача")
        btn_add.setObjectName("btn_add")
        btn_add.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_add.clicked.connect(self.add_task_to_section)
        layout.addWidget(btn_add)

        # ← ЗАМЕНА: вместо QListWidget используем QVBoxLayout
        self.tasks_container = QWidget()
        self.tasks_layout = QVBoxLayout(self.tasks_container)
        self.tasks_layout.setContentsMargins(0, 0, 0, 0)
        self.tasks_layout.setSpacing(2)
        self.tasks_container.setStyleSheet("background: transparent;")
        layout.addWidget(self.tasks_container)

    def refresh_height(self):
        """Теперь не нужна — высота автоматическая."""
        pass

    def clear_tasks(self):
        """Очищает список задач."""
        while self.tasks_layout.count():
            item = self.tasks_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def add_task_item(self, text: str):
        """Добавляет задачу как QLabel."""
        lbl = QLabel(text)
        lbl.setStyleSheet("padding: 4px; border: none;")
        lbl.setWordWrap(True)
        self.tasks_layout.addWidget(lbl)

    def enterEvent(self, event):
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        super().enterEvent(event)

    def leaveEvent(self, event):
        self.setCursor(Qt.CursorShape.ArrowCursor)
        super().leaveEvent(event)

    def add_task_to_section(self):
        from app.views.dialogs.task_dialog import TaskDialog
        dialog = TaskDialog(self.window())
        index = dialog.section_combo.findData(self.section_id)
        if index >= 0:
            dialog.section_combo.setCurrentIndex(index)
        if dialog.exec():
            self.refresh_parent_board()
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.window().setCursor(Qt.CursorShape.ArrowCursor)

    def show_menu(self):
        menu = QMenu(self)
        action_edit = QAction("Редактировать", self)
        action_edit.triggered.connect(self.edit_section)
        menu.addAction(action_edit)
        action_archive = QAction("В архив", self)
        action_archive.triggered.connect(self.archive_section)
        menu.addAction(action_archive)
        action_delete = QAction("Удалить", self)
        action_delete.triggered.connect(self.delete_section)
        menu.addAction(action_delete)
        menu.exec(self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft()))

    def archive_section(self):
        from app.viewmodels.section_vm import SectionViewModel
        vm = SectionViewModel()
        vm.archive_section(self.section_id)
        self.refresh_parent_board()

    def edit_section(self):
        from app.views.dialogs.section_dialog import SectionDialog
        dialog = SectionDialog(self.window(), section_id=self.section_id)
        if dialog.exec():
            self.refresh_parent_board()
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.window().setCursor(Qt.CursorShape.ArrowCursor)

    def delete_section(self):
        from app.models.section_repo import SectionRepo
        from app.views.dialogs.delete_section_dialog import DeleteSectionDialog
        from app.viewmodels.section_vm import SectionViewModel
        attachments = SectionRepo.get_attachments_in_section(self.section_id)
        dialog = DeleteSectionDialog(self.section_name, len(attachments), self.window())
        if dialog.exec() == dialog.DialogCode.Accepted:
            vm = SectionViewModel()
            vm.delete_section(
                self.section_id,
                delete_tasks=dialog.result_delete_tasks(),
                delete_files=dialog.result_delete_files(),
            )
            self.refresh_parent_board()

    def refresh_parent_board(self):
        window = self.window()
        if hasattr(window, 'tabs'):
            window.tabs.widget(0).refresh_data()
            if hasattr(window.tabs.widget(1), 'load_tasks'):
                window.tabs.widget(1).load_tasks()
            if hasattr(window.tabs.widget(2), 'load_data'):
                window.tabs.widget(2).load_data()