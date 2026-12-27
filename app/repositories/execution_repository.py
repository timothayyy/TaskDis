from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.enums import ExecutionStatus
from app.models.execution_model import Execution

UPDATABLE_EXECUTION_FIELDS: frozenset[str] = frozenset(
    {
        "status",
        "worker_id",
        "started_at",
        "finished_at",
        "error_message",
        "exit_code",
    },
)


async def create_execution(db_session: AsyncSession, execution: Execution) -> Execution:
    db_session.add(execution)
    await db_session.flush()
    await db_session.refresh(execution)

    return execution


async def retrieve_execution(
    db_session: AsyncSession, execution_id: UUID
) -> Execution | None:
    return await db_session.get(Execution, execution_id)


async def list_executions(db_session: AsyncSession) -> Sequence[Execution]:
    stmt = select(Execution)
    result = await db_session.execute(stmt)

    return result.scalars().all()


async def update_execution(
    db_session: AsyncSession,
    execution_id: UUID,
    /,
    **updates: object,
) -> Execution | None:
    execution = await retrieve_execution(db_session, execution_id)

    if execution is None:
        return None

    invalid_fields = updates.keys() - UPDATABLE_EXECUTION_FIELDS

    if invalid_fields:
        raise ValueError(
            f"Cannot update execution fields: {', '.join(sorted(invalid_fields))}"
        )

    for field, value in updates.items():
        setattr(execution, field, value)

    await db_session.flush()
    await db_session.refresh(execution)

    return execution


async def delete_execution(db_session: AsyncSession, execution_id: UUID) -> bool:
    execution = await retrieve_execution(db_session, execution_id)

    if execution is None:
        return False

    await db_session.delete(execution)
    await db_session.flush()

    return True


async def list_executions_by_task(
    db_session: AsyncSession, task_id: UUID
) -> Sequence[Execution]:
    stmt = select(Execution).where(Execution.task_id == task_id)

    result = await db_session.execute(stmt)

    return result.scalars().all()


async def filter_executions(
    db_session: AsyncSession,
    *,
    task_id: UUID | None = None,
    status: ExecutionStatus | None = None,
    worker_id: str | None = None,
    attempt_number: int | None = None,
    limit: int = 100,
    offset: int = 0,
) -> Sequence[Execution]:
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("Offset must be non-negative")

    stmt = select(Execution)

    if task_id is not None:
        stmt = stmt.where(Execution.task_id == task_id)
    if status is not None:
        stmt = stmt.where(Execution.status == status)
    if worker_id is not None:
        stmt = stmt.where(Execution.worker_id == worker_id)
    if attempt_number is not None:
        stmt = stmt.where(Execution.attempt_number == attempt_number)

    stmt = (
        stmt.order_by(Execution.created_at.asc(), Execution.execution_id.asc())
        .limit(limit)
        .offset(offset)
    )
    result = await db_session.execute(stmt)
    return result.scalars().all()
