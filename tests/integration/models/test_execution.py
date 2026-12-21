from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import selectinload

from app.domains.enums import ExecutionStatus
from app.models.execution_model import Execution
from app.models.task_model import Task

pytestmark = pytest.mark.integration


async def test_create_execution(db_session, sample_task):
    execution = Execution(
        task_id=sample_task.id,
    )

    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    assert isinstance(execution.execution_id, UUID)
    assert execution.task_id == sample_task.id
    assert execution.status == ExecutionStatus.PENDING


async def test_retrieve_execution(db_session, sample_execution):
    db_session.expunge(sample_execution)

    result = await db_session.execute(
        select(Execution).where(Execution.execution_id == sample_execution.execution_id)
    )
    fetched = result.scalar_one()

    assert fetched.execution_id == sample_execution.execution_id
    assert fetched.task_id == sample_execution.task_id
    assert fetched.status == ExecutionStatus.PENDING


async def test_update_execution(db_session, sample_execution):
    sample_execution.status = ExecutionStatus.QUEUED

    await db_session.flush()
    await db_session.refresh(sample_execution)

    assert sample_execution.status == ExecutionStatus.QUEUED


async def test_delete_execution(db_session, sample_execution):
    await db_session.delete(sample_execution)
    await db_session.flush()

    result = await db_session.execute(
        select(Execution).where(Execution.execution_id == sample_execution.execution_id)
    )

    assert result.scalar_one_or_none() is None


async def test_execution_defaults(db_session, sample_task):
    execution = Execution(task_id=sample_task.id)

    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    assert isinstance(execution.execution_id, UUID)
    assert execution.status == ExecutionStatus.PENDING
    assert execution.attempt_number == 1
    assert isinstance(execution.created_at, datetime)
    assert execution.created_at.tzinfo is not None
    assert execution.created_at.utcoffset() is not None
    # Nullable fields
    # TODO: Remove casts after migrating ORM models to Mapped and mapped_column.
    assert cast(str | None, execution.worker_id) is None
    assert cast(datetime | None, execution.started_at) is None
    assert cast(datetime | None, execution.finished_at) is None
    assert cast(str | None, execution.error_message) is None
    assert cast(int | None, execution.exit_code) is None


@pytest.mark.parametrize("invalid_attempt_number", [0, -1])
async def test_invalid_attempt_number(db_session, sample_task, invalid_attempt_number):
    execution = Execution(
        task_id=sample_task.id,
        attempt_number=invalid_attempt_number,
    )

    db_session.add(execution)

    with pytest.raises(IntegrityError, match="ck_executions_attempt_number"):
        await db_session.flush()


@pytest.mark.parametrize("valid_attempt_number", [1, 2, 5, 10, 100])
async def test_valid_attempt_number(db_session, sample_task, valid_attempt_number):
    execution = Execution(
        task_id=sample_task.id,
        attempt_number=valid_attempt_number,
    )

    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    assert execution.attempt_number == valid_attempt_number


async def test_duplicate_execution_id(db_session, sample_execution):
    db_session.expunge(sample_execution)

    execution = Execution(
        execution_id=sample_execution.execution_id,
        task_id=sample_execution.task_id,
    )

    db_session.add(execution)

    with pytest.raises(IntegrityError, match="executions_pkey"):
        await db_session.flush()


@pytest.mark.parametrize(
    "invalid_execution_status", ["marinating", "nailed it", "rage quit", "never mind"]
)
async def test_invalid_execution_status(
    db_session, sample_task, invalid_execution_status
):
    execution = Execution(
        task_id=sample_task.id,
        status=invalid_execution_status,
    )

    db_session.add(execution)

    with pytest.raises(DBAPIError, match="invalid input value for enum"):
        await db_session.flush()


@pytest.mark.parametrize("valid_execution_status", list(ExecutionStatus))
async def test_valid_execution_status(db_session, sample_task, valid_execution_status):
    execution = Execution(
        task_id=sample_task.id,
        status=valid_execution_status,
    )

    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    assert execution.status == valid_execution_status


async def test_missing_task_id(db_session):
    execution = Execution()

    db_session.add(execution)

    with pytest.raises(IntegrityError, match='null value in column "task_id"'):
        await db_session.flush()


async def test_invalid_task_id(db_session):
    execution = Execution(
        task_id=uuid4(),
    )

    db_session.add(execution)

    with pytest.raises(IntegrityError, match="executions_task_id_fkey"):
        await db_session.flush()


