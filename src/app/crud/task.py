from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.db import async_get_session
from ..models.status_code import StatusCodeEnum
from ..models.task import Task
from ..models.task_status import TaskStatus
from ..models.task_token import TaskToken
from ..schemas.task import TaskCreate
from ..utils.exceptions import ReportRejectError


class TaskCRUD:
    @staticmethod
    async def create_task(session: AsyncSession, newTask: TaskCreate) -> tuple[Task, TaskStatus, TaskToken]:
        task = Task(**newTask.model_dump())
        session.add(task)

        await session.flush()

        taskToken = TaskToken(task.id)
        taskStatus = TaskStatus(taskId=task.id)

        session.add_all((taskStatus, taskToken))

        await session.commit()
        return task, taskStatus, taskToken

    @staticmethod
    async def get_task_token(session: AsyncSession, pk: int | None = None, token: UUID | None = None) -> TaskToken:

        if pk is not None:
            taskToken = await session.scalar(select(TaskToken).where(TaskToken.taskId == pk))
        else:
            taskToken = await session.scalar(select(TaskToken).where(TaskToken.token == token))
        return taskToken

    @staticmethod
    async def get_task_status(session: AsyncSession, token: UUID) -> TaskStatus | None:
        query = (
            select(TaskStatus, TaskToken).where(TaskStatus.taskId == TaskToken.taskId).where(TaskToken.token == token)
        )

        taskStatus: TaskStatus = await session.scalar(query)
        return taskStatus

    @staticmethod
    async def update_task_status(
        statusCode: StatusCodeEnum,
        taskId: int | None = None,
        token: UUID | None = None,
        startAt: datetime | None = None,
        endAt: datetime | None = None,
    ) -> None:
        """
        Updating task status by Report.

        :param statusCode: use models.StatusCodeEnum
        :param taskId: better to use
        :param token: use this if no taskId
        :param startAt: can be None if task failed on start
        :param endAt: can be None if task failed while processing
        :return:
        """

        session = await async_get_session().asend(None)

        if taskId is not None:
            query = select(TaskStatus).where(TaskStatus.taskId == taskId)
        else:
            query = select(TaskStatus, TaskToken).where(TaskToken.token == token)

        taskStatus = await session.scalar(query)

        if taskStatus.statusId in (StatusCodeEnum.ERROR, StatusCodeEnum.DONE, StatusCodeEnum.CANCELED):
            raise ReportRejectError(f"Can't update task with status: {StatusCodeEnum(taskStatus.statusId).name}")
        elif statusCode == taskStatus.statusId:
            raise ReportRejectError(f"Duplicated task status: {StatusCodeEnum(taskStatus.statusId).name}")
        elif statusCode < taskStatus.statusId:
            raise ReportRejectError(
                "New status is lower than current: "
                f"{StatusCodeEnum(statusCode).name} < {StatusCodeEnum(taskStatus.statusId).name}"
            )

        taskStatus.statusId = statusCode.value

        if startAt is not None:
            taskStatus.startAt = startAt
        elif endAt is not None:
            taskStatus.endAt = endAt

        await session.commit()

    @staticmethod
    async def get_task(
        session: AsyncSession, pk: int | None = None, token: UUID | None = None
    ) -> tuple[Task, TaskStatus] | None:
        q = (
            select(Task, TaskStatus)
            .join(TaskStatus, TaskStatus.taskId == Task.id)
            .join(TaskToken, TaskToken.taskId == Task.id)
        )

        if token is not None:
            q = q.filter(TaskToken.token == token)
        else:
            q = q.filter(Task.id == pk)

        # a = q.compile(dialect=postgresql.dialect())
        rows = await session.execute(q)
        row = rows.all()
        if row:
            return row[0][0], row[0][1]

    # @staticmethod
    # async def delete_task(
    #         session: AsyncSession,
    #         pk: int | None = None,
    #         token: UUID | None = None
    # ) -> None:
    #     if token is not None:
    #         q = delete(Task).filter(Task.id == TaskStatus.taskId).where(TaskStatus.token == token)
    #     else:
    #         q = delete(Task).where(Task.id == pk)
    #
    #     await session.execute(q)
