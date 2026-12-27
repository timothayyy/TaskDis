from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from app.domains.enums import ExecutionStatus, TaskPriority
from app.models.execution_model import Execution
from app.models.task_model import Task
from app.repositories.execution_repository import (
    create_execution,
    delete_execution,
    filter_executions,
    list_executions,
    list_executions_by_task,
    retrieve_execution,
    update_execution,
)

pytestmark = pytest.mark.integration


async def test_create_execution(db_session, sample_task):
    execution = Execution(
        task_id=sample_task.id,
    )

    created = await create_execution(db_session, execution)

    assert isinstance(created.execution_id, UUID)
    assert created.task_id == sample_task.id

    execution_id = created.execution_id
    db_session.expunge(created)

    fetched = await db_session.get(Execution, execution_id)

    assert fetched is not None
    assert fetched.execution_id == execution_id
    assert fetched.task_id == sample_task.id


async def test_retrieve_execution(db_session, sample_execution):
    db_session.expunge(sample_execution)

    fetched = await retrieve_execution(db_session, sample_execution.execution_id)

    assert fetched is not None
    assert fetched.execution_id == sample_execution.execution_id
    assert fetched.task_id == sample_execution.task_id


async def test_retrieve_nonexistent_execution(db_session):
    nonexistent_execution_id = uuid4()

    fetched = await retrieve_execution(db_session, nonexistent_execution_id)

    assert fetched is None


async def test_list_executions(db_session, sample_execution, sample_task):
    execution = Execution(
        task_id=sample_task.id,
        status=ExecutionStatus.PENDING,
        created_at=datetime(2030, 1, 1, 12, 00, tzinfo=UTC),
    )

    db_session.add(execution)
    await db_session.flush()

    fetched = await list_executions(db_session)

    assert len(fetched) == 2
    assert {e.execution_id for e in fetched} == {
        sample_execution.execution_id,
        execution.execution_id,
    }


async def test_list_executions_empty(db_session):
    fetched = await list_executions(db_session)

    assert fetched == []


async def test_update_execution(db_session, sample_execution):
    execution_id = sample_execution.execution_id

    fetched = await update_execution(
        db_session, execution_id, status=ExecutionStatus.QUEUED
    )

    assert fetched is not None
    assert fetched.execution_id == execution_id
    assert fetched.status == ExecutionStatus.QUEUED

    db_session.expunge(fetched)

    persisted = await db_session.get(Execution, execution_id)

    assert persisted is not None
    assert persisted.status == ExecutionStatus.QUEUED


async def test_update_execution_multiple_fields(db_session, sample_execution):
    execution_id = sample_execution.execution_id
    started_at = datetime(2030, 12, 31, 11, 59, tzinfo=UTC)
    original_task_id = sample_execution.task_id
    original_attempt_number = sample_execution.attempt_number

    fetched = await update_execution(
        db_session,
        execution_id,
        status=ExecutionStatus.RUNNING,
        worker_id="worker-01",
        started_at=started_at,
    )

    assert fetched is not None
    assert fetched.execution_id == execution_id
    assert fetched.status == ExecutionStatus.RUNNING
    assert fetched.worker_id == "worker-01"
    assert fetched.started_at == started_at

    db_session.expunge(fetched)

    persisted = await db_session.get(Execution, execution_id)

    assert persisted is not None
    assert persisted.status == ExecutionStatus.RUNNING
    assert persisted.worker_id == "worker-01"
    assert persisted.started_at == started_at
    assert persisted.task_id == original_task_id
    assert persisted.attempt_number == original_attempt_number


async def test_update_nonexistent_execution(db_session):
    nonexistent_execution_id = uuid4()

    result = await update_execution(
        db_session, nonexistent_execution_id, status=ExecutionStatus.PENDING
    )

    assert result is None


@pytest.mark.parametrize(
    "invalid_field",
    [
        "execution_id",
        "task_id",
        "attempt_number",
        "created_at",
        "task",
        "nonexistent_field",
    ],
)
async def test_update_disallowed_execution_fields(
    db_session, sample_execution, invalid_field
):
    with pytest.raises(
        ValueError, match=f"Cannot update execution fields: {invalid_field}"
    ):
        await update_execution(
            db_session,
            sample_execution.execution_id,
            **{invalid_field: None},
        )


