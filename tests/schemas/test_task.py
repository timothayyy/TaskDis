from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.schemas.task import Task, TaskCreate, TaskPriority, TaskUpdate


def valid_task_payload(**overrides) -> dict:
    data = {
        "id": str(uuid4()),
        "name": "backup-db",
        "command": "/usr/local/bin/backup.sh",
        "working_directory": "/var/backups",
        "priority": TaskPriority.MEDIUM,
    }
    data.update(overrides)
    return data


def test_task_valid_creation_and_defaults():
    task_id = uuid4()
    task = Task(**valid_task_payload(id=task_id))

    assert task.id == task_id
    assert isinstance(task.id, UUID)
    assert task.description is None
    assert task.arguments == []
    assert task.timeout_seconds == 60
    assert task.max_retries == 0
    assert task.enabled is True


def test_task_default_factory_list_is_not_shared():
    t1 = Task(**valid_task_payload())
    t2 = Task(**valid_task_payload())

    t1.arguments.append("--verbose")
    assert t2.arguments == []


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("id", "not-a-valid-uuid"),
        ("priority", "invalid-priority"),
        ("timeout_seconds", 0),  # violates gt=0
        ("timeout_seconds", -10),  # violates gt=0
        ("max_retries", -1),  # violates ge=0
        ("arguments", "not-a-list"),
    ],
)
def test_task_validation_errors(field, bad_value):
    with pytest.raises(ValidationError) as exc_info:
        Task(**valid_task_payload(**{field: bad_value}))

    # verify error points to the expected field
    error_fields = {err["loc"][0] for err in exc_info.value.errors()}
    assert field in error_fields


@pytest.mark.parametrize(
    "required_field", ["id", "name", "command", "working_directory", "priority"]
)
def test_task_missing_required_fields(required_field):
    payload = valid_task_payload()
    del payload[required_field]

    with pytest.raises(ValidationError):
        Task(**payload)


def test_task_from_attributes():
    orm_like_obj = SimpleNamespace(
        id=uuid4(),
        name="cleanup",
        description="Remove temp files",
        command="rm",
        arguments=["-rf", "/tmp/cache"],
        working_directory="/tmp",
        priority=TaskPriority.LOW,
        timeout_seconds=120,
        max_retries=2,
        enabled=False,
    )

    task = Task.model_validate(orm_like_obj)

    assert task.id == orm_like_obj.id
    assert task.arguments == ["-rf", "/tmp/cache"]
    assert task.enabled is False


def valid_task_create_payload(**overrides) -> dict:
    data = valid_task_payload()
    del data["id"]
    data.update(overrides)
    return data


def test_task_create_valid_creation_and_defaults():
    task = TaskCreate(**valid_task_create_payload())

    assert task.name == "backup-db"
    assert task.description is None
    assert task.arguments == []
    assert task.timeout_seconds == 60
    assert task.max_retries == 0
    assert task.enabled is True


@pytest.mark.parametrize(
    "required_field",
    ["name", "command", "working_directory", "priority"],
)
def test_task_create_missing_required_fields(required_field):
    payload = valid_task_create_payload()
    del payload[required_field]

    with pytest.raises(ValidationError):
        TaskCreate(**payload)


@pytest.mark.parametrize(
    "invalid_field",
    ["id", "schedules", "executions", "nonexistent_field"],
)
def test_task_create_disallowed_fields(invalid_field):
    with pytest.raises(ValidationError):
        TaskCreate(**valid_task_create_payload(**{invalid_field: None}))


def test_task_update_single_field():
    task = TaskUpdate(name="updated-task")

    assert task.model_dump(exclude_unset=True) == {
        "name": "updated-task",
    }


def test_task_update_multiple_fields():
    task = TaskUpdate(
        name="updated-task",
        priority=TaskPriority.HIGH,
        enabled=False,
    )

    assert task.model_dump(exclude_unset=True) == {
        "name": "updated-task",
        "priority": TaskPriority.HIGH,
        "enabled": False,
    }


def test_task_update_empty():
    task = TaskUpdate()

    assert task.model_dump(exclude_unset=True) == {}


def test_task_update_nullable_description():
    task = TaskUpdate(description=None)

    assert task.model_dump(exclude_unset=True) == {
        "description": None,
    }


def test_task_update_clear_arguments():
    task = TaskUpdate(arguments=[])

    assert task.model_dump(exclude_unset=True) == {
        "arguments": [],
    }


@pytest.mark.parametrize(
    "field",
    [
        "name",
        "command",
        "arguments",
        "working_directory",
        "priority",
        "timeout_seconds",
        "max_retries",
        "enabled",
    ],
)
def test_task_update_disallowed_null_values(field):
    with pytest.raises(ValidationError):
        TaskUpdate(**{field: None})


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("priority", "invalid-priority"),
        ("timeout_seconds", 0),
        ("timeout_seconds", -10),
        ("max_retries", -1),
        ("arguments", "not-a-list"),
    ],
)
def test_task_update_validation_errors(field, bad_value):
    with pytest.raises(ValidationError) as exc_info:
        TaskUpdate(**{field: bad_value})

    error_fields = {err["loc"][0] for err in exc_info.value.errors()}
    assert field in error_fields


@pytest.mark.parametrize(
    "invalid_field",
    ["id", "schedules", "executions", "nonexistent_field"],
)
def test_task_update_disallowed_fields(invalid_field):
    with pytest.raises(ValidationError):
        TaskUpdate(**{invalid_field: None})
