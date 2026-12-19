from sqlalchemy import Boolean, CheckConstraint, Column, Enum, Integer, Text
from sqlalchemy.dialects.postgresql import ARRAY, UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base
from app.domains.enums import TaskPriority


class Task(Base):
    __tablename__ = "tasks"
    id = Column(
        UUID(as_uuid=True),
        nullable=False,
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )
    name = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    command = Column(Text, nullable=False)
    arguments = Column(ARRAY(Text), nullable=False, default=list, server_default="{}")
    working_directory = Column(Text, nullable=False)
    priority = Column(
        Enum(
            TaskPriority,
            name="task_priority",
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=False,
    )
    timeout_seconds = Column(Integer, nullable=False, default=60, server_default="60")
    max_retries = Column(Integer, nullable=False, default=0, server_default="0")
    enabled = Column(Boolean, nullable=False, default=True, server_default="true")

    __table_args__ = (
        CheckConstraint(
            "timeout_seconds > 0",
            name="ck_tasks_timeout_seconds",
        ),
        CheckConstraint(
            "max_retries >= 0",
            name="ck_tasks_max_retries",
        ),
    )

    schedules = relationship(
        "Schedule",
        cascade="all, delete-orphan",
        back_populates="task",
        passive_deletes=True,
    )
    executions = relationship(
        "Execution",
        cascade="all, delete-orphan",
        back_populates="task",
        passive_deletes=True,
    )
