from datetime import UTC, datetime, time, timedelta
from uuid import UUID, uuid4

import pytest

from app.domains.enums import Days, TaskPriority, TaskScheduleType
from app.models.schedule_model import Schedule
from app.models.task_model import Task
from app.repositories.schedule_repository import (
    create_schedule,
    delete_schedule,
    filter_schedules,
    list_schedule,
    list_schedules_by_task,
    retrieve_schedule,
    update_schedule,
)

pytestmark = pytest.mark.integration


async def test_create_schedule(db_session, sample_task):
    schedule = Schedule(
        schedule_type=TaskScheduleType.INTERVAL,
        task_id=sample_task.id,
        interval_seconds=60,
    )

    created = await create_schedule(db_session, schedule)

    assert isinstance(created.schedule_id, UUID)
    assert created.task_id == sample_task.id
    assert created.schedule_type == TaskScheduleType.INTERVAL
    assert created.interval_seconds == 60

    schedule_id = created.schedule_id
    db_session.expunge(created)

    fetched = await db_session.get(Schedule, schedule_id)

    assert fetched is not None
    assert fetched.schedule_id == schedule_id
    assert fetched.schedule_type == TaskScheduleType.INTERVAL
    assert fetched.interval_seconds == 60


async def test_retrieve_schedule(db_session, sample_schedule):
    db_session.expunge(sample_schedule)

    fetched = await retrieve_schedule(db_session, sample_schedule.schedule_id)

    assert fetched is not None
    assert fetched.schedule_id == sample_schedule.schedule_id
    assert fetched.task_id == sample_schedule.task_id
    assert fetched.schedule_type == TaskScheduleType.INTERVAL
    assert fetched.interval_seconds == 60


async def test_retrieve_nonexistent_schedule(db_session):
    nonexistent_schedule_id = uuid4()

    result = await retrieve_schedule(db_session, nonexistent_schedule_id)

    assert result is None


async def test_list_schedules(db_session, sample_schedule, sample_task):
    schedule = Schedule(
        schedule_type=TaskScheduleType.INTERVAL,
        task_id=sample_task.id,
        interval_seconds=60,
    )

    db_session.add(schedule)
    await db_session.flush()

    fetched = await list_schedule(db_session)

    assert len(fetched) == 2
    assert {s.schedule_id for s in fetched} == {
        sample_schedule.schedule_id,
        schedule.schedule_id,
    }


async def test_list_schedules_empty(db_session):
    fetched = await list_schedule(db_session)

    assert fetched == []


async def test_update_schedule(db_session, sample_schedule):
    schedule_id = sample_schedule.schedule_id

    fetched = await update_schedule(
        db_session,
        schedule_id,
        interval_seconds=75,
    )

    assert fetched is not None
    assert fetched.schedule_id == schedule_id
    assert fetched.interval_seconds == 75

    db_session.expunge(fetched)

    persisted = await db_session.get(Schedule, schedule_id)

    assert persisted is not None
    assert persisted.interval_seconds == 75


async def test_update_multiple_schedule_fields(db_session, sample_schedule):
    schedule_id = sample_schedule.schedule_id
    original_task_id = sample_schedule.task_id

    fetched = await update_schedule(
        db_session, schedule_id, interval_seconds=120, timezone="America/New_York"
    )

    assert fetched is not None
    assert fetched.schedule_id == schedule_id
    assert fetched.task_id == original_task_id
    assert fetched.interval_seconds == 120
    assert fetched.timezone == "America/New_York"

    db_session.expunge(fetched)

    persisted = await db_session.get(Schedule, schedule_id)

    assert persisted is not None
    assert persisted.task_id == original_task_id
    assert persisted.interval_seconds == 120
    assert persisted.timezone == "America/New_York"


async def test_update_nonexistent_schedule(db_session):
    nonexistent_schedule_id = uuid4()

    result = await update_schedule(
        db_session, nonexistent_schedule_id, schedule_type=TaskScheduleType.INTERVAL
    )

    assert result is None


@pytest.mark.parametrize(
    "invalid_field",
    [
        "schedule_id",
        "task_id",
        "created_at",
        "task",
        "nonexistent_field",
    ],
)
async def test_update_disallowed_schedule_fields(
    db_session, sample_schedule, invalid_field
):
    with pytest.raises(
        ValueError, match=f"Cannot update schedule fields: {invalid_field}"
    ):
        await update_schedule(
            db_session,
            sample_schedule.schedule_id,
            **{invalid_field: None},
        )


async def test_delete_schedule(db_session, sample_schedule):
    schedule_id = sample_schedule.schedule_id

    result = await delete_schedule(db_session, schedule_id)
    assert result is True

    fetched = await db_session.get(Schedule, schedule_id)
    assert fetched is None


async def test_delete_nonexistent_schedule(db_session):
    nonexistent_schedule_id = uuid4()

    result = await delete_schedule(db_session, nonexistent_schedule_id)
    assert result is False


async def test_list_schedules_by_task(db_session, sample_task, sample_schedule):
    other_task = Task(
        name="Other Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(other_task)
    await db_session.flush()

    schedules = [
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=60,
        ),
        Schedule(
            task_id=other_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=75,
        ),
    ]

    db_session.add_all(schedules)
    await db_session.flush()

    fetched = await list_schedules_by_task(db_session, sample_task.id)

    assert len(fetched) == 2
    assert {s.schedule_id for s in fetched} == {
        sample_schedule.schedule_id,
        schedules[0].schedule_id,
    }
    assert all(s.task_id == sample_task.id for s in fetched)


