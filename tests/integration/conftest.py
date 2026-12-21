import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.domains.enums import TaskScheduleType
from app.models.execution_model import Execution
from app.models.schedule_model import Schedule
from app.models.task_model import Task, TaskPriority


@pytest_asyncio.fixture(scope="function")
async def test_engine():
    test_url = settings.database_url.set(
        host="localhost",
        database="taskdis_test",
    )

    engine = create_async_engine(
        test_url,
        poolclass=NullPool,
    )

    try:
        yield engine
    finally:
        await engine.dispose()


@pytest_asyncio.fixture(scope="function")
async def db_session(test_engine):
    async with test_engine.connect() as connection:
        transaction = await connection.begin()

        session_factory = async_sessionmaker(
            bind=connection,
            class_=AsyncSession,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )

        try:
            async with session_factory() as session:
                yield session
        finally:
            await transaction.rollback()


@pytest_asyncio.fixture(scope="function")
async def sample_task(db_session: AsyncSession) -> Task:
    task = Task(
        name="Sample Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
        timeout_seconds=60,
        max_retries=0,
        enabled=True,
    )
    db_session.add(task)
    await db_session.flush()
    return task


@pytest_asyncio.fixture(scope="function")
async def sample_schedule(
    db_session: AsyncSession,
    sample_task: Task,
) -> Schedule:
    schedule = Schedule(
        task_id=sample_task.id,
        schedule_type=TaskScheduleType.INTERVAL,
        interval_seconds=60,
    )
    db_session.add(schedule)
    await db_session.flush()
    return schedule


@pytest_asyncio.fixture(scope="function")
async def sample_execution(
    db_session: AsyncSession,
    sample_task: Task,
) -> Execution:
    execution = Execution(
        task_id=sample_task.id,
    )
    db_session.add(execution)
    await db_session.flush()
    return execution
