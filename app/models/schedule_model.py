from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    Text,
    Time,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base import Base
from app.domains.enums import TaskScheduleType


class Schedule(Base):
    __tablename__ = "schedules"
    day_of_week = Column(SmallInteger, nullable=True)
    scheduled_at = Column(DateTime(timezone=True), nullable=True)
    schedule_type = Column(
        Enum(
            TaskScheduleType,
            name="task_schedule_type",
            values_callable=lambda enum: [member.value for member in enum],
        ),
        nullable=False,
    )
    schedule_id = Column(
        UUID(as_uuid=True),
        nullable=False,
        primary_key=True,
        server_default=func.gen_random_uuid(),
    )
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False
    )
    execution_time = Column(Time, nullable=True)
    interval_seconds = Column(Integer, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    timezone = Column(Text, nullable=False, default="UTC", server_default="UTC")

    __table_args__ = (
        CheckConstraint(
            "day_of_week >= 1 AND day_of_week <= 7",
            name="ck_schedules_day_of_week",
        ),
        CheckConstraint(
            "interval_seconds > 0",
            name="ck_schedules_interval_seconds",
        ),
        CheckConstraint(
            """
            schedule_type != 'once' OR (
                scheduled_at IS NOT NULL
                AND day_of_week IS NULL
                AND execution_time IS NULL
                AND interval_seconds IS NULL
             )
             """,
            name="ck_schedules_once",
        ),
        CheckConstraint(
            """
            schedule_type != 'recurring' OR (
                scheduled_at IS NULL
                AND day_of_week IS NOT NULL
                AND execution_time IS NOT NULL
                AND interval_seconds IS NULL
             )
             """,
            name="ck_schedules_recurring",
        ),
        CheckConstraint(
            """
            schedule_type != 'interval' OR (
                scheduled_at IS NULL
                AND day_of_week IS NULL
                AND execution_time IS NULL
                AND interval_seconds IS NOT NULL
             )
             """,
            name="ck_schedules_interval",
        ),
        Index(
            "ix_schedules_scheduled_at",
            "scheduled_at",
            postgresql_where=text("scheduled_at IS NOT NULL"),
        ),
        Index(
            "ix_schedules_task_id",
            "task_id",
        ),
    )

    task = relationship("Task", back_populates="schedules")
