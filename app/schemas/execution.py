from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.domains.enums import ExecutionStatus


class Execution(BaseModel):
    status: ExecutionStatus
    execution_id: UUID
    task_id: UUID
    attempt_number: int = Field(
        default=1,
        ge=1,
    )
    worker_id: str | None = None
    created_at: AwareDatetime
    started_at: AwareDatetime | None = None
    finished_at: AwareDatetime | None = None
    error_message: str | None = None
    exit_code: int | None = None

    model_config = ConfigDict(from_attributes=True)
