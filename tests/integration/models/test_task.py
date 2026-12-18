import pytest
from sqlalchemy import select
from uuid import UUID

from app.domains.enums import TaskPriority
from app.models.task_model import Task

@pytest.mark.integration
async def test_create_task(db_session):
    task = Task(
        name="Sample Task",
        command="echo",
        arguments=["hello"],
        working_directory="/tmp",
        priority=TaskPriority.MEDIUM,
    )

    db_session.add(task)
    await db_session.flush()

    assert isinstance(task.id, UUID)
    assert task.name == "Sample Task"
    assert task.command == "echo"
    assert task.arguments == ["hello"]
    assert task.working_directory == "/tmp"
    assert task.priority == TaskPriority.MEDIUM

@pytest.mark.integration
async def test_retrieve_task(db_session, sample_task):
    result = await db_session.execute(
        select(Task).where(Task.id == sample_task.id)
    )
    fetched = result.scalar_one()

    assert fetched.id == sample_task.id
    assert fetched.name == "Sample Task"
    assert fetched.command == "echo"
    assert fetched.arguments == ["hello"]

@pytest.mark.integration
async def test_update_task(db_session, sample_task):
    sample_task.name = "Updated Task"

    await db_session.flush()
    await db_session.refresh(sample_task)

    assert sample_task.name == "Updated Task"

@pytest.mark.integration
async def test_delete_task(db_session, sample_task):
    await db_session.delete(sample_task)
    await db_session.flush()

    result = await db_session.execute(
        select(Task).where(Task.id == sample_task.id)
    )
    assert result.scalar_one_or_none() is None