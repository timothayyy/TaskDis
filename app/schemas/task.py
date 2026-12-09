from uuid import UUID
from enum import StrEnum, IntEnum
from typing import Self
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator, AwareDatetime
from datetime import datetime, time, UTC
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class Days(IntEnum):
    MONDAY = 1
    TUESDAY = 2
    WEDNESDAY = 3
    THURSDAY = 4
    FRIDAY = 5
    SATURDAY = 6
    SUNDAY = 7

class TaskScheduleType(StrEnum):
    ONCE = "once"
    RECURRING = "recurring"
    INTERVAL = "interval"

class ExecutionStatus(StrEnum):
    PENDING = "pending"
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"

class Task(BaseModel):
    id: UUID
    name: str
    description: str | None = None
    command: str
    arguments: list[str] = Field(default_factory=list)
    working_directory: str
    priority: TaskPriority
    timeout_seconds: int = Field(
        default=60,
        gt=0,
    )
    max_retries: int = Field(
        default=0,
        ge=0,
    )
    enabled: bool = Field(
        default=True,
        description="Whether the task is immediately enabled.",
        examples=[True],
    )

    model_config = ConfigDict(from_attributes=True)

class Schedule(BaseModel):

    day_of_week: Days | None = None
    scheduled_at: AwareDatetime | None = None
    schedule_type: TaskScheduleType
    schedule_id: UUID
    task_id: UUID
    execution_time: time | None = None
    interval_seconds: int | None = Field(
        default=None,
        gt=0,
    )
    created_at: AwareDatetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )
    timezone: str = Field(
        default="UTC",
        validate_default=True,
    )

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        try:
            ZoneInfo(value)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Invalid IANA timezone: {value!r}.") from exc
        return value

    model_config = ConfigDict(from_attributes=True)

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


class Execution(BaseModel):
    status: ExecutionStatus
    execution_id: UUID
    task_id: UUID
    attempt_number: int = Field(
        default=1,
        ge=1,
    )
    worker_id: str | None = None
    started_at: AwareDatetime | None = None
    finished_at: AwareDatetime | None = None
    error_message: str | None = None
    exit_code: int | None = None

    model_config = ConfigDict(from_attributes=True)
