from datetime import UTC, datetime, time, timedelta
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import selectinload

from app.domains.enums import Days
from app.models.schedule_model import Schedule, TaskScheduleType
from app.models.task_model import Task

pytestmark = pytest.mark.integration


async def test_create_interval_schedule(db_session, sample_task):
    schedule = Schedule(
        schedule_type=TaskScheduleType.INTERVAL,
        task_id=sample_task.id,
        interval_seconds=60,
    )

    db_session.add(schedule)
    await db_session.flush()
    await db_session.refresh(schedule)

    assert isinstance(schedule.schedule_id, UUID)
    assert schedule.schedule_type == TaskScheduleType.INTERVAL
    assert schedule.task_id == sample_task.id
    assert schedule.interval_seconds == 60


async def test_create_once_schedule(db_session, sample_task):
    scheduled_at = datetime.now(UTC) + timedelta(hours=1)

    schedule = Schedule(
        schedule_type=TaskScheduleType.ONCE,
        task_id=sample_task.id,
        scheduled_at=scheduled_at,
    )

    db_session.add(schedule)
    await db_session.flush()
    await db_session.refresh(schedule)

    assert isinstance(schedule.schedule_id, UUID)
    assert schedule.schedule_type == TaskScheduleType.ONCE
    assert schedule.task_id == sample_task.id
    assert schedule.scheduled_at == scheduled_at


async def test_create_recurring_schedule(db_session, sample_task):
    execution_time = time(9, 30)

    schedule = Schedule(
        schedule_type=TaskScheduleType.RECURRING,
        task_id=sample_task.id,
        day_of_week=Days.MONDAY,
        execution_time=execution_time,
    )

    db_session.add(schedule)
    await db_session.flush()
    await db_session.refresh(schedule)

    assert isinstance(schedule.schedule_id, UUID)
    assert schedule.schedule_type == TaskScheduleType.RECURRING
    assert schedule.task_id == sample_task.id
    assert schedule.day_of_week == Days.MONDAY
    assert schedule.execution_time == execution_time


@pytest.mark.parametrize(
    "schedule_fields",
    [
        {
            "schedule_type": TaskScheduleType.ONCE,
            "scheduled_at": datetime(2030, 1, 1, 9, 30, tzinfo=UTC),
        },
        {
            "schedule_type": TaskScheduleType.RECURRING,
            "day_of_week": Days.MONDAY,
            "execution_time": time(9, 30),
        },
        {
            "schedule_type": TaskScheduleType.INTERVAL,
            "interval_seconds": 60,
        },
    ],
    ids=["once", "recurring", "interval"],
)
async def test_retrieve_schedule(db_session, sample_task, schedule_fields):
    schedule = Schedule(
        task_id=sample_task.id,
        **schedule_fields,
    )

    db_session.add(schedule)
    await db_session.flush()
    db_session.expunge(schedule)

    result = await db_session.execute(
        select(Schedule).where(Schedule.schedule_id == schedule.schedule_id)
    )
    fetched = result.scalar_one()

    for field, expected_value in schedule_fields.items():
        assert getattr(fetched, field) == expected_value

    assert fetched.schedule_id == schedule.schedule_id
    assert fetched.task_id == sample_task.id


async def test_update_schedule(db_session, sample_schedule):
    sample_schedule.interval_seconds = 120

    await db_session.flush()
    await db_session.refresh(sample_schedule)

    assert sample_schedule.interval_seconds == 120


async def test_delete_schedule(db_session, sample_schedule):
    await db_session.delete(sample_schedule)
    await db_session.flush()

    result = await db_session.execute(
        select(Schedule).where(Schedule.schedule_id == sample_schedule.schedule_id)
    )
    assert result.scalar_one_or_none() is None


async def test_schedule_defaults(db_session, sample_task):
    scheduled_at = datetime.now(UTC) + timedelta(hours=1)

    schedule = Schedule(
        scheduled_at=scheduled_at,
        schedule_type=TaskScheduleType.ONCE,
        task_id=sample_task.id,
    )

    db_session.add(schedule)
    await db_session.flush()
    await db_session.refresh(schedule)

    assert isinstance(schedule.schedule_id, UUID)
    assert isinstance(schedule.created_at, datetime)
    assert schedule.created_at.tzinfo is not None
    assert schedule.timezone == "UTC"


