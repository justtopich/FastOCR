import os
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles
from filelock import AsyncFileLock

from ..services.reports_consumer import reportsConsumer
from ..services.task_service import taskService
from ..utils.logger import logging
from ..worker.tasks_cleaner import TasksCleaner
from .config import settings
from .db import dataBase
from .docs import setup_docs

tasksCleaner = TasksCleaner()
logger = logging.getLogger("")

lock = AsyncFileLock("file.lock")

API_STATIC_PATH = os.path.abspath(settings.API_STATIC_PATH)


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
    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)

    app.include_router(router)
    print("whereI", os.path.dirname(os.path.realpath(__file__)))
    app.mount("/static", StaticFiles(directory=API_STATIC_PATH), name="static")
    setup_docs(app)

    return app
