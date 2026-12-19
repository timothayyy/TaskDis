from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domains.enums import TaskPriority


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
