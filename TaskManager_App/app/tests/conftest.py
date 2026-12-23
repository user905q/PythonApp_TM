# ФАЙЛ 2: tests/conftest.py

import pytest
import tempfile
from pathlib import Path


@pytest.fixture(autouse=True)
def temp_db(monkeypatch):
    """
    Создаёт временную БД для каждого теста.
    autouse=True — фикстура применяется автоматически ко всем тестам.
    """
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_path = Path(tmp)
        db_path = tmp_path / "tasks.db"
        storage_dir = tmp_path / "storage"
        backups_dir = tmp_path / "backups"
        log_path = tmp_path / "error.log"
        lock_file = tmp_path / "app.lock"

        storage_dir.mkdir()
        backups_dir.mkdir()

        # Патчим пути в ОБОИХ местах, где используется DB_PATH
        # Это ключевой момент: monkeypatch меняет значение в модуле config,
        # но connection.py уже импортировал старое значение, поэтому патчим и там
        monkeypatch.setattr("app.config.DB_PATH", db_path)
        monkeypatch.setattr("app.db.connection.DB_PATH", db_path)
        monkeypatch.setattr("app.config.STORAGE_DIR", storage_dir)
        monkeypatch.setattr("app.config.BACKUPS_DIR", backups_dir)
        monkeypatch.setattr("app.config.LOG_PATH", log_path)
        monkeypatch.setattr("app.config.LOCK_FILE", lock_file)

        # Инициализируем схему БД (создаём таблицы + предустановленные данные)
        from app.db.migrations import init_db
        init_db()

        # yield передаёт словарь с путями в тест
        yield {
            "db": db_path,
            "storage": storage_dir,
            "backups": backups_dir,
        }
