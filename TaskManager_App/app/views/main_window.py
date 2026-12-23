from app.config import BASE_DIR, DB_PATH, set_current_theme
from app.config import set_current_theme
from PyQt6.QtWidgets import QSystemTrayIcon, QMenu
from PyQt6.QtGui import QIcon
from app.viewmodels.notification_vm import NotificationViewModel
from PyQt6.QtWidgets import (QMainWindow, QTabWidget, QToolBar, QLabel,
                             QFileDialog, QMessageBox, QApplication)
from PyQt6.QtGui import QAction
from PyQt6.QtCore import QTimer, Qt, QEvent
from app.views.dialogs.about_dialog import AboutDialog
from app.views.dialogs.task_dialog import TaskDialog
from app.views.dialogs.section_dialog import SectionDialog
from app.views.board_tab import BoardTab
from app.views.feed_tab import FeedTab
from app.views.stats_tab import StatsTab
from app.views.archive_tab import ArchiveTab
from app.views.dialogs.columns_dialog import ColumnsDialog
from app.viewmodels.settings_vm import SettingsViewModel
from app.config import BASE_DIR, DB_PATH
import shutil
import sys
import os
import gc
from app.views.dialogs.message_dialog import MessageDialog

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Task Manager")
        self.resize(1200, 800)

        self.settings_vm = SettingsViewModel()
        
        # 1. Центральный виджет - вкладки
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        # Инициализируем вкладки
        self.board_tab = BoardTab()
        self.feed_tab = FeedTab()
        self.stats_tab = StatsTab()
        self.archive_tab = ArchiveTab()

        self.tabs.addTab(self.board_tab, "Главная")
        self.tabs.addTab(self.feed_tab, "Лента")
        self.tabs.addTab(self.stats_tab, "Статистика")
        self.tabs.addTab(self.archive_tab, "Архив")

        # --- Выравнивание вкладок по центру ---
        self.tabs.tabBar().setExpanding(False)
        self.tabs.tabBar().setStyleSheet(
            "QTabBar { alignment: center; } "
            "QTabBar::tab { margin-left: 2px; margin-right: 2px; }"
        )

        self.tabs.currentChanged.connect(self.on_tab_changed)

        # 2. Тулбар
        self.toolbar = QToolBar("Главная панель")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)

        self.action_new_task = QAction("+ Новая задача", self)
        self.action_new_task.triggered.connect(self.open_task_dialog)
        self.toolbar.addAction(self.action_new_task)

        self.action_new_section = QAction("+ Новый раздел", self)
        self.action_new_section.triggered.connect(self.open_section_dialog)
        self.toolbar.addAction(self.action_new_section)

        self.action_columns = QAction("Колонки", self)
        self.action_columns.triggered.connect(self.open_columns_dialog)
        self.toolbar.addAction(self.action_columns)

        self.action_theme = QAction("Сменить тему", self)
        self.action_theme.triggered.connect(self.toggle_theme)
        self.toolbar.addAction(self.action_theme)

        self.action_restore_backup = QAction("Восстановить БД 🔄", self)
        self.action_restore_backup.triggered.connect(self.restore_from_backup)
        self.toolbar.addAction(self.action_restore_backup)

        self.action_export_backup = QAction("Экспорт БД 💾", self)
        self.action_export_backup.triggered.connect(self.export_backup)
        self.toolbar.addAction(self.action_export_backup)

        self.action_open_storage = QAction("📂 Папка файлов", self)
        self.action_open_storage.triggered.connect(self.open_storage_folder)
        self.toolbar.addAction(self.action_open_storage)

        # 3. Меню
        menubar = self.menuBar()
        help_menu = menubar.addMenu("Справка")
        about_action = QAction("О программе", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        # Настройка системного трея и уведомлений
        self.tray_icon = QSystemTrayIcon(self)

        from pathlib import Path
        if getattr(sys, 'frozen', False):
            base_path = Path(sys._MEIPASS)
        else:
            base_path = BASE_DIR
        icon_path = base_path / "app" / "resources" / "icons" / "app_icon.ico"
        if icon_path.exists():
            self.tray_icon.setIcon(QIcon(str(icon_path)))
        else:
            self.tray_icon.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_MessageBoxInformation))

        self.tray_icon.setToolTip("Task Manager")
        self.tray_icon.show()

        # Контекстное меню для трея
        tray_menu = QMenu()
        action_quit = QAction("Выход", self)
        action_quit.triggered.connect(self.close) 
        tray_menu.addAction(action_quit)
        self.tray_icon.setContextMenu(tray_menu)

        # Запуск таймера уведомлений
        self.notif_vm = NotificationViewModel()
        self.notif_vm.show_notification.connect(self.show_tray_notification)
        self.notif_vm.start()

        # Применяем сохраненную тему при запуске
        self.apply_theme(self.settings_vm.get_theme())


    def open_storage_folder(self):
        from app.config import STORAGE_DIR
        import subprocess
        folder = str(STORAGE_DIR)
        if not os.path.isdir(folder):
            QMessageBox.warning(self, "Ошибка", "Папка хранилища не найдена.")
            return
        try:
            if sys.platform == 'win32':
                os.startfile(folder)
            elif sys.platform == 'darwin':
                subprocess.call(['open', folder])
            else:
                subprocess.call(['xdg-open', folder])
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось открыть папку: {e}")

    def changeEvent(self, event):
        """Переприменяем тему заголовка при активации/деактивации окна."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.ActivationChange:
            # При активации/деактивации заголовок Windows сбрасывается — переприменяем
            theme = self.settings_vm.get_theme()
            from app.utils.window_theme import set_dark_title_bar
            set_dark_title_bar(self, is_dark=(theme == "dark"))

    def show_tray_notification(self, title, message):
        """Показывает push-уведомление Windows через plyer."""
        try:
            from plyer import notification
            notification.notify(
                title=title,
                message=message,
                app_name="Task Manager",
                timeout=10  # секунд
            )
        except Exception as e:
            # Fallback на tray-уведомление, если plyer не работает
            print(f"Ошибка plyer: {e}")
            self.tray_icon.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 5000)

    def hide_notification(self):
        """Больше не нужен — plyer сам закрывает уведомления."""
        pass


    def restore_from_backup(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Выбрать файл бэкапа", "", "SQLite DB (*.db)")
        if file_path:
            try:
                shutil.copy2(file_path, DB_PATH)
                MessageDialog.information(self, "Успех", "База данных восстановлена. Приложение будет перезапущено.")
                os.execl(sys.executable, sys.executable, *sys.argv)
            except Exception as e:
                MessageDialog.warning(self, "Ошибка", str(e))

    def export_backup(self):
        if not DB_PATH.exists():
            MessageDialog.warning(self, "Ошибка", "Файл базы данных не найден.")
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Сохранить резервную копию БД", "tasks_export.db", "SQLite DB (*.db)")
        if file_path:
            try:
                gc.collect()
                shutil.copy2(DB_PATH, file_path)
                MessageDialog.information(self, "Успех", f"База данных успешно сохранена в:\n{file_path}")
            except Exception as e:
                MessageDialog.warning(self, "Ошибка", f"Не удалось сохранить БД: {str(e)}")

    def on_tab_changed(self, index):
        widget = self.tabs.widget(index)
        if hasattr(widget, 'load_tasks'):
            widget.load_tasks()
            if hasattr(widget, 'update_filters'):
                widget.update_filters()
        elif hasattr(widget, 'refresh_data_only'):
            widget.refresh_data_only()
        elif hasattr(widget, 'refresh_data'):
            widget.refresh_data()

    def open_task_dialog(self):
        dialog = TaskDialog(self)
        if dialog.exec():
            self.board_tab.refresh_data()
            self.feed_tab.load_tasks()
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def open_section_dialog(self):
        dialog = SectionDialog(self)
        if dialog.exec():
            self.board_tab.refresh_data()
            self.feed_tab.load_tasks()
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def toggle_theme(self):
        current = self.settings_vm.get_theme()
        new_theme = "light" if current == "dark" else "dark"
        self.settings_vm.set_theme(new_theme)
        self.apply_theme(new_theme)

        if hasattr(self, 'stats_tab'):
            if hasattr(self.stats_tab, 'refresh_data_only'):
                self.stats_tab.refresh_data_only()
            else:
                self.stats_tab.load_data()

    def apply_theme(self, theme_name):
        from pathlib import Path
        if getattr(sys, 'frozen', False):
            base_path = Path(sys._MEIPASS)
        else:
            base_path = BASE_DIR
        set_current_theme(theme_name)   # ← НОВОЕ: сохраняем тему глобально ДО применения
        theme_path = base_path / "app" / "resources" / "styles" / f"{theme_name}.qss"
        if theme_path.exists():
            with open(theme_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())
        self.style().polish(self)
        self.update()
        self.repaint()
        QApplication.processEvents()
        from app.utils.window_theme import apply_theme_to_window
        apply_theme_to_window(self, theme_name == "dark")

    def _apply_title_theme(self, is_dark: bool):
        """Применяет тему заголовка Windows. Вызывается с задержкой после setStyleSheet."""
        from app.utils.window_theme import set_dark_title_bar
        set_dark_title_bar(self, is_dark=is_dark)
        # Дополнительная перерисовка
        self.update()
        self.repaint()
        QApplication.processEvents()

    def show_about(self):
        dialog = AboutDialog(self)
        dialog.exec()
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def open_columns_dialog(self):
        dialog = ColumnsDialog(self)
        # Подписываемся на сигнал изменений из диалога
        dialog.columns_changed.connect(self._on_columns_changed)
        dialog.exec()
        # Отписываемся (диалог будет уничтожен)
        dialog.columns_changed.disconnect(self._on_columns_changed)
        self.setCursor(Qt.CursorShape.ArrowCursor)

    def _on_columns_changed(self):
        """Вызывается при каждом изменении колонок внутри диалога."""
        self.board_tab.refresh_data()
        self.feed_tab.load_tasks()
        self.stats_tab.load_data()