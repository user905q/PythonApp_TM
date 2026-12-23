import re
import os
import uuid
import shutil
from pathlib import Path
from app.db.connection import transactional
from app.models.entities import ValidationError
from app.config import STORAGE_DIR


class AttachmentRepo:
    @staticmethod
    @transactional
    def get_for_task(conn, task_id: int):
        from app.models.entities import Attachment
        rows = conn.execute(
            "SELECT * FROM attachments WHERE task_id = ?", (task_id,)
        ).fetchall()
        return [Attachment(**dict(r)) for r in rows]

    @staticmethod
    @transactional
    def add_attachment(conn, task_id: int, source_path: str) -> int:
        """
        Прикрепляет файл к задаче.
        Сохраняет файл с читаемым именем: оригинал_короткийUUID.расширение
        Пример: Otchet_za_2024_a1b2c3d4.pdf
        """
        # 1. Проверка существования файла
        src = Path(source_path)
        if not src.exists():
            raise ValidationError("Файл не найден.")

        # 2. Проверка места (размер файла + 10МБ запас)
        stat = os.stat(src)
        free_space = shutil.disk_usage(STORAGE_DIR).free
        if free_space < stat.st_size + (10 * 1024 * 1024):
            raise ValidationError("Недостаточно места на диске.")

        # 3. Формируем читаемое имя файла
        original_name = src.name
        ext = src.suffix.lower()
        stem = src.stem

        # Очищаем имя от спецсимволов (буквы, цифры, пробелы, дефисы, подчёркивания)
        safe_stem = re.sub(r'[^\w\s\-]', '_', stem)
        safe_stem = re.sub(r'\s+', '_', safe_stem)
        safe_stem = safe_stem.strip('_')

        # Ограничиваем длину
        if len(safe_stem) > 50:
            safe_stem = safe_stem[:50].rstrip('_')

        if not safe_stem:
            safe_stem = "file"

        # Короткий UUID (8 символов)
        short_uuid = uuid.uuid4().hex[:8]
        stored_name = f"{safe_stem}_{short_uuid}{ext}"

        # Проверка коллизий
        dest = STORAGE_DIR / stored_name
        counter = 1
        while dest.exists():
            stored_name = f"{safe_stem}_{short_uuid}_{counter}{ext}"
            dest = STORAGE_DIR / stored_name
            counter += 1

        # 4. Копирование файла
        shutil.copy2(src, dest)

        # 5. Запись в БД
        try:
            cur = conn.execute(
                "INSERT INTO attachments (task_id, original_name, stored_name, size) VALUES (?, ?, ?, ?)",
                (task_id, original_name, stored_name, stat.st_size)
            )
            return cur.lastrowid
        except Exception:
            dest.unlink(missing_ok=True)  # Откат файла при ошибке БД
            raise

    @staticmethod
    @transactional
    def remove_attachment(conn, attachment_id: int):
        row = conn.execute(
            "SELECT stored_name FROM attachments WHERE id = ?", (attachment_id,)
        ).fetchone()
        if row:
            filepath = STORAGE_DIR / row["stored_name"]
            if filepath.exists():
                filepath.unlink()
            conn.execute("DELETE FROM attachments WHERE id = ?", (attachment_id,))