from app.db.connection import get_connection, transactional
from app.models.entities import Task, ValidationError
from app.config import MAX_TITLE_LEN, STORAGE_DIR
from datetime import datetime


class TaskRepo:
    @staticmethod
    def _validate(task: Task):
        if not task.title or not task.title.strip():
            raise ValidationError("Название задачи не может быть пустым.")
        if len(task.title) > MAX_TITLE_LEN:
            raise ValidationError(f"Название не может превышать {MAX_TITLE_LEN} символов.")

        if task.deadline:
            if isinstance(task.deadline, str):
                try:
                    deadline_dt = datetime.fromisoformat(task.deadline)
                except ValueError:
                    raise ValidationError("Неверный формат даты.")
            else:
                deadline_dt = task.deadline

            if deadline_dt < datetime.now():
                raise ValidationError("Дата дедлайна не может быть в прошлом.")

    @staticmethod
    @transactional
    def create(conn, task: Task) -> int:
        TaskRepo._validate(task)

        # Если раздел не указан, привязываем к системному
        section_id = task.section_id
        if not section_id:
            sys_row = conn.execute("SELECT id FROM sections WHERE is_system = 1 LIMIT 1").fetchone()
            if sys_row:
                section_id = sys_row["id"]

        cur = conn.execute(
            "INSERT INTO tasks (title, description, section_id, color, deadline) VALUES (?, ?, ?, ?, ?)",
            (task.title.strip(), task.description, section_id, task.color, task.deadline)
        )
        task_id = cur.lastrowid

        # Ставим задачу в первую колонку и запускаем таймер
        first_col = conn.execute("SELECT id FROM board_columns ORDER BY position LIMIT 1").fetchone()
        if first_col:
            conn.execute("INSERT INTO task_columns (task_id, column_id) VALUES (?, ?)", (task_id, first_col["id"]))

            from app.models.timelog_repo import TimeLogRepo
            total_cols = conn.execute("SELECT COUNT(*) FROM board_columns").fetchone()[0]
            TimeLogRepo.process_column_change(conn, task_id, 1, total_cols)

        return task_id

    @staticmethod
    @transactional
    def get_all_active(conn, limit: int = 50, offset: int = 0):
        rows = conn.execute(
            """SELECT * FROM tasks WHERE is_archived = 0
               ORDER BY deadline IS NULL, deadline ASC, title ASC
               LIMIT ? OFFSET ?""", (limit, offset)
        ).fetchall()
        return [Task(**dict(r)) for r in rows]

    @staticmethod
    @transactional
    def archive(conn, task_id: int):
        conn.execute("UPDATE tasks SET is_archived = 1, updated_at = CURRENT_TIMESTAMP WHERE id = ?", (task_id,))

    @staticmethod
    @transactional
    def restore(conn, task_id: int):
        """
        Восстанавливает задачу из архива.
        Если раздел задачи удалён или архивирован — привязывает к системному разделу.
        """
        # 1. Сбрасываем флаг архивации
        conn.execute("UPDATE tasks SET is_archived = 0 WHERE id = ?", (task_id,))

        # 2. Проверяем, существует ли раздел задачи и не архивирован ли он
        task = conn.execute(
            "SELECT section_id FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if not task:
            return

        section = conn.execute(
            "SELECT id, is_archived FROM sections WHERE id = ?", (task["section_id"],)
        ).fetchone()

        # 3. Если раздел удалён или архивирован — привязываем к системному
        if not section or section["is_archived"] == 1:
            sys_section = conn.execute(
                "SELECT id FROM sections WHERE is_system = 1 LIMIT 1"
            ).fetchone()
            if sys_section:
                conn.execute(
                    "UPDATE tasks SET section_id = ? WHERE id = ?",
                    (sys_section["id"], task_id)
                )

    @staticmethod
    @transactional
    def delete(conn, task_id: int):
        # 1. Закрываем активную сессию таймера
        try:
            active = conn.execute(
                "SELECT id, started_at FROM time_logs WHERE task_id = ? AND ended_at IS NULL", (task_id,)
            ).fetchone()
            if active:
                start_time = datetime.fromisoformat(active["started_at"])
                duration = int((datetime.now() - start_time).total_seconds())
                now = datetime.now().isoformat()
                conn.execute(
                    "UPDATE time_logs SET ended_at = ?, duration_sec = ? WHERE id = ?",
                    (now, duration, active["id"])
                )
        except Exception:
            pass

        # 2. Удаляем физические файлы
        attachments = conn.execute("SELECT stored_name FROM attachments WHERE task_id = ?", (task_id,)).fetchall()
        for att in attachments:
            filepath = STORAGE_DIR / att["stored_name"]
            if filepath.exists():
                filepath.unlink()

        # 3. Удаляем задачу из БД
        conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))

    @staticmethod
    @transactional
    def get_by_id(conn, task_id: int):
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return Task(**dict(row)) if row else None

    @staticmethod
    @transactional
    def update(conn, task_id: int, title: str, description: str, section_id: int, deadline):
        TaskRepo._validate(Task(title=title, deadline=deadline))
        conn.execute("""
            UPDATE tasks
            SET title = ?, description = ?, section_id = ?, deadline = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (title, description, section_id, deadline, task_id))