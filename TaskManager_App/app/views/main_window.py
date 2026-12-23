from PyQt6.QtWidgets import QMainWindow, QLabel


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Task Manager — Этап 2 (демо)")
        self.resize(600, 400)
        self.setCentralWidget(QLabel("Каркас готов. Ожидание UI (Этап 3)."))