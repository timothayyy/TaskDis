from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.domains.enums import TaskPriority


class TaskBase(BaseModel):
    name: str
    description: str | None = None
    command: str
    arguments: list[str] = Field(default_factory=list)
    working_directory: str
    priority: TaskPriority
    timeout_seconds: int = Field(default=60, gt=0)
    max_retries: int = Field(default=0, ge=0)
    enabled: bool = Field(
        default=True,
        description="Whether the task is immediately enabled.",
        examples=[True],
    )

    model_config = ConfigDict(from_attributes=True)


class TaskCreate(TaskBase):
    model_config = ConfigDict(extra="forbid")


class Task(TaskBase):
    id: UUID


class TaskUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    command: str | None = None
    arguments: list[str] | None = None
    working_directory: str | None = None
    priority: TaskPriority | None = None
    timeout_seconds: int | None = Field(default=None, gt=0)
    max_retries: int | None = Field(default=None, ge=0)
    enabled: bool | None = None

    model_config = ConfigDict(extra="forbid")

    @field_validator(
        "name",
        "command",
        "arguments",
        "working_directory",
        "priority",
        "timeout_seconds",
        "max_retries",
        "enabled",
    )
    @classmethod
    def reject_null_values(cls, value: object) -> object:
        if value is None:
            raise ValueError("Field cannot be explicitly set to None")

        return value
