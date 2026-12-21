from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.domains.enums import ExecutionStatus
from app.schemas.execution import Execution


def valid_execution_payload(**overrides) -> dict:
    data = {
        "status": ExecutionStatus.PENDING,
        "execution_id": str(uuid4()),
        "task_id": str(uuid4()),
        "created_at": datetime(2030, 1, 1, 11, 55, tzinfo=timezone.utc),
    }

    data.update(overrides)
    return data


def test_execution_valid_creation_and_defaults():
    execution_id = uuid4()
    task_id = uuid4()
    execution = Execution(
        **valid_execution_payload(execution_id=execution_id, task_id=task_id)
    )

    assert execution.status == ExecutionStatus.PENDING
    assert execution.execution_id == execution_id
    assert execution.task_id == task_id
    assert isinstance(execution.execution_id, UUID)
    assert isinstance(execution.task_id, UUID)
    assert execution.attempt_number == 1
    assert execution.worker_id is None
    assert isinstance(execution.created_at, datetime)
    assert execution.created_at.tzinfo is not None
    assert execution.started_at is None
    assert execution.finished_at is None
    assert execution.error_message is None
    assert execution.exit_code is None


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("status", "not-started"),
        ("status", "success"),
        ("execution_id", "not-valid-uuid"),
        ("task_id", "not-a-valid-id"),
        ("attempt_number", 0),
        ("attempt_number", -1),
        ("attempt_number", None),
        ("worker_id", 123),
        ("created_at", None),
        ("created_at", "not-a-datetime"),
        ("created_at", "2030-01-01T12:00:00"),
        ("started_at", "2030-01-01T12:00:00"),
        ("finished_at", "2030-01-01T12:00:00"),
        ("error_message", 123),
        ("exit_code", 1.5),
    ],
)
def test_execution_validation_errors(field, bad_value):
    with pytest.raises(ValidationError) as exc_info:
        Execution(**valid_execution_payload(**{field: bad_value}))

    error_fields = {err["loc"][0] for err in exc_info.value.errors() if err["loc"]}

    assert field in error_fields


@pytest.mark.parametrize(
    "required_field", ["status", "execution_id", "task_id", "created_at"]
)
def test_execution_missing_required_fields(required_field):
    payload = valid_execution_payload()
    del payload[required_field]

    with pytest.raises(ValidationError) as exc_info:
        Execution(**payload)

    assert any(
        err["loc"] == (required_field,) and err["type"] == "missing"
        for err in exc_info.value.errors()
    )


@pytest.mark.parametrize(
    ("field", "timestamp"),
    [
        ("created_at", datetime(2030, 1, 1, 11, 55, tzinfo=timezone.utc)),
        ("started_at", datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)),
        ("finished_at", datetime(2030, 1, 1, 12, 5, tzinfo=timezone.utc)),
    ],
)
def test_execution_valid_timestamps(field, timestamp):
    execution = Execution(**valid_execution_payload(**{field: timestamp}))

    value = getattr(execution, field)

    assert value == timestamp
    assert isinstance(value, datetime)
    assert value.tzinfo is not None
    assert value.utcoffset() is not None


@pytest.mark.parametrize(
    ("field", "invalid_ts"),
    [
        ("created_at", datetime(2030, 1, 1, 11, 55)),
        ("started_at", datetime(2030, 1, 1, 12, 0)),
        ("finished_at", datetime(2030, 1, 1, 12, 30)),
    ],
)
def test_execution_invalid_timestamps(field, invalid_ts):
    with pytest.raises(ValidationError) as exc_info:
        Execution(**valid_execution_payload(**{field: invalid_ts}))

    assert any(
        err["loc"] == (field,) and err["type"] == "timezone_aware"
        for err in exc_info.value.errors()
    )


@pytest.mark.parametrize("status", list(ExecutionStatus))
def test_execution_valid_statuses(status):
    execution = Execution(**valid_execution_payload(status=status))

    assert execution.status == status
    assert isinstance(execution.status, ExecutionStatus)


def test_execution_from_attributes():
    execution_id = uuid4()
    task_id = uuid4()
    created_at = datetime(2026, 12, 9, 1, 14, 0, tzinfo=timezone.utc)
    started_at = datetime(2026, 12, 9, 1, 15, 0, tzinfo=timezone.utc)
    finished_at = datetime(2026, 12, 9, 1, 16, 0, tzinfo=timezone.utc)

    orm_execution = SimpleNamespace(
        status="failed",
        execution_id=execution_id,
        task_id=task_id,
        attempt_number=2,
        worker_id="worker-01",
        created_at=created_at,
        started_at=started_at,
        finished_at=finished_at,
        error_message="Command execution failed",
        exit_code=1,
    )

    execution = Execution.model_validate(orm_execution)

    assert execution.status == ExecutionStatus.FAILED
    assert execution.execution_id == execution_id
    assert execution.task_id == task_id
    assert execution.attempt_number == 2
    assert execution.worker_id == "worker-01"
    assert execution.created_at == created_at
    assert execution.started_at == started_at
    assert execution.finished_at == finished_at
    assert execution.error_message == "Command execution failed"
    assert execution.exit_code == 1
