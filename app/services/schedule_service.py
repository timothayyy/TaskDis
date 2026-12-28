from collections.abc import Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ScheduleNotFoundError
from app.domains.enums import TaskScheduleType
from app.models.schedule_model import Schedule
from app.repositories import schedule_repository
from app.schemas.schedule import Schedule as ScheduleSchema
from app.schemas.schedule import ScheduleCreate, ScheduleUpdate
from app.services import task_service


async def create_schedule(
    db_session: AsyncSession,
    schedule_data: ScheduleCreate,
) -> Schedule:
    schedule = Schedule(**schedule_data.model_dump())

    try:
        await task_service.retrieve_task(db_session, schedule_data.task_id)
        created_schedule = await schedule_repository.create_schedule(
            db_session, schedule
        )
        await db_session.commit()
    except Exception:
        await db_session.rollback()
        raise

    return created_schedule


async def retrieve_schedule(
    db_session: AsyncSession,
    schedule_id: UUID,
) -> Schedule:
    schedule = await schedule_repository.retrieve_schedule(db_session, schedule_id)

    if schedule is None:
        raise ScheduleNotFoundError(f"Schedule {schedule_id} does not exist")

    return schedule


async def list_schedules(
    db_session: AsyncSession,
) -> Sequence[Schedule]:
    schedules = await schedule_repository.list_schedule(db_session)

    return schedules


async def list_schedules_by_task(
    db_session: AsyncSession,
    task_id: UUID,
) -> Sequence[Schedule]:
    await task_service.retrieve_task(db_session, task_id)

    return await schedule_repository.list_schedules_by_task(
        db_session,
        task_id,
    )


async def update_schedule(
    db_session: AsyncSession,
    schedule_id: UUID,
    schedule_data: ScheduleUpdate,
) -> Schedule:
    updates = schedule_data.model_dump(exclude_unset=True)

    try:
        schedule = await retrieve_schedule(db_session, schedule_id)

        current_data = ScheduleSchema.model_validate(schedule).model_dump()
        current_data.update(updates)

        ScheduleSchema.model_validate(current_data)

        updated_schedule = await schedule_repository.update_schedule(
            db_session,
            schedule_id,
            **updates,
        )

        if updated_schedule is None:
            raise ScheduleNotFoundError(f"Schedule {schedule_id} does not exist")

        await db_session.commit()

    except Exception:
        await db_session.rollback()
        raise

    return updated_schedule


async def delete_schedule(
    db_session: AsyncSession,
    schedule_id: UUID,
) -> None:
    try:
        deleted_schedule = await schedule_repository.delete_schedule(
            db_session, schedule_id
        )

        if not deleted_schedule:
            raise ScheduleNotFoundError(f"Schedule {schedule_id} does not exist")

        await db_session.commit()

    except Exception:
        await db_session.rollback()
        raise


async def filter_schedules(
    db_session: AsyncSession,
    *,
    task_id: UUID | None = None,
    schedule_type: TaskScheduleType | None = None,
    limit: int = 100,
    offset: int = 0,
) -> Sequence[Schedule]:
    return await schedule_repository.filter_schedules(
        db_session,
        task_id=task_id,
        schedule_type=schedule_type,
        limit=limit,
        offset=offset,
    )
