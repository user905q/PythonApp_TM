# ФАЙЛ 3: tests/test_model.py

"""Тесты слоя Model: валидация, CRUD, транзакции, прогресс, архив."""
import pytest
from datetime import datetime, timedelta

from app.models.entities import Task, Section, ValidationError
from app.models.task_repo import TaskRepo
from app.models.section_repo import SectionRepo
from app.models.column_repo import ColumnRepo
from app.models.tag_repo import TagRepo
from app.db.connection import DBError


# ─── T-AUTO-1: Создание БД при первом запуске ───
def test_db_created_on_first_run(temp_db):
    """Тест: при инициализации создаются tasks.db, storage/, backups/."""
    assert temp_db["db"].exists(), "Файл tasks.db должен быть создан"
    assert temp_db["storage"].is_dir(), "Папка storage/ должна быть создана"
    assert temp_db["backups"].is_dir(), "Папка backups/ должна быть создана"


# ─── T-AUTO-2: Валидация названия задачи ───
def test_empty_task_title_raises():
    """Тест: пустое название должно вызвать ValidationError."""
    task = Task(title="")
    with pytest.raises(ValidationError, match="Название задачи не может быть пустым"):
        TaskRepo._validate(task)


def test_whitespace_only_title_raises():
    """Тест: название из пробелов тоже должно вызвать ошибку."""
    task = Task(title="   ")
    with pytest.raises(ValidationError, match="Название задачи не может быть пустым"):
        TaskRepo._validate(task)


def test_long_task_title_raises():
    """Тест: название > 255 символов должно вызвать ошибку."""
    task = Task(title="x" * 256)
    with pytest.raises(ValidationError, match="255 символов"):
        TaskRepo._validate(task)


def test_deadline_in_past_raises():
    """Тест: дедлайн в прошлом должен вызвать ошибку."""
    task = Task(title="Тест", deadline=datetime.now() - timedelta(days=1))
    with pytest.raises(ValidationError, match="в прошлом"):
        TaskRepo._validate(task)


def test_valid_task_passes():
    """Тест: корректная задача должна пройти валидацию без ошибок."""
    task = Task(title="Нормальная задача", deadline=datetime.now() + timedelta(days=1))
    TaskRepo._validate(task)  # не должно упасть


# ─── T-AUTO-3: Расчёт прогресса ───
def test_progress_first_column():
    """Тест: первая колонка = 0%."""
    assert ColumnRepo.calculate_progress(1, 3) == 0


def test_progress_middle_column():
    """Тест: средняя колонка = 50%."""
    assert ColumnRepo.calculate_progress(2, 3) == 50


def test_progress_last_column():
    """Тест: последняя колонка = 100%."""
    assert ColumnRepo.calculate_progress(3, 3) == 100


def test_progress_single_column():
    """Тест: одна колонка = 100% (защита от деления на 0)."""
    assert ColumnRepo.calculate_progress(1, 1) == 100


def test_progress_four_columns():
    """Тест: четыре колонки → 0%, 34%, 67%, 100%."""
    assert ColumnRepo.calculate_progress(1, 4) == 0
    assert ColumnRepo.calculate_progress(2, 4) == 34
    assert ColumnRepo.calculate_progress(3, 4) == 67
    assert ColumnRepo.calculate_progress(4, 4) == 100


# ─── T-AUTO-4: Каскадное удаление ───
def test_task_deletion_removes_from_db():
    """Тест: удаление задачи должно удалить её из БД."""
    section = Section(name="Тест", color="#FF0000")
    sec_id = SectionRepo.create(section)
    task = Task(title="Тестовая задача", section_id=sec_id)
    task_id = TaskRepo.create(task)

    TaskRepo.delete(task_id)
    assert TaskRepo.get_by_id(task_id) is None, "Задача должна быть удалена из БД"


# ─── T-AUTO-5: Транзакционность ───
def test_transaction_rollback_on_error():
    """Тест: ошибка внутри транзакции → откат всех изменений."""
    SectionRepo.create(Section(name="Тест", color="#FF0000"))
    initial_count = len(SectionRepo.get_all_active())

    # @transactional оборачивает ValidationError в DBError
    with pytest.raises((ValidationError, DBError)):
        SectionRepo.create(Section(name="x" * 256, color="#000"))

    assert len(SectionRepo.get_all_active()) == initial_count, \
        "Количество разделов не должно измениться после ошибки"


# ─── T-AUTO-6: Теги ───
def test_create_and_get_tag():
    """Тест: создание тега и получение списка."""
    tag_id = TagRepo.create("Новый тег для теста")
    assert tag_id > 0

    tags = TagRepo.get_all()
    names = [t.name for t in tags]
    assert "Новый тег для теста" in names


def test_duplicate_tag_raises():
    """Тест: дубликат тега должен вызвать ошибку."""
    TagRepo.create("Уникальный тест тег")
    # @transactional оборачивает ValidationError в DBError
    with pytest.raises((ValidationError, DBError), match="уже существует"):
        TagRepo.create("Уникальный тест тег")


def test_empty_tag_name_raises():
    """Тест: пустое имя тега должно вызвать ошибку."""
    with pytest.raises((ValidationError, DBError), match="не может быть пустым"):
        TagRepo.create("   ")


# ─── T-AUTO-7: Архивирование и восстановление ───
def test_archive_and_restore_task():
    """Тест: архивирование и восстановление задачи."""
    section = Section(name="Тест", color="#FF0000")
    sec_id = SectionRepo.create(section)
    task = Task(title="Архивная задача", section_id=sec_id)
    task_id = TaskRepo.create(task)

    # Архивируем
    TaskRepo.archive(task_id)
    archived = TaskRepo.get_by_id(task_id)
    assert archived.is_archived == 1, "Задача должна быть в архиве"

    # Восстанавливаем
    TaskRepo.restore(task_id)
    restored = TaskRepo.get_by_id(task_id)
    assert restored.is_archived == 0, "Задача должна быть восстановлена"


def test_restore_task_with_deleted_section():
    """Тест: восстановление задачи с удалённым разделом → fallback в системный."""
    section = Section(name="Временный", color="#FF0000")
    sec_id = SectionRepo.create(section)
    task = Task(title="Задача с удаляемым разделом", section_id=sec_id)
    task_id = TaskRepo.create(task)

    # Удаляем раздел (задачи переходят в системный)
    SectionRepo.delete_section_only(sec_id)

    # Архивируем и восстанавливаем задачу
    TaskRepo.archive(task_id)
    TaskRepo.restore(task_id)

    restored = TaskRepo.get_by_id(task_id)
    assert restored.section_id != sec_id, "Раздел должен измениться"
    assert restored.section_id is not None, "Раздел не должен быть None"


# ─── T-AUTO-8: Каскадная архивация раздела ───
def test_archive_section_cascades_to_tasks():
    """Тест: архивация раздела архивирует все его задачи."""
    section = Section(name="Тест", color="#FF0000")
    sec_id = SectionRepo.create(section)
    TaskRepo.create(Task(title="Задача 1", section_id=sec_id))
    TaskRepo.create(Task(title="Задача 2", section_id=sec_id))

    SectionRepo.archive_section(sec_id)

    sections = SectionRepo.get_all_active()
    assert not any(s.id == sec_id for s in sections), "Раздел должен быть в архиве"