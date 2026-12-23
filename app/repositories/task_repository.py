from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.enums import TaskPriority
from app.models.task_model import Task

UPDATABLE_TASK_FIELDS: frozenset[str] = frozenset(
    {
        "name",
        "description",
        "command",
        "arguments",
        "working_directory",
        "priority",
        "timeout_seconds",
        "max_retries",
        "enabled",
    }
)


async def create_task(db_session: AsyncSession, task: Task) -> Task:
    db_session.add(task)
    await db_session.flush()
    await db_session.refresh(task)

    return task


async def retrieve_task(db_session: AsyncSession, task_id: UUID) -> Task | None:
    return await db_session.get(Task, task_id)


async def list_task(db_session: AsyncSession) -> Sequence[Task]:
    stmt = select(Task)
    result = await db_session.execute(stmt)

    return result.scalars().all()


async def update_task(
    db_session: AsyncSession, task_id: UUID, **updates: object
) -> Task | None:
    task = await retrieve_task(db_session, task_id)

    if task is None:
        return None

    invalid_fields = updates.keys() - UPDATABLE_TASK_FIELDS

    if invalid_fields:
        raise ValueError(
            f"Cannot update task fields: {', '.join(sorted(invalid_fields))}"
        )

    for field, value in updates.items():
        setattr(task, field, value)

    await db_session.flush()
    await db_session.refresh(task)

    return task


async def delete_task(db_session: AsyncSession, task_id: UUID) -> bool:
    task = await retrieve_task(db_session, task_id)

    if task is None:
        return False

    await db_session.delete(task)
    await db_session.flush()

    return True


async def filter_task(
    db_session: AsyncSession,
    *,
    enabled: bool | None = None,
    priority: TaskPriority | None = None,
    name_contains: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> Sequence[Task]:
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("Offset must be non-negative")

    stmt = select(Task)

    if enabled is not None:
        stmt = stmt.where(Task.enabled.is_(enabled))
    if priority is not None:
        stmt = stmt.where(Task.priority == priority)
    if name_contains is not None:
        stmt = stmt.where(Task.name.ilike(f"%{name_contains}%"))

    stmt = stmt.order_by(Task.name.asc(), Task.id.asc()).limit(limit).offset(offset)
    result = await db_session.execute(stmt)
    return result.scalars().all()
