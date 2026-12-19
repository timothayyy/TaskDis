from uuid import UUID

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.domains.enums import TaskPriority
from app.models.task_model import Task


@pytest.mark.integration
async def test_create_task(db_session):
    task = Task(
        name="Sample Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(task)
    await db_session.flush()

    assert isinstance(task.id, UUID)
    assert task.name == "Sample Task"
    assert task.command == "echo"
    assert task.arguments == ["hello"]
    assert task.working_directory == "/tmp"
    assert task.priority == TaskPriority.MEDIUM


@pytest.mark.integration
async def test_retrieve_task(db_session, sample_task):
    result = await db_session.execute(select(Task).where(Task.id == sample_task.id))
    fetched = result.scalar_one()

    assert fetched.id == sample_task.id
    assert fetched.name == "Sample Task"
    assert fetched.command == "echo"
    assert fetched.arguments == ["hello"]


@pytest.mark.integration
async def test_update_task(db_session, sample_task):
    sample_task.name = "Updated Task"

    await db_session.flush()
    await db_session.refresh(sample_task)

    assert sample_task.name == "Updated Task"


@pytest.mark.integration
async def test_delete_task(db_session, sample_task):
    await db_session.delete(sample_task)
    await db_session.flush()

    result = await db_session.execute(select(Task).where(Task.id == sample_task.id))
    assert result.scalar_one_or_none() is None


@pytest.mark.integration
async def test_task_defaults(db_session):
    task = Task(
        name="New Sample Task",
        command="echo",
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(task)
    await db_session.flush()
    await db_session.refresh(task)

    assert task.arguments == []
    assert task.timeout_seconds == 60
    assert task.max_retries == 0
    assert task.enabled is True


@pytest.mark.integration
@pytest.mark.parametrize("bad_timeout", [0, -1, -60])
async def test_invalid_timeout(db_session, bad_timeout):
    task = Task(
        name="New Sample Task",
        command="echo",
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
        timeout_seconds=bad_timeout,
    )

    db_session.add(task)

    with pytest.raises(IntegrityError, match="ck_tasks_timeout_seconds"):
        await db_session.flush()


@pytest.mark.integration
@pytest.mark.parametrize("bad_max_retries", [-1, -5, -100])
async def test_invalid_max_retries(db_session, bad_max_retries):
    task = Task(
        name="New Sample Task",
        command="echo",
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
        max_retries=bad_max_retries,
    )

    db_session.add(task)

    with pytest.raises(IntegrityError, match="ck_tasks_max_retries"):
        await db_session.flush()


@pytest.mark.integration
async def test_duplicate_task_id(db_session, sample_task):
    db_session.expunge(sample_task)

    task = Task(
        id=sample_task.id,
        name="New Sample Task",
        command="echo",
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(task)

    with pytest.raises(IntegrityError, match="tasks_pkey"):
        await db_session.flush()


@pytest.mark.integration
@pytest.mark.parametrize("invalid_priority", ["barely", "always", "sure why not"])
async def test_invalid_task_priority(db_session, invalid_priority):
    task = Task(
        name="New Sample Task",
        command="echo",
        working_directory="/tmp",
        priority=invalid_priority,
    )

    db_session.add(task)

    with pytest.raises(DBAPIError, match="invalid input value for enum"):
        await db_session.flush()


@pytest.mark.integration
@pytest.mark.parametrize(
    "missing_field",
    [
        "name",
        "command",
        "working_directory",
        "priority",
    ],
)
async def test_required_fields(db_session, missing_field):
    required_fields = {
        "name": "New Sample Task",
        "command": "echo",
        "working_directory": "/tmp",
        "priority": TaskPriority.MEDIUM,
    }

    del required_fields[missing_field]

    task = Task(**required_fields)

    db_session.add(task)

    with pytest.raises(IntegrityError, match=f'null value in column "{missing_field}"'):
        await db_session.flush()


@pytest.mark.integration
async def test_nullable_description(db_session):
    task = Task(
        name="New Sample Task",
        description=None,  # type: ignore[bad-argument-type]
        command="echo",
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(task)
    await db_session.flush()
    await db_session.refresh(task)

    assert task.description is None  # type: ignore[non-overlapping-comparison]


@pytest.mark.integration
@pytest.mark.parametrize("priority", list(TaskPriority))
async def test_valid_priority_values(db_session, priority):
    task = Task(
        name="Another Sample Task",
        command="echo",
        working_directory="/tmp",
        priority=priority,
    )

    db_session.add(task)
    await db_session.flush()
    await db_session.refresh(task)

    assert task.priority == priority
