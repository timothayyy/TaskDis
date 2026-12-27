from datetime import UTC, datetime, time
from typing import Self
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.domains.enums import Days, TaskScheduleType


def validate_iana_timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError(f"Invalid IANA timezone: {value!r}.") from exc

    return value


class ScheduleBase(BaseModel):
    day_of_week: Days | None = None
    scheduled_at: AwareDatetime | None = None
    schedule_type: TaskScheduleType
    task_id: UUID
    execution_time: time | None = None
    interval_seconds: int | None = Field(default=None, gt=0)
    timezone: str = Field(
        default="UTC",
        validate_default=True,
    )

    model_config = ConfigDict(from_attributes=True)

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        return validate_iana_timezone(value)

    @model_validator(mode="after")
    def check_schedule_type(self) -> Self:
        if self.schedule_type == TaskScheduleType.ONCE:
            if self.scheduled_at is None:
                raise ValueError("One-time schedules require scheduled_at.")
            if self.interval_seconds is not None:
                raise ValueError("One-time schedules cannot specify interval_seconds.")
            if self.day_of_week is not None:
                raise ValueError("One-time schedules cannot contain day_of_week.")
            if self.execution_time is not None:
                raise ValueError("One-time schedules cannot have an execution_time.")

        elif self.schedule_type == TaskScheduleType.RECURRING:
            if self.execution_time is None:
                raise ValueError("Recurring schedules require execution_time.")
            if self.day_of_week is None:
                raise ValueError("Recurring schedules require day_of_week.")
            if self.scheduled_at is not None:
                raise ValueError("Recurring schedules cannot contain scheduled_at.")
            if self.interval_seconds is not None:
                raise ValueError("Recurring schedules cannot contain interval_seconds.")

        elif self.schedule_type == TaskScheduleType.INTERVAL:
            if self.interval_seconds is None:
                raise ValueError("Interval schedules require interval_seconds.")
            if self.scheduled_at is not None:
                raise ValueError("Interval schedules cannot contain scheduled_at.")
            if self.day_of_week is not None:
                raise ValueError("Interval schedules cannot contain day_of_week.")
            if self.execution_time is not None:
                raise ValueError("Interval schedules cannot contain execution_time.")

        return self


class ScheduleCreate(ScheduleBase):
    model_config = ConfigDict(extra="forbid")


class Schedule(ScheduleBase):
    schedule_id: UUID
    created_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))


class ScheduleUpdate(BaseModel):
    day_of_week: Days | None = None
    scheduled_at: AwareDatetime | None = None
    schedule_type: TaskScheduleType | None = None
    execution_time: time | None = None
    interval_seconds: int | None = Field(default=None, gt=0)
    timezone: str | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("schedule_type")
    @classmethod
    def reject_null_schedule_type(
        cls, value: TaskScheduleType | None
    ) -> TaskScheduleType:
        if value is None:
            raise ValueError("Schedule type cannot be explicitly set to None.")

        return value

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str:
        if value is None:
            raise ValueError("Timezone cannot be explicitly set to None.")

        return validate_iana_timezone(value)