async def test_list_schedules_by_task_without_schedules(db_session, sample_task):
    result = await list_schedules_by_task(db_session, sample_task.id)

    assert result == []


async def test_list_schedules_by_nonexistent_task(db_session):
    nonexistent_task_id = uuid4()

    result = await list_schedules_by_task(db_session, nonexistent_task_id)

    assert result == []


async def test_filter_schedules_by_task_id(db_session, sample_task, sample_schedule):
    other_task = Task(
        name="Other Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(other_task)
    await db_session.flush()

    schedules = [
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=60,
        ),
        Schedule(
            task_id=other_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=75,
        ),
    ]

    db_session.add_all(schedules)
    await db_session.flush()

    fetched = await filter_schedules(
        db_session,
        task_id=sample_task.id,
    )

    assert len(fetched) == 2
    assert {s.schedule_id for s in fetched} == {
        sample_schedule.schedule_id,
        schedules[0].schedule_id,
    }
    assert all(s.task_id == sample_task.id for s in fetched)


@pytest.mark.parametrize("schedule_type", list(TaskScheduleType))
async def test_filter_schedules_by_type(db_session, sample_task, schedule_type):
    schedules = [
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.ONCE,
            scheduled_at=datetime.now(UTC) + timedelta(hours=1),
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.RECURRING,
            day_of_week=1,
            execution_time=time(12, 0),
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=60,
        ),
    ]

    db_session.add_all(schedules)
    await db_session.flush()

    fetched = await filter_schedules(
        db_session,
        schedule_type=schedule_type,
    )

    assert len(fetched) == 1
    assert fetched[0].schedule_type == schedule_type


@pytest.mark.parametrize("schedule_type", list(TaskScheduleType))
async def test_filter_schedules_by_multiple_criteria(
    db_session, sample_task, schedule_type
):
    other_task = Task(
        name="Other Sample Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(other_task)
    await db_session.flush()

    schedules = [
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.ONCE,
            scheduled_at=datetime(2030, 1, 1, 12, 00, tzinfo=UTC),
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.RECURRING,
            day_of_week=Days.MONDAY,
            execution_time=time(9, 30),
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=60,
        ),
        Schedule(
            task_id=other_task.id,
            schedule_type=TaskScheduleType.RECURRING,
            day_of_week=Days.TUESDAY,
            execution_time=time(10, 45),
        ),
        Schedule(
            task_id=other_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=75,
        ),
    ]

    db_session.add_all(schedules)
    await db_session.flush()

    fetched = await filter_schedules(
        db_session,
        task_id=sample_task.id,
        schedule_type=schedule_type,
    )

    assert len(fetched) == 1
    assert fetched[0].task_id == sample_task.id
    assert fetched[0].schedule_type == schedule_type


async def test_filter_schedules_no_matches(db_session, sample_schedule):
    results = await filter_schedules(db_session, schedule_type=TaskScheduleType.ONCE)

    assert results == []


async def test_filter_schedules_without_filters(db_session, sample_schedule):
    other_schedule = Schedule(
        task_id=sample_schedule.task_id,
        schedule_type=TaskScheduleType.ONCE,
        scheduled_at=datetime(2030, 1, 1, 12, 00, tzinfo=UTC),
    )

    db_session.add(other_schedule)
    await db_session.flush()

    result = await filter_schedules(db_session)

    assert len(result) == 2
    assert {s.schedule_id for s in result} == {
        sample_schedule.schedule_id,
        other_schedule.schedule_id,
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
async def test_filter_schedules_pagination(
    db_session, sample_task, limit, offset, expected_count
):
    schedules = [
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=60,
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=75,
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=120,
        ),
    ]

    db_session.add_all(schedules)
    await db_session.flush()

    expected_schedules = sorted(
        schedules,
        key=lambda s: (s.created_at, s.schedule_id),
    )

    expected_page = expected_schedules[offset : offset + limit]

    fetched = await filter_schedules(
        db_session,
        limit=limit,
        offset=offset,
    )

    assert len(fetched) == expected_count
    assert [s.schedule_id for s in fetched] == [s.schedule_id for s in expected_page]


async def test_filter_schedules_offsets_beyond_results(db_session, sample_schedule):
    fetched = await filter_schedules(db_session, offset=10)

    assert fetched == []


@pytest.mark.parametrize("limit", [-1, 0, 101])
async def test_filter_schedules_invalid_limit(db_session, limit):
    with pytest.raises(ValueError, match="Limit must be between 1 and 100"):
        await filter_schedules(db_session, limit=limit)


async def test_filter_schedules_invalid_offset(db_session):
    with pytest.raises(ValueError, match="Offset must be non-negative"):
        await filter_schedules(db_session, offset=-1)


async def test_filter_schedules_by_ordering(db_session, sample_task):
    later = datetime(2026, 1, 2, tzinfo=UTC)
    earlier = datetime(2026, 1, 1, tzinfo=UTC)

    schedules = [
        Schedule(
            task_id=sample_task.id,
            schedule_id=UUID(int=3),
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=60,
            created_at=earlier,
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_id=UUID(int=2),
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=75,
            created_at=earlier,
        ),
        Schedule(
            task_id=sample_task.id,
            schedule_id=UUID(int=1),
            schedule_type=TaskScheduleType.INTERVAL,
            interval_seconds=120,
            created_at=later,
        ),
    ]

    db_session.add_all(schedules)
    await db_session.flush()

    expected_ids = [
        UUID(int=2),
        UUID(int=3),
        UUID(int=1),
    ]

    fetched = await filter_schedules(db_session)

    assert len(fetched) == 3
    assert [s.schedule_id for s in fetched] == expected_ids
