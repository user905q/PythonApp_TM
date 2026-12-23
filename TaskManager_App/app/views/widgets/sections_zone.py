from PyQt6.QtWidgets import QWidget, QScrollArea, QGridLayout, QVBoxLayout
from PyQt6.QtCore import Qt
from app.views.widgets.section_card import SectionCard
from app.views.widgets.task_card import TaskCard
import datetime


class SectionsZone(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout(self)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.grid = QGridLayout(self.container)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.scroll.setWidget(self.container)
        self.layout.addWidget(self.scroll)

    def load_data(self, sections_data):
        # Очистка старых карточек
        for i in reversed(range(self.grid.count())):
            widget = self.grid.itemAt(i).widget()
            if widget:
                widget.setParent(None)

        row, col = 0, 0
        for sec_data in sections_data:
            card = SectionCard(sec_data['section'], sec_data['progress'])

            # Добавляем задачи в карточку раздела
            for t_data in sec_data['tasks']:
                t = t_data['task']

                # --- ЛОГИКА ДЕДЛАЙНА (для текстового отображения) ---
                dl_info = ""
                if t.deadline:
                    try:
                        dl_dt = datetime.datetime.fromisoformat(
                            str(t.deadline).replace("T", " ").split(".")[0]
                        )
                        delta = (dl_dt.date() - datetime.datetime.now().date()).days
                        if delta < 0:
                            dl_info = " (просрочено)"
                        elif delta == 0:
                            dl_info = " (сегодня)"
                        elif delta == 1:
                            dl_info = " (завтра)"
                        else:
                            dl_info = f" ({delta} дн.)"
                    except Exception:
                        pass

                # ← НОВОЕ: добавляем как QLabel вместо QListWidgetItem
                card.add_task_item(f"{t.title}{dl_info} ({t_data['progress']}%)")

            self.grid.addWidget(card, row, col)
            col += 1
            if col > 2:
                col = 0
                row += 1