from uuid import UUID, uuid4

import pytest

from app.domains.enums import TaskPriority
from app.models.task_model import Task
from app.repositories.task_repository import (
    create_task,
    delete_task,
    filter_task,
    list_task,
    retrieve_task,
    update_task,
)

pytestmark = pytest.mark.integration


async def test_create_task(db_session):
    task = Task(
        name="Test Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    created = await create_task(db_session, task)

    assert isinstance(created.id, UUID)
    assert created.name == "Test Task"
    assert created.command == "echo"
    assert created.arguments == ["hello"]
    assert created.working_directory == "/tmp"
    assert created.priority == TaskPriority.MEDIUM

    task_id = created.id
    db_session.expunge(created)

    fetched = await db_session.get(Task, task_id)

    assert fetched is not None
    assert fetched.id == task_id
    assert fetched.name == "Test Task"
    assert fetched.command == "echo"
    assert fetched.arguments == ["hello"]
    assert fetched.working_directory == "/tmp"
    assert fetched.priority == TaskPriority.MEDIUM


async def test_retrieve_task(db_session, sample_task):
    db_session.expunge(sample_task)

    fetched = await retrieve_task(db_session, sample_task.id)

    assert fetched is not None
    assert fetched.id == sample_task.id
    assert fetched.name == sample_task.name
    assert fetched.command == sample_task.command
    assert fetched.arguments == sample_task.arguments
    assert fetched.working_directory == sample_task.working_directory
    assert fetched.priority == sample_task.priority


async def test_retrieve_nonexistent_task(db_session):
    nonexistent_id = uuid4()

    result = await retrieve_task(db_session, nonexistent_id)

    assert result is None


async def test_list_tasks(db_session, sample_task):
    task = Task(
        name="Another Test Task",
        command="echo",
        arguments=["another test"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(task)
    await db_session.flush()

    fetched = await list_task(db_session)

    assert len(fetched) == 2
    assert {t.id for t in fetched} == {sample_task.id, task.id}


async def test_list_tasks_empty(db_session):
    fetched = await list_task(db_session)

    assert fetched == []


async def test_update_task(db_session, sample_task):
    task_id = sample_task.id

    fetched = await update_task(
        db_session,
        task_id,
        name="Updated Task",
    )

    assert fetched.name == "Updated Task"
    assert fetched.id == task_id

    db_session.expunge(fetched)

    persisted = await db_session.get(Task, task_id)

    assert persisted is not None
    assert persisted.name == "Updated Task"


async def test_update_multiple_fields(db_session, sample_task):
    task_id = sample_task.id
    original_command = sample_task.command

    fetched = await update_task(
        db_session,
        task_id,
        name="Another Updated Task",
        priority=TaskPriority.HIGH,
        enabled=False,
    )

    assert fetched is not None
    assert fetched.id == task_id
    assert fetched.name == "Another Updated Task"
    assert fetched.priority == TaskPriority.HIGH
    assert fetched.enabled is False

    db_session.expunge(fetched)

    persisted = await db_session.get(Task, task_id)

    assert persisted is not None
    assert persisted.name == fetched.name
    assert persisted.command == original_command
    assert persisted.priority == fetched.priority
    assert persisted.enabled == fetched.enabled


async def test_update_nonexistent_task(db_session):
    nonexistent_id = uuid4()

    result = await update_task(
        db_session,
        nonexistent_id,
        name="Updated Task",
    )

    assert result is None


@pytest.mark.parametrize(
    "invalid_field",
    ["id", "schedules", "executions", "nonexistent_field"],
)
async def test_update_disallowed_fields(db_session, sample_task, invalid_field):

    with pytest.raises(ValueError, match=f"Cannot update task fields: {invalid_field}"):
        await update_task(
            db_session,
            sample_task.id,
            **{invalid_field: None},
        )


async def test_delete_task(db_session, sample_task):
    task_id = sample_task.id

    result = await delete_task(db_session, task_id)
    assert result is True

    fetched = await db_session.get(Task, task_id)
    assert fetched is None


async def test_delete_nonexistent_task(db_session):
    nonexistent_id = uuid4()

    result = await delete_task(db_session, nonexistent_id)
    assert result is False


@pytest.mark.parametrize("enabled", [True, False])
async def test_filter_tasks_by_enabled(db_session, enabled):
    tasks = [
        Task(
            name="Sample Task",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.MEDIUM,
            enabled=True,
        ),
        Task(
            name="Sample Task",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.MEDIUM,
            enabled=False,
        ),
    ]

    db_session.add_all(tasks)
    await db_session.flush()
    task_id = tasks[0].id if enabled else tasks[1].id

    fetched = await filter_task(db_session, enabled=enabled)

    assert len(fetched) == 1
    assert fetched[0].enabled is enabled
    assert fetched[0].id == task_id


@pytest.mark.parametrize("priority", list(TaskPriority))
async def test_filter_tasks_by_priority(db_session, priority):
    tasks = [
        Task(
            name=f"Task {p.value}",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=p,
        )
        for p in TaskPriority
    ]

    db_session.add_all(tasks)
    await db_session.flush()

    fetched = await filter_task(db_session, priority=priority)

    assert len(fetched) == 1
    assert fetched[0].priority == priority

    expected = next(t for t in tasks if t.priority == priority)

    assert fetched[0].id == expected.id


@pytest.mark.parametrize(
    ("name_contains", "expected_names"),
    [
        ("Database", {"Database Backup", "Database Cleanup"}),
        ("database", {"Database Backup", "Database Cleanup"}),
        ("DATABASE", {"Database Backup", "Database Cleanup"}),
        ("base", {"Database Backup", "Database Cleanup"}),
        ("Email", {"Send Email"}),
        ("Nonexistent", set()),
    ],
)
async def test_filter_tasks_by_name(db_session, name_contains, expected_names):
    tasks = [
        Task(
            name="Database Backup",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.MEDIUM,
        ),
        Task(
            name="Database Cleanup",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.MEDIUM,
        ),
        Task(
            name="Send Email",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.MEDIUM,
        ),
    ]

    db_session.add_all(tasks)
    await db_session.flush()

    fetched = await filter_task(db_session, name_contains=name_contains)

    assert len(fetched) == len(expected_names)
    assert {t.name for t in fetched} == expected_names


@pytest.mark.parametrize(
    ("enabled", "priority", "name_contains", "expected_names"),
    [
        (True, TaskPriority.HIGH, "Database", {"Database Backup"}),
        (False, TaskPriority.HIGH, "Database", {"Database Cleanup"}),
        (True, TaskPriority.LOW, "Database", {"Database Restore"}),
        (True, TaskPriority.HIGH, "Email", {"Send Email"}),
        (False, TaskPriority.LOW, "Database", set()),
        (
            None,
            None,
            "Database",
            {
                "Database Backup",
                "Database Cleanup",
                "Database Restore",
            },
        ),
        (
            None,
            None,
            None,
            {"Database Backup", "Database Cleanup", "Database Restore", "Send Email"},
        ),
    ],
)
async def test_filter_tasks_multiple_criteria(
    db_session, enabled, priority, name_contains, expected_names
):
    tasks = [
        Task(
            name="Database Backup",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.HIGH,
            enabled=True,
        ),
        Task(
            name="Database Cleanup",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.HIGH,
            enabled=False,
        ),
        Task(
            name="Database Restore",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.LOW,
            enabled=True,
        ),
        Task(
            name="Send Email",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.HIGH,
            enabled=True,
        ),
    ]

    db_session.add_all(tasks)
    await db_session.flush()

    fetched = await filter_task(
        db_session,
        enabled=enabled,
        priority=priority,
        name_contains=name_contains,
    )

    assert len(fetched) == len(expected_names)
    assert {t.name for t in fetched} == expected_names


@pytest.mark.parametrize(
    ("limit", "offset", "expected_names"),
    [
        (2, 0, ["Task A", "Task B"]),
        (2, 2, ["Task C", "Task D"]),
        (2, 4, ["Task E"]),
        (2, 5, []),
        (100, 0, ["Task A", "Task B", "Task C", "Task D", "Task E"]),
    ],
)
async def test_filter_tasks_pagination(db_session, limit, offset, expected_names):
    tasks = [
        Task(
            name=f"Task {letter}",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.MEDIUM,
        )
        for letter in ["C", "A", "E", "B", "D"]
    ]

    db_session.add_all(tasks)
    await db_session.flush()

    fetched = await filter_task(db_session, limit=limit, offset=offset)

    assert [t.name for t in fetched] == expected_names


@pytest.mark.parametrize("limit", [-1, 0, 101])
async def test_filter_tasks_invalid_limit(db_session, limit):
    with pytest.raises(ValueError, match="Limit must be between 1 and 100"):
        await filter_task(db_session, limit=limit)


async def test_filter_tasks_invalid_offset(db_session):
    with pytest.raises(ValueError, match="Offset must be non-negative"):
        await filter_task(db_session, offset=-1)


async def test_filter_tasks_ordering(db_session):
    tasks = [
        Task(
            id=uuid4(),
            name="Sample Task",
            command="echo",
            arguments=["hello"],
            working_directory="/tmp",
            priority=TaskPriority.MEDIUM,
        )
        for _ in range(3)
    ]

    db_session.add_all(tasks)
    await db_session.flush()

    expected_ids = sorted(t.id for t in tasks)

    fetched = await filter_task(db_session)

    assert len(fetched) == 3
    assert [t.id for t in fetched] == expected_ids
