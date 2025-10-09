from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import APIRouter, FastAPI
from filelock import AsyncFileLock

from ..services.reports_consumer import reportsConsumer
from ..services.task_service import taskService
from ..utils.logger import logging
from ..worker.tasks_cleaner import TasksCleaner
from .db import dataBase

tasksCleaner = TasksCleaner()
logger = logging.getLogger("")

lock = AsyncFileLock("file.lock")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    await dataBase.create_tables()
    await taskService.start()
    await reportsConsumer.start(taskService)

    try:
        await lock.acquire(timeout=0.05)
    except TimeoutError:
        pass
    else:
        await tasksCleaner.start()

    yield

    await reportsConsumer.stop()
    await taskService.stop()

    if tasksCleaner.worker is not None:
        await tasksCleaner.stop()
        await lock.release()


def create_app(router: APIRouter) -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    app.include_router(router)

    return app
