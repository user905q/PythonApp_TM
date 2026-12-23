from app.db.connection import get_connection, transactional
from datetime import datetime, timedelta

class NotificationRepo:
    @staticmethod
    @transactional
    def get_upcoming_deadlines(conn):
        # Ищем задачи, у которых дата дедлайна = сегодня
        rows = conn.execute("""
            SELECT t.id, t.title, t.deadline 
            FROM tasks t
            WHERE t.is_archived = 0 
              AND t.deadline IS NOT NULL
              AND DATE(t.deadline) = DATE('now', 'localtime')
              AND NOT EXISTS (
                  SELECT 1 FROM notifications_log nl 
                  WHERE nl.task_id = t.id AND nl.type = 'deadline'
              )
        """).fetchall()
        return rows

    @staticmethod
    @transactional
    def log_notification(conn, task_id: int, type_: str):
        conn.execute("INSERT INTO notifications_log (task_id, type) VALUES (?, ?)", (task_id, type_))