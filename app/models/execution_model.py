from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base
from app.domains.enums import ExecutionStatus


class Execution(Base):
    __tablename__ = "executions"
    status = Column(
        Enum(
            ExecutionStatus,
            name="execution_status",
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=False,
        default=ExecutionStatus.PENDING,
        server_default="pending",
    )
    execution_id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        nullable=False,
        server_default=func.gen_random_uuid(),
    )
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    attempt_number = Column(Integer, nullable=False, default=1, server_default="1")
    worker_id = Column(Text, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    exit_code = Column(Integer, nullable=True)

    __table_args__ = (
        CheckConstraint(
            "attempt_number >= 1",
            name="ck_executions_attempt_number",
        ),
        Index(
            "ix_executions_task_id",
            "task_id",
        ),
    )

    task = relationship("Task", back_populates="executions")
