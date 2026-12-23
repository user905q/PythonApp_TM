# ФАЙЛ 4: tests/test_viewmodel.py

"""Тесты слоя ViewModel: поиск, фильтры, SQL-инъекции, сортировка."""
import pytest
from datetime import datetime, timedelta

from app.models.entities import Task, Section
from app.models.task_repo import TaskRepo
from app.models.section_repo import SectionRepo
from app.models.tag_repo import TagRepo
from app.viewmodels.feed_vm import FeedViewModel


@pytest.fixture
def feed_vm():
    """Фикстура: создаёт FeedViewModel для тестов."""
    return FeedViewModel()


@pytest.fixture
def sample_tasks():
    """Фикстура: создаёт раздел и 3 задачи с уникальными названиями."""
    sec = Section(name="Тестовый раздел", color="#FF0000")
    sec_id = SectionRepo.create(sec)
    ids = []
    for name in ["ТестОтчет", "ТестВстреча", "ТестПробежка"]:
        t = Task(title=name, section_id=sec_id)
        ids.append(TaskRepo.create(t))
    return ids


# ─── T-AUTO-9: Поиск в Ленте ───
def test_search_by_title(feed_vm, sample_tasks):
    """Тест: поиск по точному названию."""
    results = feed_vm.get_filtered_tasks(search_text="ТестОтчет")
    assert len(results) == 1
    assert results[0].title == "ТестОтчет"


def test_search_no_results(feed_vm, sample_tasks):
    """Тест: поиск несуществующей задачи → пустой список."""
    results = feed_vm.get_filtered_tasks(search_text="несуществующее")
    assert len(results) == 0


def test_search_partial_match(feed_vm, sample_tasks):
    """Тест: поиск по части названия."""
    results = feed_vm.get_filtered_tasks(search_text="ТестОтч")
    assert len(results) == 1


# ─── T-AUTO-10: Комбинирование фильтров (логика "И") ───
def test_combined_filters(feed_vm, sample_tasks):
    """Тест: логика 'И' при комбинировании фильтров."""
    # Используем УНИКАЛЬНОЕ имя тега (не "Срочное" — оно уже есть из init_db)
    tag_id = TagRepo.create("Тестовый тег для фильтра")
    TagRepo.add_to_task(sample_tasks[0], tag_id)

    results = feed_vm.get_filtered_tasks(search_text="ТестОтчет", tag_id=tag_id)
    assert len(results) == 1
    assert results[0].title == "ТестОтчет"


def test_combined_filters_no_match(feed_vm, sample_tasks):
    """Тест: комбинирование фильтров без совпадений."""
    tag_id = TagRepo.create("Другой тестовый тег")
    TagRepo.add_to_task(sample_tasks[0], tag_id)

    results = feed_vm.get_filtered_tasks(search_text="ТестВстреча", tag_id=tag_id)
    assert len(results) == 0


# ─── T-AUTO-11: Защита от SQL-инъекций ───
def test_sql_injection_protection(feed_vm, sample_tasks):
    """Тест: SQL-инъекция не должна вернуть все задачи."""
    results = feed_vm.get_filtered_tasks(search_text="%' OR 1=1 --")
    assert len(results) == 0, "Инъекция не должна вернуть все задачи"


def test_special_characters(feed_vm, sample_tasks):
    """Тест: спецсимволы LIKE должны экранироваться."""
    results = feed_vm.get_filtered_tasks(search_text="%_")
    assert len(results) == 0


def test_single_quote_injection(feed_vm, sample_tasks):
    """Тест: одинарная кавычка не должна ломать запрос."""
    results = feed_vm.get_filtered_tasks(search_text="' OR '1'='1")
    assert len(results) == 0


# ─── T-AUTO-12: Сортировка по дедлайну ───
def test_sorting_by_deadline(feed_vm):
    """Тест: задачи сортируются по дедлайну (ранние — выше)."""
    # Создаём УНИКАЛЬНЫЙ раздел и задачи
    sec = Section(name="Раздел для сортировки", color="#000")
    sec_id = SectionRepo.create(sec)

    t1 = Task(title="СортировкаB", section_id=sec_id, deadline=datetime.now() + timedelta(days=2))
    t2 = Task(title="СортировкаA", section_id=sec_id, deadline=datetime.now() + timedelta(days=1))
    TaskRepo.create(t1)
    TaskRepo.create(t2)

    # Фильтруем только по этому разделу, чтобы не видеть задачи из других тестов
    results = feed_vm.get_filtered_tasks(section_id=sec_id)
    assert results[0].title == "СортировкаA", "Задача с ранним дедлайном должна быть первой"


# ─── T-AUTO-13: Пустой поиск возвращает все задачи ───
def test_empty_search_returns_all(feed_vm, sample_tasks):
    """Тест: пустой поиск возвращает все задачи раздела."""
    # Фильтруем по разделу sample_tasks, чтобы не видеть задачи из других тестов
    sec = SectionRepo.get_all_active()
    sec_id = next(s.id for s in sec if s.name == "Тестовый раздел")
    results = feed_vm.get_filtered_tasks(section_id=sec_id)
    assert len(results) == 3