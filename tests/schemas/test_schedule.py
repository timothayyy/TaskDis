from datetime import datetime, time, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.domains.enums import Days, TaskScheduleType
from app.schemas.schedule import Schedule


def valid_schedule_payload(**overrides) -> dict:
    data = {
        "schedule_id": str(uuid4()),
        "task_id": str(uuid4()),
        "schedule_type": TaskScheduleType.ONCE,
        "scheduled_at": datetime(2026, 8, 12, 16, 32, 0, tzinfo=timezone.utc),
    }

    data.update(overrides)
    return data


def test_schedule_valid_creation_and_defaults():
    schedule_id = uuid4()
    task_id = uuid4()
    schedule = Schedule(
        **valid_schedule_payload(schedule_id=schedule_id, task_id=task_id)
    )

    assert schedule.schedule_id == schedule_id
    assert schedule.task_id == task_id
    assert isinstance(schedule.schedule_id, UUID)
    assert isinstance(schedule.task_id, UUID)
    assert schedule.day_of_week is None
    assert schedule.execution_time is None
    assert schedule.interval_seconds is None
    assert schedule.timezone == "UTC"
    assert isinstance(schedule.created_at, datetime)
    assert schedule.created_at.tzinfo is not None
    assert schedule.created_at.utcoffset() is not None


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("schedule_id", "not-a-valid-uuid"),
        ("task_id", "not-a-valid-uuid"),
        ("schedule_type", "invalid-type"),
        ("day_of_week", 0),
        ("day_of_week", 8),
        ("scheduled_at", datetime(2030, 1, 1, 12, 0, 0)),
        ("scheduled_at", "2030-01-01T12:00:00"),
        ("execution_time", "25:00:00"),
        ("interval_seconds", -60),
        ("interval_seconds", 0),
        ("created_at", datetime(2030, 1, 1, 12, 0, 0)),
        ("created_at", "2030-01-01T12:00:00"),
        ("timezone", "invalid/timezone"),
    ],
)
def test_schedule_validation_errors(field, bad_value):
    with pytest.raises(ValidationError) as exc_info:
        Schedule(**valid_schedule_payload(**{field: bad_value}))

    error_fields = {err["loc"][0] for err in exc_info.value.errors() if err["loc"]}

    assert field in error_fields


@pytest.mark.parametrize("required_field", ["schedule_type", "schedule_id", "task_id"])
def test_schedule_missing_required_fields(required_field):
    payload = valid_schedule_payload()
    del payload[required_field]

    with pytest.raises(ValidationError):
        Schedule(**payload)