async def test_task_executions_relationship(db_session, sample_task):
    execution = Execution(task_id=sample_task.id)

    db_session.add(execution)
    await db_session.flush()

    stmt = (
        select(Task)
        .where(Task.id == sample_task.id)
        .options(selectinload(Task.executions))
    )

    result = await db_session.execute(stmt)
    task_with_executions = result.scalar_one()

    assert len(task_with_executions.executions) == 1
    assert task_with_executions.executions[0].execution_id == execution.execution_id
    assert task_with_executions.executions[0].task_id == sample_task.id


async def test_multiple_executions_per_task(db_session, sample_task):
    executions = [
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.QUEUED,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.RUNNING,
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    stmt = (
        select(Task)
        .where(Task.id == sample_task.id)
        .options(selectinload(Task.executions))
    )

    result = await db_session.execute(stmt)
    task_with_executions = result.scalar_one()

    assert len(task_with_executions.executions) == 3

    assert {e.execution_id for e in task_with_executions.executions} == {
        e.execution_id for e in executions
    }


async def test_execution_cascade_delete(db_session, sample_task):
    execution = Execution(
        task_id=sample_task.id,
        status=ExecutionStatus.RUNNING,
        attempt_number=1,
    )

    db_session.add(execution)
    await db_session.flush()
    execution_id = execution.execution_id

    await db_session.delete(sample_task)
    await db_session.flush()

    result = await db_session.execute(
        select(Execution).where(Execution.execution_id == execution_id)
    )

    assert result.scalar_one_or_none() is None


async def test_execution_orphan_removal(db_session, sample_task):
    execution = Execution(
        task_id=sample_task.id,
    )

    db_session.add(execution)
    await db_session.flush()
    execution_id = execution.execution_id

    stmt = (
        select(Task)
        .where(Task.id == sample_task.id)
        .options(selectinload(Task.executions))
    )

    task = (await db_session.execute(stmt)).scalar_one()

    task.executions.remove(execution)
    await db_session.flush()

    result = await db_session.execute(
        select(Execution).where(Execution.execution_id == execution_id)
    )

    assert result.scalar_one_or_none() is None
    assert len(task.executions) == 0
    assert await db_session.get(Task, sample_task.id)


async def test_execution_timestamps(db_session, sample_task):
    created_at = datetime(2030, 1, 1, 12, 0, tzinfo=UTC)
    started_at = created_at + timedelta(minutes=1)
    finished_at = started_at + timedelta(seconds=30)

    execution = Execution(
        task_id=sample_task.id,
        status=ExecutionStatus.COMPLETED,
        created_at=created_at,
        started_at=started_at,
        finished_at=finished_at,
    )

    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    assert execution.created_at == created_at
    assert execution.started_at == started_at
    assert execution.finished_at == finished_at

    for timestamp in (
        execution.created_at,
        execution.started_at,
        execution.finished_at,
    ):
        assert timestamp is not None
        assert timestamp.tzinfo is not None
        assert timestamp.utcoffset() is not None


@pytest.mark.parametrize(
    ("status", "exit_code"),
    {
        (ExecutionStatus.COMPLETED, 0),
        (ExecutionStatus.FAILED, 1),
        (ExecutionStatus.FAILED, 127),
        (ExecutionStatus.FAILED, -9),
    },
)
async def test_execution_exit_code(db_session, sample_task, status, exit_code):
    execution = Execution(
        task_id=sample_task.id,
        status=status,
        exit_code=exit_code,
    )

    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    assert execution.exit_code == exit_code


@pytest.mark.parametrize(
    "error_message",
    [
        "Command not found",
        "Permission denied",
        "Prcoess terminated\nExit code: 137",
        "Echnec de l'execution",
        "",
        "x" * 4096,
    ],
)
async def test_execution_error_message(db_session, sample_task, error_message):
    execution = Execution(
        task_id=sample_task.id,
        status=ExecutionStatus.FAILED,
        error_message=error_message,
    )

    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    assert execution.error_message == error_message


async def test_execution_retry_attempts(db_session, sample_task):
    executions = [
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.FAILED,
            attempt_number=1,
            exit_code=1,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.FAILED,
            attempt_number=2,
            exit_code=1,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.COMPLETED,
            attempt_number=3,
            exit_code=0,
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    stmt = (
        select(Execution)
        .where(Execution.task_id == sample_task.id)
        .order_by(Execution.attempt_number)
    )

    result = await db_session.execute(stmt)
    fetched = result.scalars().all()

    assert len(fetched) == 3
    assert [e.attempt_number for e in fetched] == [1, 2, 3]

    assert [e.status for e in fetched] == [
        ExecutionStatus.FAILED,
        ExecutionStatus.FAILED,
        ExecutionStatus.COMPLETED,
    ]

    assert [e.exit_code for e in fetched] == [1, 1, 0]
    assert len({e.execution_id for e in fetched}) == 3
