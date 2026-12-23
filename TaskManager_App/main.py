
import os
import sys
import shutil
import psutil
from datetime import datetime
from PyQt6.QtWidgets import QApplication
from app.config import LOCK_FILE, DB_PATH, BACKUPS_DIR
from app.logging_setup import setup_logging
from app.db.migrations import init_db
from PyQt6.QtGui import QIcon
from pathlib import Path
import logging


def create_lock():
    if LOCK_FILE.exists():
        try:
            pid = int(LOCK_FILE.read_text().strip())
            if psutil.pid_exists(pid):
                print("Приложение уже запущено.")
                sys.exit(1)
            else:
                LOCK_FILE.unlink()
        except Exception:
            LOCK_FILE.unlink()
    LOCK_FILE.write_text(str(os.getpid()))


def remove_lock():
    if LOCK_FILE.exists():
        LOCK_FILE.unlink()


def backup_db_on_exit():
    if not DB_PATH.exists():
        return
    backup_path = BACKUPS_DIR / "tasks_backup.db"
    try:
        shutil.copy2(DB_PATH, backup_path)
        print(f"Резервная копия сохранена: {backup_path.name}")
    except Exception as e:
        logging.error(f"Ошибка бэкапа: {e}")


def main():
    setup_logging()
    create_lock()
    try:
        init_db()
        app = QApplication(sys.argv)
        from app.views.main_window import MainWindow
        if getattr(sys, 'frozen', False):
            base_path = Path(sys._MEIPASS)
        else:
            base_path = Path(__file__).parent
        icon_path = base_path / "app" / "resources" / "icons" / "app_icon.ico"
        if icon_path.exists():
            app.setWindowIcon(QIcon(str(icon_path)))
        from PyQt6.QtGui import QFont
        font = QFont("Segoe UI", 10)
        app.setFont(font)
        window = MainWindow()
        window.show()
        exit_code = app.exec()
        backup_db_on_exit()
        remove_lock()
        sys.exit(exit_code)
    except Exception as e:
        import traceback
        logging.error(f"Критическая ошибка при запуске: {e}")
        traceback.print_exc()
        print(f"Ошибка: {e}")
        remove_lock()
        sys.exit(1)


if __name__ == "__main__":
    main()