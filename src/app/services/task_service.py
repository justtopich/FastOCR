import asyncio
import logging
import uuid
from functools import wraps
from typing import Any, Awaitable, Callable, Dict, List, ParamSpec, TypeVar

from fastapi.types import DecoratedCallable

from ..core.db import dataBase
from ..crud.task import TaskCRUD
from ..models.status_code import StatusCodeEnum
from ..schemas.task import TaskCreate, TaskRead, TaskStatusRead
from ..schemas.task_report import TaskReport
from ..schemas.worker import Worker
from ..utils.exceptions import ReportRejectError
from .tasks_publisher import TaskPublisher

T = TypeVar("T")
P = ParamSpec("P")
# DecoratoFunc = Callable[P, Awaitable[T]]

logger = logging.getLogger("task_service")


class TaskService:
    def __init__(self) -> None:
        self.publisher: TaskPublisher = TaskPublisher()
        self.workers: List[Worker] = []
        self.workersLang: Dict[str, List[Worker]] = {}
        self._isUpdating = False
        self.isStopping = False

    @staticmethod
    def _wait_workers_update(rate: float | int = 0.05) -> DecoratedCallable:
        def wait_wrapper(fn: Callable[P, Awaitable[T]]) -> Callable[P, Awaitable[T]]:
            @wraps(fn)
            async def wrapper(*args: P.args, **kwargs: P.kwargs) -> Any:
                self: TaskService = args[0]  # type: ignore
                while self._isUpdating:
                    await asyncio.sleep(rate)

                self._isUpdating = True
                result = await fn(*args, **kwargs)
                self._isUpdating = False

                return result

            return wrapper

        return wait_wrapper

    async def start(self) -> None:
        logger.info("Starting Task Service %s" % id(self))
        await self.publisher.connect()
        logger.debug("Started Task Service")

    @_wait_workers_update()
    async def create_task(self, addTask: TaskCreate) -> TaskRead:
        logger.debug("Creating task %s" % TaskCreate)

        if self.isStopping:
            raise UserWarning("Service is stopping")

        async with dataBase.get_session() as session:
            task, taskStatus, taskToken = await TaskCRUD.create_task(session, addTask)

        try:
            await self.publisher.publish_task(task)
        except Exception as e:
            logger.error("Task not published %s" % e)
            async with dataBase.get_session() as session:
                await TaskCRUD.update_task_status(session, taskId=task.id, statusCode=StatusCodeEnum.ERROR)

            raise RuntimeError("fail", e)
        else:
            taskRead = TaskRead(
                **task.to_dict(),
                **taskStatus.to_dict(),
                token=taskToken.token,
                statusCode=StatusCodeEnum(taskStatus.statusId).name,
            )
            logger.debug("Created task %s" % dict(taskRead))
            return taskRead

    @staticmethod
    async def get_task(token: uuid.UUID) -> TaskRead | None:
        async with dataBase.get_session() as session:
            res = await TaskCRUD.get_task(session, token=token)

            if res is not None:
                task, taskStatus = res
                fields = {
                    **task.to_dict(),
                    **taskStatus.to_dict(),
                    "token": token,
                    "statusCode": StatusCodeEnum(taskStatus.statusId).name,
                }
                return TaskRead(**fields)

    @staticmethod
    async def get_task_status(token: uuid.UUID) -> TaskStatusRead | None:
        async with dataBase.get_session() as session:
            taskStatus = await TaskCRUD.get_task_status(session, token=token)
            if taskStatus is not None:
                fields = {
                    **taskStatus.to_dict(),
                    "token": token,
                    "statusCode": StatusCodeEnum(taskStatus.statusId).name,
                }
                return TaskStatusRead(**fields)

    @_wait_workers_update()
    async def register_worker(self, worker: Worker) -> None:
        logger.info("add new worker %s" % worker)
        self.workers.append(worker)

        for lang in worker.lang:
            if lang not in self.workersLang:
                self.workersLang[lang] = [worker]
            else:
                self.workersLang[lang].append(worker)

    @_wait_workers_update()
    async def unregister_worker(self, worker: Worker) -> None:
        logger.info("remove worker %s" % worker)
        self.workers.remove(worker)
        for lang in worker.lang:
            if len(self.workersLang[lang]) == 1:
                del self.workersLang[lang]
            else:
                self.workersLang[lang].remove(worker)

    async def update_task_status(self, report: TaskReport) -> None:
        if self.isStopping:
            raise asyncio.CancelledError("Task Service is stopping")

        try:
            async with dataBase.get_session() as session:
                await TaskCRUD.update_task_status(
                    session=session,
                    taskId=report.taskId,
                    statusCode=report.statusCode,
                    startAt=report.startAt,
                    endAt=report.endAt,
                )
        except ReportRejectError as e:
            raise ReportRejectError(e)
        except Exception as e:
            logger.error("Fail to update task status. token=%s, err: %s" % (report.token, e))
            raise Exception(e)

        logger.info("New task status. %s: %s" % (report.token, report.statusCode.name))
        if report.statusCode == StatusCodeEnum.ERROR:
            logger.error("Task failed. token=%s, err: %s" % (report.token, report.statusDesc))

    async def delete_task(self) -> None: ...

    async def stop(self) -> None:
        logger.info("Stopping Task Service")
        self.isStopping = True
        await self.publisher.close()
        logger.debug("Stopped Task Service")


taskService = TaskService()
