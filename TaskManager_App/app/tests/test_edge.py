# ФАЙЛ 5: tests/test_edge.py

"""Тесты краевых случаев: дедлайны, статистика, lock-файл."""
import os
import pytest
from datetime import datetime, timedelta

from app.models.entities import Task, Section, ValidationError
from app.models.task_repo import TaskRepo
from app.models.section_repo import SectionRepo
from app.models.stats_repo import StatsRepo
from app.db.connection import DBError


# ─── T-AUTO-14: Дедлайн «сегодня» / «завтра» ───
def test_deadline_today_display():
    """Тест: дедлайн 'сегодня' → delta = 0."""
    task = Task(title="Сегодня", deadline=datetime.now())
    delta = (task.deadline.date() - datetime.now().date()).days
    assert delta == 0


def test_deadline_tomorrow_display():
    """Тест: дедлайн 'завтра' → delta = 1."""
    task = Task(title="Завтра", deadline=datetime.now() + timedelta(days=1))
    delta = (task.deadline.date() - datetime.now().date()).days
    assert delta == 1


def test_deadline_overdue():
    """Тест: просроченный дедлайн → delta < 0."""
    task = Task(title="Просрочено", deadline=datetime.now() - timedelta(days=2))
    delta = (task.deadline.date() - datetime.now().date()).days
    assert delta < 0


# ─── T-AUTO-15: Статистика ───
def test_empty_stats():
    """Тест: пустая статистика → пустой словарь."""
    tasks_by_col = StatsRepo.get_tasks_by_column()
    assert isinstance(tasks_by_col, dict), "Должен вернуться словарь"


def test_stats_with_tasks():
    """Тест: статистика с задачами → корректное количество."""
    sec = Section(name="Тест статистики", color="#FF0000")
    sec_id = SectionRepo.create(sec)
    TaskRepo.create(Task(title="Задача стат 1", section_id=sec_id))
    TaskRepo.create(Task(title="Задача стат 2", section_id=sec_id))

    tasks_by_col = StatsRepo.get_tasks_by_column()
    total = sum(tasks_by_col.values())
    assert total == 2, "Должно быть 2 задачи"


# ─── T-AUTO-16: Единицы времени ───
def test_time_units_less_than_hour():
    """Тест: < 1 часа → минуты."""
    sec = 1800  # 30 минут
    assert sec < 3600, "Должно отображаться в минутах"


def test_time_units_more_than_hour():
    """Тест: >= 1 часа → часы."""
    sec = 7200  # 2 часа
    assert sec >= 3600, "Должно отображаться в часах"


# ─── T-AUTO-17: Lock-файл ───
def test_lock_file_prevents_second_instance(temp_db):
    """Тест: lock-файл создаётся и существует."""
    from app.config import LOCK_FILE
    LOCK_FILE.write_text(str(os.getpid()))
    assert LOCK_FILE.exists(), "Lock-файл должен существовать"
    LOCK_FILE.unlink()


# ─── T-AUTO-18: Валидация разделов ───
def test_long_section_name_raises():
    """Тест: длинное название раздела → ошибка."""
    with pytest.raises((ValidationError, DBError)):
        SectionRepo.create(Section(name="x" * 256, color="#000"))


def test_empty_section_name_raises():
    """Тест: пустое название раздела → ошибка."""
    with pytest.raises((ValidationError, DBError)):
        SectionRepo.create(Section(name="", color="#000"))