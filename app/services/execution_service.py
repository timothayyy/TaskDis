from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ExecutionNotFoundError
from app.domains.enums import ExecutionStatus
from app.domains.execution_state_machine import (
    is_terminal,
    validate_transition,
)
from app.models.execution_model import Execution
from app.repositories import execution_repository
from app.services import task_service


async def retrieve_execution(
    db_session: AsyncSession,
    execution_id: UUID,
) -> Execution:
    execution = await execution_repository.retrieve_execution(
        db_session,
        execution_id,
    )

    if execution is None:
        raise ExecutionNotFoundError(f"Execution {execution_id} does not exist")

    return execution


async def list_executions(
    db_session: AsyncSession,
) -> Sequence[Execution]:
    executions = await execution_repository.list_executions(db_session)

    return executions


async def list_executions_by_task(
    db_session: AsyncSession,
    task_id: UUID,
) -> Sequence[Execution]:
    await task_service.retrieve_task(db_session, task_id)

    return await execution_repository.list_executions_by_task(
        db_session,
        task_id,
    )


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
    return await execution_repository.filter_executions(
        db_session,
        task_id=task_id,
        status=status,
        worker_id=worker_id,
        attempt_number=attempt_number,
        limit=limit,
        offset=offset,
    )


async def create_execution(
    db_session: AsyncSession,
    task_id: UUID,
    *,
    attempt_number: int = 1,
) -> Execution:
    if attempt_number < 1:
        raise ValueError("Attempt number must be at least 1")

    try:
        await task_service.retrieve_task(db_session, task_id)

        execution = Execution(
            task_id=task_id,
            status=ExecutionStatus.PENDING,
            attempt_number=attempt_number,
        )

        created_execution = await execution_repository.create_execution(
            db_session,
            execution,
        )

        await db_session.commit()

    except Exception:
        await db_session.rollback()
        raise

    return created_execution


async def transition_execution(
    db_session: AsyncSession,
    execution_id: UUID,
    target_status: ExecutionStatus,
) -> Execution:
    try:
        execution = await retrieve_execution(db_session, execution_id)

        validate_transition(execution.status, target_status)

        updates: dict[str, object] = {
            "status": target_status,
        }

        if target_status == ExecutionStatus.RUNNING:
            updates["started_at"] = datetime.now(UTC)

        if is_terminal(target_status):
            updates["finished_at"] = datetime.now(UTC)

        updated_execution = await execution_repository.update_execution(
            db_session,
            execution_id,
            **updates,
        )

        if updated_execution is None:
            raise ExecutionNotFoundError(f"Execution {execution_id} does not exist")

        await db_session.commit()

    except Exception:
        await db_session.rollback()
        raise

    return updated_execution