@pytest.mark.parametrize("bad_day", [-1, 0, 12, 8])
async def test_invalid_day_of_week(db_session, bad_day, sample_task):
    execution_time = time(9, 30)

    schedule = Schedule(
        schedule_type=TaskScheduleType.RECURRING,
        task_id=sample_task.id,
        day_of_week=bad_day,
        execution_time=execution_time,
    )

    db_session.add(schedule)

    with pytest.raises(IntegrityError, match="ck_schedules_day_of_week"):
        await db_session.flush()


@pytest.mark.parametrize("bad_interval", [-1, 0])
async def test_invalid_interval_seconds(db_session, sample_task, bad_interval):
    schedule = Schedule(
        schedule_type=TaskScheduleType.INTERVAL,
        task_id=sample_task.id,
        interval_seconds=bad_interval,
    )

    db_session.add(schedule)

    with pytest.raises(IntegrityError, match="ck_schedules_interval_seconds"):
        await db_session.flush()


@pytest.mark.parametrize("bad_type", ["sometimes", "maybe once", "maybe not"])
async def test_invalid_schedule_types(db_session, bad_type, sample_task):
    schedule = Schedule(
        schedule_type=bad_type,
        task_id=sample_task.id,
    )

    db_session.add(schedule)

    with pytest.raises(DBAPIError, match="invalid input value for enum"):
        await db_session.flush()


@pytest.mark.parametrize(
    "missing_field",
    [
        "schedule_type",
        "task_id",
    ],
)
async def test_required_fields(db_session, sample_task, missing_field):
    required_fields = {
        "schedule_type": TaskScheduleType.ONCE,
        "task_id": sample_task.id,
        "scheduled_at": datetime.now(UTC) + timedelta(hours=1),
    }

    del required_fields[missing_field]

    schedule = Schedule(**required_fields)
    db_session.add(schedule)

    with pytest.raises(IntegrityError, match=f'null value in column "{missing_field}"'):
        await db_session.flush()


async def test_duplicate_schedule_id(db_session, sample_schedule):
    db_session.expunge(sample_schedule)

    schedule = Schedule(
        schedule_id=sample_schedule.schedule_id,
        task_id=sample_schedule.task_id,
        schedule_type=TaskScheduleType.INTERVAL,
        interval_seconds=120,
    )

    db_session.add(schedule)

    with pytest.raises(IntegrityError, match="schedules_pkey"):
        await db_session.flush()


@pytest.mark.parametrize(
    "invalid_fields",
    [
        {"scheduled_at": None},
        {"day_of_week": Days.MONDAY},
        {"execution_time": time(9, 30)},
        {"interval_seconds": 60},
    ],
)
async def test_invalid_once_schedule(db_session, sample_task, invalid_fields):
    schedule_fields = {
        "scheduled_at": datetime.now(UTC) + timedelta(hours=1),
        "schedule_type": TaskScheduleType.ONCE,
        "task_id": sample_task.id,
    }

    schedule_fields.update(invalid_fields)

    schedule = Schedule(**schedule_fields)
    db_session.add(schedule)

    with pytest.raises(IntegrityError, match="ck_schedules_once"):
        await db_session.flush()


@pytest.mark.parametrize(
    "recurring_invalid_fields",
    [
        {"scheduled_at": datetime.now(UTC) + timedelta(hours=1)},
        {"day_of_week": None},
        {"execution_time": None},
        {"interval_seconds": 60},
    ],
)
async def test_invalid_recurring_schedule(
    db_session, sample_task, recurring_invalid_fields
):
    recurring_schedule_fields = {
        "schedule_type": TaskScheduleType.RECURRING,
        "day_of_week": Days.MONDAY,
        "execution_time": time(9, 30),
        "task_id": sample_task.id,
    }

    recurring_schedule_fields.update(recurring_invalid_fields)

    schedule = Schedule(**recurring_schedule_fields)
    db_session.add(schedule)

    with pytest.raises(IntegrityError, match="ck_schedules_recurring"):
        await db_session.flush()


