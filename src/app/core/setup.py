from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import APIRouter, FastAPI

from ..services.reports_consumer import reportsConsumer
from ..services.task_service import taskService
from ..utils.logger import logging
from ..worker.tasks_cleaner import TasksCleaner
from .db import dataBase

logger = logging.getLogger("")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    tasksCleaner = TasksCleaner(taskService)

    await dataBase.create_tables()
    await taskService.start()
    await reportsConsumer.start(taskService)
    await tasksCleaner.start()
    yield
    await reportsConsumer.stop()
    await tasksCleaner.stop()
    await taskService.stop()


def create_app(router: APIRouter) -> FastAPI:
    app = FastAPI(lifespan=lifespan)
    app.include_router(router)

    return app
