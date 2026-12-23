from PyQt6.QtWidgets import QDialog
from PyQt6.QtCore import Qt
from app.utils.window_theme import set_dark_title_bar


class ThemedDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        is_dark = True
        if parent is not None and hasattr(parent.window(), 'settings_vm'):
            is_dark = (parent.window().settings_vm.get_theme() == "dark")
        set_dark_title_bar(self, is_dark=is_dark)

    def done(self, result):
        super().done(result)
        if self.parent() is not None:
            self.parent().setCursor(Qt.CursorShape.ArrowCursor)
            win = self.parent().window()
            if win is not None:
                win.setCursor(Qt.CursorShape.ArrowCursor)