@pytest.mark.parametrize(
    "interval_invalid_fields",
    [
        {"scheduled_at": datetime.now(UTC) + timedelta(hours=1)},
        {"day_of_week": Days.MONDAY},
        {"execution_time": time(9, 30)},
        {"interval_seconds": None},
    ],
)
async def test_invalid_interval_schedule(
    db_session, sample_task, interval_invalid_fields
):
    interval_schedule_fields = {
        "schedule_type": TaskScheduleType.INTERVAL,
        "task_id": sample_task.id,
        "interval_seconds": 60,
    }

    interval_schedule_fields.update(interval_invalid_fields)

    schedule = Schedule(**interval_schedule_fields)
    db_session.add(schedule)

    with pytest.raises(IntegrityError, match="ck_schedules_interval"):
        await db_session.flush()


async def test_invalid_task_id(db_session):
    scheduled_at = datetime.now(UTC) + timedelta(hours=1)

    schedule = Schedule(
        schedule_type=TaskScheduleType.ONCE, scheduled_at=scheduled_at, task_id=uuid4()
    )

    db_session.add(schedule)

    with pytest.raises(IntegrityError, match="schedules_task_id_fkey"):
        await db_session.flush()


async def test_task_schedules_relationship(db_session, sample_task):
    scheduled_at = datetime.now(UTC) + timedelta(hours=1)

    schedule = Schedule(
        schedule_type=TaskScheduleType.ONCE,
        scheduled_at=scheduled_at,
        task_id=sample_task.id,
    )

    db_session.add(schedule)
    await db_session.flush()

    stmt = (
        select(Task)
        .where(Task.id == sample_task.id)
        .options(selectinload(Task.schedules))
    )

    result = await db_session.execute(stmt)
    task_with_schedules = result.scalar_one()

    assert len(task_with_schedules.schedules) == 1
    assert task_with_schedules.schedules[0].schedule_id == schedule.schedule_id
    assert task_with_schedules.schedules[0].task_id == sample_task.id


async def test_multiple_schedules_per_task(db_session, sample_task):
    scheduled_at = datetime.now(UTC) + timedelta(hours=1)

    schedules = [
        Schedule(
            schedule_type=TaskScheduleType.ONCE,
            scheduled_at=scheduled_at,
            task_id=sample_task.id,
        ),
        Schedule(
            schedule_type=TaskScheduleType.RECURRING,
            task_id=sample_task.id,
            day_of_week=Days.MONDAY,
            execution_time=time(9, 30),
        ),
        Schedule(
            schedule_type=TaskScheduleType.INTERVAL,
            task_id=sample_task.id,
            interval_seconds=60,
        ),
    ]

    db_session.add_all(schedules)
    await db_session.flush()

    stmt = (
        select(Task)
        .where(Task.id == sample_task.id)
        .options(selectinload(Task.schedules))
    )

    result = await db_session.execute(stmt)
    task_with_schedules = result.scalar_one()

    assert len(task_with_schedules.schedules) == 3

    assert {s.schedule_id for s in task_with_schedules.schedules} == {
        s.schedule_id for s in schedules
    }


async def test_schedule_cascade_delete(db_session, sample_task):
    schedule = Schedule(
        task_id=sample_task.id,
        schedule_type=TaskScheduleType.INTERVAL,
        interval_seconds=60,
    )

    db_session.add(schedule)
    await db_session.flush()
    schedule_id = schedule.schedule_id

    await db_session.delete(sample_task)
    await db_session.flush()

    result = await db_session.execute(
        select(Schedule).where(Schedule.schedule_id == schedule_id)
    )

    assert result.scalar_one_or_none() is None


async def test_schedule_orphan_removal(db_session, sample_task):
    scheduled_at = datetime.now(UTC) + timedelta(hours=1)

    schedule = Schedule(
        task_id=sample_task.id,
        schedule_type=TaskScheduleType.ONCE,
        scheduled_at=scheduled_at,
    )

    db_session.add(schedule)
    await db_session.flush()
    schedule_id = schedule.schedule_id

    stmt = (
        select(Task)
        .where(Task.id == sample_task.id)
        .options(selectinload(Task.schedules))
    )
    task = (await db_session.execute(stmt)).scalar_one()

    task.schedules.remove(schedule)
    await db_session.flush()

    result = await db_session.execute(
        select(Schedule).where(Schedule.schedule_id == schedule_id)
    )

    assert result.scalar_one_or_none() is None
    assert len(task.schedules) == 0
    assert await db_session.get(Task, sample_task.id) is not None
