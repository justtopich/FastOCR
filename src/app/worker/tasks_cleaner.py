import asyncio
import logging
from datetime import datetime
from traceback import format_exc
from typing import Any, List

from asyncpg.pgproto.pgproto import timedelta
from crontab import CronTab
from sqlalchemy import CursorResult, delete, select
from sqlalchemy.dialects import postgresql

from ..core.config import settings
from ..core.db import dataBase
from ..models.task import Task
from ..models.task_status import TaskStatus
from ..models.task_token import TaskToken
from ..services.task_service import TaskService

logger = logging.getLogger("task_cleaner")


class TasksCleaner:
    worker: asyncio.Task[None]
    taskService: TaskService

    def __init__(self, taskService: TaskService) -> None:
        self._stop = False
        self.taskService = taskService
        self.expireTimeH = settings.TASK_EXPIRE_H
        self._batchSize = 4
        self.cron = CronTab(settings.TASK_CLEAN_CRON)
        self.nextStart: datetime = self.cron.next(return_datetime=True, default_utc=False)

    @staticmethod
    async def _delete_tasks(pks: List[int]) -> CursorResult[Any]:
        query = delete(Task).where(Task.id.in_(pks))
        async with dataBase.get_session() as session:
            result = await session.execute(query)
            await session.commit()

            if result is None:
                raise ValueError("Result is None")
            else:
                return result

    async def clear_db(self) -> None:
        logger.info("Starts cleaning process.")
        deleted = 0

        async with dataBase.get_session() as session:
            outDate = datetime.now() - timedelta(hours=self.expireTimeH)
            query = (
                select(TaskToken).filter(TaskStatus.taskId == TaskToken.taskId).filter(TaskStatus.createdAt < outDate)
            )
            query.execution_options(stream_results=True, max_row_buffer=self._batchSize, yield_per=self._batchSize)

            # https://docs.sqlalchemy.org/en/20/core/connections.html#sqlalchemy.engine.CursorResult.partitions
            # See Result.partitions() with yield_per execution option

            toDelete: List[int] = []

            try:
                parts = await session.stream(query)
            except Exception:
                stmt = query.compile(dialect=postgresql.dialect())
                logger.error("Select old task (%s). Err: %s" % (stmt, format_exc()))
                return

            async for rows in parts.partitions(self._batchSize):
                if self._stop:
                    logger.warning("Canceled by stopping")
                    break

                for row in rows:
                    logger.info("Delete task %s" % row[0].token)
                    toDelete.append(row[0].taskId)

                if toDelete:
                    try:
                        result = await self._delete_tasks(toDelete)
                    except Exception:
                        stmt = query.compile(dialect=postgresql.dialect())
                        logger.error("Delete old task (%s). Err: %s" % (stmt, format_exc()))
                        return
                    else:
                        deleted += result.rowcount
                        toDelete.clear()

        logger.info("Stop cleaning process. Deleted %s tasks" % deleted)

    async def main(self) -> None:
        logger.info("Next cleaning process will be at %s" % self.nextStart)

        while not self._stop:
            if self.nextStart > datetime.now():
                await asyncio.sleep(5)
            else:
                try:
                    await self.clear_db()
                except Exception:
                    logger.error(format_exc())

                self.nextStart: datetime = self.cron.next(return_datetime=True, default_utc=False)  # type: ignore

        logger.debug("Stopped Task cleaner")

    async def start(self) -> None:
        if self.expireTimeH == -1:
            logger.warning("Tasks Cleaner disabled")
        else:
            logger.info(f"Tasks expiration time is set for {self.expireTimeH} hours")
            self.worker = asyncio.create_task(self.main())

    async def stop(self) -> None:
        if self.expireTimeH != -1:
            logger.info("Stopping Task cleaner")
            self._stop = True
            await self.worker
