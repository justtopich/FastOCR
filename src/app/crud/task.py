from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.status_code import StatusCodeEnum
from ..models.task import Task
from ..models.task_status import TaskStatus
from ..schemas.task import TaskCreate, TaskRead, TaskStatusRead


async def create_task_status(session: AsyncSession, task: Task) -> TaskStatus:
    taskStatus = TaskStatus(taskId=task.id)

    session.add(taskStatus)
    return taskStatus


async def create_task(session: AsyncSession, newTask: TaskCreate) -> TaskRead:
    task = Task(**newTask.model_dump())
    session.add(task)

    await session.flush()
    await session.refresh(task)

    taskStatus = await create_task_status(session, task)

    await session.commit()
    await session.refresh(taskStatus)

    fields = {**task.to_dict(), **taskStatus.to_dict()}
    fields["statusCode"] = StatusCodeEnum(fields.pop("statusId")).name

    return TaskRead(**fields)


async def read_task(session: AsyncSession, pk: int | None = None, token: str | None = None) -> TaskRead | None:
    q = select(Task, TaskStatus).join(TaskStatus, Task.id == TaskStatus.taskId)

    if token is not None:
        q = q.filter(TaskStatus.token == token)
    else:
        q = q.filter(Task.id == pk)

    rows = await session.execute(q)
    row = rows.all()

    if row:
        fields = {**row[0][0].to_dict(), **row[0][1].to_dict()}
        fields["statusCode"] = StatusCodeEnum(fields.pop("statusId")).name
        return TaskRead(**fields)
    else:
        return None


async def status_task(session: AsyncSession, pk: int | None = None, token: str | None = None) -> TaskStatusRead | None:
    taskStatus: TaskStatus

    if pk is not None:
        taskStatus = await session.scalar(select(TaskStatus).where(TaskStatus.taskId == pk))
    else:
        taskStatus = await session.scalar(select(TaskStatus).where(TaskStatus.token == token))

    fields = taskStatus.to_dict()
    fields["statusCode"] = StatusCodeEnum(fields.pop("statusId")).name

    return TaskStatusRead(**fields)


def update_task() -> None: ...


def delete_task() -> None: ...