@pytest.mark.parametrize(
    "overrides",
    [
        # 1. ONCE: requires scheduled_at
        {
            "schedule_type": TaskScheduleType.ONCE,
            "scheduled_at": datetime(2030, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
        },
        # 2. RECURRING (weekly): day_of_week + execution_time
        {
            "schedule_type": TaskScheduleType.RECURRING,
            "scheduled_at": None,
            "day_of_week": 1,
            "execution_time": time(9, 30, 0),
        },
        # 3. INTERVAL: requires interval_seconds
        {
            "schedule_type": TaskScheduleType.INTERVAL,
            "scheduled_at": None,
            "interval_seconds": 300,
        },
    ],
)
def test_task_schedule_valid_configurations(overrides):
    schedule = Schedule(**valid_schedule_payload(**overrides))

    for key, expected_value in overrides.items():
        assert getattr(schedule, key) == expected_value


@pytest.mark.parametrize(
    ("overrides", "expected_message"),
    [
        # --- ONCE invalid cases ---
        (
            {"schedule_type": TaskScheduleType.ONCE, "scheduled_at": None},
            "One-time schedules require scheduled_at.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.ONCE,
                "interval_seconds": 60,
            },
            "One-time schedules cannot specify interval_seconds.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.ONCE,
                "day_of_week": 1,
            },
            "One-time schedules cannot contain day_of_week.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.ONCE,
                "execution_time": time(9, 0, 0),
            },
            "One-time schedules cannot have an execution_time.",
        ),
        # --- RECURRING invalid cases ---
        (
            {
                "schedule_type": TaskScheduleType.RECURRING,
                "scheduled_at": None,
                "day_of_week": Days.MONDAY,
                "execution_time": None,
            },
            "Recurring schedules require execution_time.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.RECURRING,
                "scheduled_at": None,
                "execution_time": time(9, 0, 0),
                "day_of_week": None,
            },
            "Recurring schedules require day_of_week.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.RECURRING,
                "day_of_week": Days.MONDAY,
                "execution_time": time(9, 0, 0),
                "scheduled_at": datetime(
                    2030,
                    1,
                    1,
                    12,
                    0,
                    0,
                    tzinfo=timezone.utc,
                ),
            },
            "Recurring schedules cannot contain scheduled_at.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.RECURRING,
                "scheduled_at": None,
                "day_of_week": Days.MONDAY,
                "execution_time": time(9, 0, 0),
                "interval_seconds": 60,
            },
            "Recurring schedules cannot contain interval_seconds.",
        ),
        # --- INTERVAL invalid cases ---
        (
            {
                "schedule_type": TaskScheduleType.INTERVAL,
                "scheduled_at": None,
                "interval_seconds": None,
            },
            "Interval schedules require interval_seconds",
        ),
        (
            {
                "schedule_type": TaskScheduleType.INTERVAL,
                "scheduled_at": None,
                "interval_seconds": 60,
                "execution_time": time(9, 0, 0),
            },
            "Interval schedules cannot contain execution_time.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.INTERVAL,
                "scheduled_at": datetime(2030, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
                "interval_seconds": 60,
            },
            "Interval schedules cannot contain scheduled_at.",
        ),
        (
            {
                "schedule_type": TaskScheduleType.INTERVAL,
                "scheduled_at": None,
                "day_of_week": Days.MONDAY,
                "interval_seconds": 60,
            },
            "Interval schedules cannot contain day_of_week.",
        ),
    ],
)
def test_schedule_invalid_configurations(overrides, expected_message):
    with pytest.raises(ValidationError, match=expected_message) as exc_info:
        Schedule(**valid_schedule_payload(**overrides))

    # confirm the error came from the model validator (loc == ())
    assert any(err["loc"] == () for err in exc_info.value.errors())


@pytest.mark.parametrize(
    "tz",
    [
        "UTC",
        "America/New_York",
        "Europe/London",
        "Asia/Tokyo",
        "America/Argentina/Buenos_Aires",
    ],
)
def test_schedule_valid_timezones(tz):
    schedule = Schedule(**valid_schedule_payload(timezone=tz))
    assert schedule.timezone == tz


@pytest.mark.parametrize(
    "invalid_tz",
    [
        "Invalid/Timezone",
        "America/Not_A_City",
        "",
        "   ",
        "Mars/Olympus",
        None,
    ],
)
def test_schedule_invalid_timezones(invalid_tz):
    with pytest.raises(ValidationError) as exc_info:
        Schedule(**valid_schedule_payload(timezone=invalid_tz))
    assert any(err["loc"] == ("timezone",) for err in exc_info.value.errors())


def test_schedule_from_attributes():
    schedule_id = uuid4()
    task_id = uuid4()
    scheduled_at = datetime(2030, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    created_at = datetime(2026, 12, 8, 16, 0, 0, tzinfo=timezone.utc)

    orm_schedule = SimpleNamespace(
        schedule_id=schedule_id,
        task_id=task_id,
        schedule_type="once",
        scheduled_at=scheduled_at,
        day_of_week=None,
        execution_time=None,
        interval_seconds=None,
        timezone="America/New_York",
        created_at=created_at,
    )

    schedule = Schedule.model_validate(orm_schedule)

    assert schedule.schedule_id == schedule_id
    assert schedule.task_id == task_id
    assert schedule.schedule_type == TaskScheduleType.ONCE
    assert schedule.scheduled_at == scheduled_at
    assert schedule.timezone == "America/New_York"
    assert schedule.created_at == created_at