async def test_delete_execution(db_session, sample_execution):
    execution_id = sample_execution.execution_id

    result = await delete_execution(db_session, execution_id)
    assert result is True

    fetched = await db_session.get(Execution, execution_id)
    assert fetched is None


async def test_delete_nonexistent_execution(db_session):
    nonexistent_execution_id = uuid4()

    result = await delete_execution(db_session, nonexistent_execution_id)
    assert result is False


async def test_list_executions_by_task(db_session, sample_execution, sample_task):
    other_task = Task(
        name="Other Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(other_task)
    await db_session.flush()

    executions = [
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
        ),
        Execution(task_id=other_task.id, status=ExecutionStatus.QUEUED),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    fetched = await list_executions_by_task(db_session, sample_task.id)

    assert len(fetched) == 2
    assert {e.execution_id for e in fetched} == {
        sample_execution.execution_id,
        executions[0].execution_id,
    }
    assert all(e.task_id == sample_task.id for e in fetched)


async def test_list_executions_by_task_without_executions(db_session, sample_task):
    result = await list_executions_by_task(db_session, sample_task.id)

    assert result == []


async def test_list_executions_by_nonexistent_task(db_session, sample_task):
    nonexistent_task_id = uuid4()

    result = await list_executions_by_task(db_session, nonexistent_task_id)

    assert result == []


async def test_filter_executions_by_task_id(db_session, sample_execution, sample_task):
    other_task = Task(
        name="Other Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(other_task)
    await db_session.flush()

    executions = [
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
        ),
        Execution(
            task_id=other_task.id,
            status=ExecutionStatus.QUEUED,
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    fetched = await filter_executions(db_session, task_id=sample_task.id)

    assert len(fetched) == 2
    assert {e.execution_id for e in fetched} == {
        sample_execution.execution_id,
        executions[0].execution_id,
    }
    assert all(e.task_id == sample_task.id for e in fetched)


@pytest.mark.parametrize("execution_status", list(ExecutionStatus))
async def test_filter_executions_by_status(db_session, sample_task, execution_status):
    executions = [
        Execution(
            task_id=sample_task.id,
            status=status,
        )
        for status in ExecutionStatus
    ]

    db_session.add_all(executions)
    await db_session.flush()

    fetched = await filter_executions(
        db_session,
        status=execution_status,
    )

    assert len(fetched) == 1
    assert fetched[0].status == execution_status


@pytest.mark.parametrize(
    "worker_id",
    ["worker-01", "worker-02", "worker-03"],
)
async def test_filter_executions_by_worker_id(db_session, sample_task, worker_id):
    executions = [
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
            worker_id="worker-01",
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
            worker_id="worker-02",
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
            worker_id="worker-03",
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    fetched = await filter_executions(db_session, worker_id=worker_id)

    assert len(fetched) == 1
    assert fetched[0].worker_id == worker_id


@pytest.mark.parametrize("attempt_number", [1, 12, 34])
async def test_filter_executions_by_attempt_number(
    db_session, sample_task, attempt_number
):
    executions = [
        Execution(
            task_id=sample_task.id, status=ExecutionStatus.RUNNING, attempt_number=1
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.RUNNING,
            attempt_number=12,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.RUNNING,
            attempt_number=34,
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    fetched = await filter_executions(db_session, attempt_number=attempt_number)

    assert len(fetched) == 1
    assert fetched[0].attempt_number == attempt_number


@pytest.mark.parametrize(
    ("status", "worker_id", "attempt_number"),
    [
        (ExecutionStatus.RUNNING, "worker-01", 1),
        (ExecutionStatus.FAILED, "worker-02", 2),
        (ExecutionStatus.COMPLETED, "worker-03", 5),
    ],
)
async def test_filter_executions_by_multiple_criteria(
    db_session,
    sample_task,
    status,
    worker_id,
    attempt_number,
):
    other_task = Task(
        name="Other Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(other_task)
    await db_session.flush()

    executions = [
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.RUNNING,
            worker_id="worker-01",
            attempt_number=1,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.FAILED,
            worker_id="worker-02",
            attempt_number=2,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.COMPLETED,
            worker_id="worker-03",
            attempt_number=5,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.FAILED,
            worker_id="worker-01",
            attempt_number=1,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.RUNNING,
            worker_id="worker-02",
            attempt_number=1,
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.RUNNING,
            worker_id="worker-01",
            attempt_number=2,
        ),
        Execution(
            task_id=other_task.id,
            status=ExecutionStatus.RUNNING,
            worker_id="worker-01",
            attempt_number=1,
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    fetched = await filter_executions(
        db_session,
        task_id=sample_task.id,
        status=status,
        worker_id=worker_id,
        attempt_number=attempt_number,
    )

    assert len(fetched) == 1
    assert fetched[0].task_id == sample_task.id
    assert fetched[0].status == status
    assert fetched[0].worker_id == worker_id
    assert fetched[0].attempt_number == attempt_number


async def test_filter_executions_no_matches(db_session, sample_execution):
    result = await filter_executions(db_session, worker_id="worker-00")

    assert result == []


async def test_filter_executions_without_filters(db_session, sample_execution):
    other_execution = Execution(
        task_id=sample_execution.task_id,
        status=ExecutionStatus.CANCELLED,
    )

    db_session.add(other_execution)
    await db_session.flush()

    fetched = await filter_executions(db_session)

    assert len(fetched) == 2
    assert {e.execution_id for e in fetched} == {
        sample_execution.execution_id,
        other_execution.execution_id,
    }


@pytest.mark.parametrize(
    ("limit", "offset", "expected_count"),
    [
        (1, 0, 1),
        (2, 0, 2),
        (2, 1, 2),
        (2, 2, 1),
        (3, 0, 3),
    ],
)
async def test_filter_executions_pagination(
    db_session, sample_task, limit, offset, expected_count
):
    executions = [
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
            worker_id="worker-01",
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
            worker_id="worker-02",
        ),
        Execution(
            task_id=sample_task.id,
            status=ExecutionStatus.PENDING,
            worker_id="worker-03",
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    expected_executions = sorted(
        executions, key=lambda e: (e.created_at, e.execution_id)
    )

    expected_page = expected_executions[offset : offset + limit]

    fetched = await filter_executions(
        db_session,
        limit=limit,
        offset=offset,
    )

    assert len(fetched) == expected_count
    assert [e.execution_id for e in fetched] == [e.execution_id for e in expected_page]


async def test_filter_executions_offsets_beyond_results(db_session, sample_execution):
    fetched = await filter_executions(db_session, offset=10)

    assert fetched == []


@pytest.mark.parametrize("limit", [0, -1, 101])
async def test_filter_executions_invalid_limit(db_session, limit):
    with pytest.raises(ValueError, match="Limit must be between 1 and 100"):
        await filter_executions(db_session, limit=limit)


async def test_filter_executions_invalid_offset(db_session):
    with pytest.raises(ValueError, match="Offset must be non-negative"):
        await filter_executions(db_session, offset=-1)


async def test_executions_by_ordering(db_session, sample_task):
    later = datetime(2030, 1, 2, tzinfo=UTC)
    earlier = datetime(2030, 1, 1, tzinfo=UTC)

    executions = [
        Execution(
            task_id=sample_task.id,
            execution_id=UUID(int=3),
            status=ExecutionStatus.PENDING,
            worker_id="worker-01",
            created_at=earlier,
        ),
        Execution(
            task_id=sample_task.id,
            execution_id=UUID(int=2),
            status=ExecutionStatus.PENDING,
            worker_id="worker-02",
            created_at=earlier,
        ),
        Execution(
            task_id=sample_task.id,
            execution_id=UUID(int=1),
            status=ExecutionStatus.PENDING,
            worker_id="worker-03",
            created_at=later,
        ),
    ]

    db_session.add_all(executions)
    await db_session.flush()

    expected_ids = [
        UUID(int=2),
        UUID(int=3),
        UUID(int=1),
    ]

    fetched = await filter_executions(db_session)

    assert len(fetched) == 3
    assert [e.execution_id for e in fetched] == expected_ids
