from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domains.enums import TaskScheduleType
from app.models.schedule_model import Schedule

UPDATABLE_SCHEDULE_FIELDS: frozenset[str] = frozenset(
    {
        "schedule_type",
        "scheduled_at",
        "day_of_week",
        "execution_time",
        "interval_seconds",
        "timezone",
    },
)


async def create_schedule(db_session: AsyncSession, schedule: Schedule) -> Schedule:
    db_session.add(schedule)
    await db_session.flush()
    await db_session.refresh(schedule)

    return schedule


async def retrieve_schedule(
    db_session: AsyncSession, schedule_id: UUID
) -> Schedule | None:
    return await db_session.get(Schedule, schedule_id)


async def list_schedule(db_session: AsyncSession) -> Sequence[Schedule]:
    stmt = select(Schedule)
    result = await db_session.execute(stmt)

    return result.scalars().all()


async def update_schedule(
    db_session: AsyncSession, schedule_id: UUID, /, **updates: object
) -> Schedule | None:
    schedule = await retrieve_schedule(db_session, schedule_id)

    if schedule is None:
        return None

    invalid_fields = updates.keys() - UPDATABLE_SCHEDULE_FIELDS

    if invalid_fields:
        raise ValueError(
            f"Cannot update schedule fields: {', '.join(sorted(invalid_fields))}"
        )

    for field, value in updates.items():
        setattr(schedule, field, value)

    await db_session.flush()
    await db_session.refresh(schedule)

    return schedule


async def delete_schedule(db_session: AsyncSession, schedule_id: UUID) -> bool:
    schedule = await retrieve_schedule(db_session, schedule_id)

    if schedule is None:
        return False

    await db_session.delete(schedule)
    await db_session.flush()

    return True


async def list_schedules_by_task(
    db_session: AsyncSession,
    task_id: UUID,
) -> Sequence[Schedule]:
    stmt = select(Schedule).where(Schedule.task_id == task_id)

    result = await db_session.execute(stmt)

    return result.scalars().all()


async def filter_schedules(
    db_session: AsyncSession,
    *,
    task_id: UUID | None = None,
    schedule_type: TaskScheduleType | None = None,
    limit: int = 100,
    offset: int = 0,
) -> Sequence[Schedule]:
    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("Offset must be non-negative")

    stmt = select(Schedule)

    if task_id is not None:
        stmt = stmt.where(Schedule.task_id == task_id)
    if schedule_type is not None:
        stmt = stmt.where(Schedule.schedule_type == schedule_type)

    stmt = (
        stmt.order_by(Schedule.created_at.asc(), Schedule.schedule_id.asc())
        .limit(limit)
        .offset(offset)
    )
    result = await db_session.execute(stmt)
    return result.scalars().all()
