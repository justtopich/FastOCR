from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import APIRouter, FastAPI
from sqlalchemy import insert, text
from sqlalchemy.ext.asyncio import AsyncConnection
from sqlalchemy.schema import CreateSchema

from ..models.status_code import StatusCode, StatusCodeEnum
from ..services.reports_consumer import reportsConsumer
from ..services.task_service import taskService
from ..utils.logger import logging
from ..worker.tasks_cleaner import TasksCleaner
from .db import DATABASE_SCHEMA, Base, asyncEngine

logger = logging.getLogger("")
tasksCleaner = TasksCleaner(taskService)


async def insert_status_code(cnx: AsyncConnection) -> None:
    rows = [(code.value, code.name) for code in StatusCodeEnum]
    data = insert(StatusCode).values(rows)
    await cnx.execute(data)


async def create_tables() -> None:
    cnx: AsyncConnection

    async with asyncEngine.begin() as cnx:
        q = "SELECT schema_name " "FROM information_schema.schemata " f"WHERE schema_name = '{DATABASE_SCHEMA}'"

        exists = await cnx.scalar(text(q))

        # TODO check why it's always True
        # if DATABASE_SCHEMA not in asyncEngine.dialect.get_schema_names():
        if not exists:
            logger.info("Creating database schema")
            await cnx.execute(CreateSchema(DATABASE_SCHEMA, if_not_exists=True))
            await cnx.run_sync(Base.metadata.create_all)

            await insert_status_code(cnx)
            await cnx.commit()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    await create_tables()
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
