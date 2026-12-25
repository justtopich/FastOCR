import asyncio
import logging
import random
from random import choice, randrange
from string import ascii_letters, digits, punctuation
from typing import Any, AsyncGenerator, Callable, Dict, Generator, Iterator, List

import pytest
from aiormq import Connection
from faker import Faker
from fastapi.testclient import TestClient
from fastocr_server.core.config import settings
from fastocr_server.core.security import get_password_hash
from fastocr_server.main import app
from fastocr_server.services.tasks_publisher import AMQP_URL
from sqlalchemy import CursorResult, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

logger = logging.getLogger(__name__)
fake = Faker()

ADMIN_LOGIN = "admin"
ADMIN_PSW = "123456"
DATABASE_URI = settings.POSTGRES_URI
DATABASE_PREFIX = settings.POSTGRES_SYNC_PREFIX
DATABASE_SCHEMA = settings.POSTGRES_SCHEMA
DATABASE_URL = f"{DATABASE_PREFIX}{DATABASE_URI}"
DATABASE_URL_LOG = (
    f"{settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/" f"{settings.POSTGRES_DB}.{settings.POSTGRES_SCHEMA}"
)

sync_engine = create_engine(DATABASE_URL)
sessionFactory = sessionmaker(bind=sync_engine, autocommit=False, autoflush=False)


# def pytest_collection_modifyitems(items: List[Callable]):
#     first = None
#
#     for idx, i in enumerate(items):
#         if i.originalname == 'test_create_admin_user':
#             first = i
#             break
#
#     if first:
#         del items[idx]
#         items.insert(0, first)


def random_word(min: int, max: int, withDigits: bool = False, withSymbols: bool = False) -> str:
    chars = ascii_letters

    if withDigits:
        chars += digits
    if withSymbols:
        chars += punctuation

    return "".join((choice(chars) for _ in range(randrange(min, max))))


def random_path(levels: int, min: int, max: int) -> str:
    return "/".join(random_word(min, max) for _ in range(levels))


def fake_password_gen() -> str:
    specials = "!@#$%^&*-+="
    chars = [
        choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
        choice("abcdefghijklmnopqrstuvwxyz"),
        choice(digits),
        choice(specials),
    ]
    pool = ascii_letters + digits + specials
    extraLen = randrange(4, 27)
    chars.extend(choice(pool) for _ in range(extraLen))
    random.shuffle(chars)
    return "".join(chars)


def fake_user_gen() -> Dict[str, Any]:
    return {
        "name": random_word(3, 41),
        "email": fake.email(),
        "note": fake.text(max_nb_chars=300),
        "password": fake_password_gen(),
        "superuser": random.choice((True, False)),
    }


@pytest.fixture(scope="module")
def fake_user() -> Generator[Callable[[], Dict[str, str]], Any, None]:
    yield fake_user_gen


def fake_task_post_gen() -> Dict[str, str | bool]:
    return {
        "lang": random_word(2, 5),
        "fileIn": f"{random_path(randrange(1, 5), 1, 6)}/" f"{random_word(2, 5)}.{random_word(2, 5)}",
        "outPath": f"{random_path(randrange(1, 5), 1, 6)}/{random_word(2, 5)}",
        "outFormat": random_word(3, 5),
        "saveIn": choice((True, False)),
        "saveOut": choice((True, False)),
    }


@pytest.fixture(scope="module")
def fake_task_post() -> Generator[Callable[[], Dict[str, str | bool]], Any, None]:
    yield fake_task_post_gen


def drop_test_db(schema: str) -> None:
    logger.info("Drop test DB schema %s" % schema)
    with sessionFactory() as session:
        q = "SELECT schema_name " "FROM information_schema.schemata " f"WHERE schema_name = '{schema}'"
        rows: CursorResult = session.execute(text(q))
        if rows.rowcount:
            session.execute(text(f"DROP SCHEMA {schema} CASCADE"))
            session.commit()


async def drop_amq() -> None:
    logger.info("Drop AMQP queues")
    loop = asyncio.get_running_loop()
    cnx = Connection(AMQP_URL, loop=loop)

    async with cnx:
        channel = await cnx.channel()
        await channel.queue_declare(settings.AMQP_TASKS_TOPIC, durable=True)
        await channel.queue_declare(settings.AMQP_REPORTS_TOPIC, durable=True)

        await channel.queue_delete(settings.AMQP_TASKS_TOPIC)
        await channel.queue_delete(settings.AMQP_REPORTS_TOPIC)


_accessTokenAdminStorage: List[str] = []


@pytest.fixture
def access_token_admin_storage() -> List[str]:
    if not _accessTokenAdminStorage:
        logger.info("Create test superuser " + ADMIN_LOGIN)
        pswHashed = asyncio.run(get_password_hash(ADMIN_PSW))

        q = "INSERT INTO fastocr_test.user (name, password, superuser) VALUES (:admin, :psw, :su)"
        with sessionFactory() as session:
            session.execute(text(q), {"admin": "admin", "psw": pswHashed, "su": True})
            session.commit()

    return _accessTokenAdminStorage


@pytest.fixture
def access_token_admin(access_token_admin_storage: List) -> str:
    return access_token_admin_storage[0]


@pytest.fixture(scope="session", autouse=True)
def setup() -> Iterator[None]:
    asyncio.run(drop_amq())
    drop_test_db(settings.POSTGRES_SCHEMA)
    yield
    drop_test_db(settings.POSTGRES_SCHEMA)
    asyncio.run(drop_amq())


@pytest.fixture(scope="session")
def client() -> Generator[TestClient, Any, None]:
    with TestClient(app) as _client:
        yield _client
    app.dependency_overrides = {}
    sync_engine.dispose()


@pytest.fixture
def db() -> Generator[Session, Any, None]:
    with sessionFactory() as session:
        session.execute(text("SET search_path TO '%s'" % settings.POSTGRES_SCHEMA))

        try:
            yield session
        except Exception as e:
            print(e)
        finally:
            session.close()


@pytest.fixture
def amqp_connection() -> AsyncGenerator[Connection, Any]:
    async def amqp_connection_async() -> AsyncGenerator[Connection, Any]:
        loop = asyncio.get_running_loop()
        connection = Connection(AMQP_URL, loop=loop)
        async with connection:
            yield connection

    return amqp_connection_async()
