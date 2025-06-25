import asyncio
import logging
from typing import Any, AsyncGenerator, Generator, Iterator

import pytest
from aiormq import Connection
from fastapi.testclient import TestClient
from sqlalchemy import CursorResult, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from src.app.core.config import settings
from src.app.main import app
from src.app.services.tasks_publisher import AMQP_URL

logger = logging.getLogger(__name__)

DATABASE_URI = settings.POSTGRES_URI
DATABASE_PREFIX = settings.POSTGRES_SYNC_PREFIX
DATABASE_SCHEMA = settings.POSTGRES_SCHEMA
DATABASE_URL = f"{DATABASE_PREFIX}{DATABASE_URI}"
DATABASE_URL_LOG = (
    f"{settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/" f"{settings.POSTGRES_DB}.{settings.POSTGRES_SCHEMA}"
)

sync_engine = create_engine(DATABASE_URL)
sessionFactory = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)


def drop_test_db(schema: str) -> None:
    logger.info("Drop test DB schema %s" % schema)
    with sessionFactory() as session:
        q = "SELECT schema_name " "FROM information_schema.schemata " f"WHERE schema_name = '{schema}'"
        rows: CursorResult = session.execute(text(q))
        if rows.rowcount:
            session.execute(text(f"DROP SCHEMA {schema} CASCADE"))
            session.commit()


async def drop_amq(delete: bool = False) -> None:
    loop = asyncio.get_running_loop()
    cnx = Connection(AMQP_URL, loop=loop)

    async with cnx:
        channel = await cnx.channel()

        if delete:
            logger.info("Drop AMQP queues")
            await channel.queue_delete(settings.AMQP_TASKS_TOPIC)
            await channel.queue_delete(settings.AMQP_REPORTS_TOPIC)
        else:
            logger.info("Purge AMQP queues")
            _ = await channel.queue_declare(settings.AMQP_TASKS_TOPIC)
            _ = await channel.queue_declare(settings.AMQP_REPORTS_TOPIC)
            await channel.queue_purge(settings.AMQP_TASKS_TOPIC)
            await channel.queue_purge(settings.AMQP_REPORTS_TOPIC)


@pytest.fixture(scope="session", autouse=True)
def setup() -> Iterator[None]:
    asyncio.run(drop_amq())
    drop_test_db(settings.POSTGRES_SCHEMA)
    yield
    drop_test_db(settings.POSTGRES_SCHEMA)
    asyncio.run(drop_amq(delete=True))


@pytest.fixture(scope="session")
def client() -> Generator[TestClient, Any, None]:
    with TestClient(app) as _client:
        yield _client
    app.dependency_overrides = {}
    sync_engine.dispose()


@pytest.fixture
def db() -> Generator[Session, Any, None]:
    with sessionFactory() as session:
        yield session


@pytest.fixture
async def amqp_connection() -> AsyncGenerator[Connection, Any]:
    loop = asyncio.get_running_loop()
    connection = Connection(AMQP_URL, loop=loop)
    async with connection:
        yield connection
