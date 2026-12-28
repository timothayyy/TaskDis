from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import TaskNotFoundError
from app.domains.enums import TaskPriority
from app.models.task_model import Task
from app.repositories import task_repository
from app.schemas.task import TaskCreate, TaskUpdate


async def create_task(
    db_session: AsyncSession,
    task_data: TaskCreate,
) -> Task:
    task = Task(**task_data.model_dump())

    try:
        created_task = await task_repository.create_task(db_session, task)
        await db_session.commit()
    except Exception:
        await db_session.rollback()
        raise

    return created_task


async def retrieve_task(
    db_session: AsyncSession,
    task_id: UUID,
) -> Task:
    task = await task_repository.retrieve_task(db_session, task_id)

    if task is None:
        raise TaskNotFoundError(f"Task {task_id} not found")

    return task


async def list_tasks(
    db_session: AsyncSession,
) -> Sequence[Task]:
    tasks = await task_repository.list_task(db_session)

    return tasks


async def update_task(
    db_session: AsyncSession,
    task_id: UUID,
    task_data: TaskUpdate,
) -> Task:
    updates = task_data.model_dump(exclude_unset=True)

    try:
        updated_task = await task_repository.update_task(
            db_session,
            task_id,
            **updates,
        )
        if updated_task is None:
            raise TaskNotFoundError(f"Task {task_id} does not exist")

        await db_session.commit()

    except Exception:
        await db_session.rollback()
        raise

    return updated_task


async def delete_task(
    db_session: AsyncSession,
    task_id: UUID,
) -> None:
    try:
        deleted = await task_repository.delete_task(db_session, task_id)

        if not deleted:
            raise TaskNotFoundError(f"Task {task_id} does not exist")

        await db_session.commit()

    except Exception:
        await db_session.rollback()
        raise


async def filter_tasks(
    db_session: AsyncSession,
    *,
    enabled: bool | None = None,
    priority: TaskPriority | None = None,
    name_contains: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> Sequence[Task]:
    return await task_repository.filter_task(
        db_session,
        enabled=enabled,
        priority=priority,
        name_contains=name_contains,
        limit=limit,
        offset=offset,
    )
