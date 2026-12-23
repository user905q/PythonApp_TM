from PyQt6.QtWidgets import QWidget, QVBoxLayout, QSplitter
from PyQt6.QtCore import Qt, QTimer
from app.views.widgets.kanban_board_zone import KanbanBoardZone
from app.views.widgets.sections_zone import SectionsZone
from app.viewmodels.board_vm import BoardViewModel


class BoardTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.vm = BoardViewModel()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.board_zone = KanbanBoardZone()
        self.sections_zone = SectionsZone()
        self.splitter.addWidget(self.board_zone)
        self.splitter.addWidget(self.sections_zone)
        self.splitter.setSizes([600, 400])
        layout.addWidget(self.splitter)
        self.vm.data_changed.connect(self.refresh_data)
        self.refresh_data()
        self.timer = QTimer(self)
        self.timer.setInterval(60000)
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start()

    def refresh_data(self):
        from PyQt6.QtWidgets import QApplication
        cols, secs = self.vm.get_board_data()
        self.board_zone.load_data(cols, secs)
        self.sections_zone.load_data(secs)
        self.board_zone.update()
        self.sections_zone.update()
        QApplication.processEvents()