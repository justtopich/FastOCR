import logging
from contextlib import asynccontextmanager
from typing import AsyncContextManager, AsyncGenerator

from sqlalchemy import insert, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio.session import AsyncAttrs, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass
from sqlalchemy.sql.ddl import CreateSchema

from .config import settings

DATABASE_URI = settings.POSTGRES_URI
DATABASE_PREFIX = settings.POSTGRES_ASYNC_PREFIX
DATABASE_SCHEMA = settings.POSTGRES_SCHEMA
DATABASE_URL = f"{DATABASE_PREFIX}{DATABASE_URI}"
DATABASE_URL_LOG = (
    f"{settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/" f"{settings.POSTGRES_DB}.{settings.POSTGRES_SCHEMA}"
)

logger = logging.getLogger("")


class Base(DeclarativeBase, MappedAsDataclass, AsyncAttrs):
    pass


class DataBase:
    def __init__(self) -> None:
        self._asyncEngine = create_async_engine(
            DATABASE_URL,
            echo=settings.POSTGRES_LOG_ECHO,
            execution_options={"schema_translate_map": {None: DATABASE_SCHEMA}},
        )
        self._sessionFactory = async_sessionmaker(
            bind=self._asyncEngine, autocommit=False, autoflush=False, expire_on_commit=False
        )

    async def create_tables(self) -> None:
        from ..models.status_code import StatusCode, StatusCodeEnum

        session: AsyncSession
        async with self._asyncEngine.begin() as session:
            q = f"SELECT schema_name FROM information_schema.schemata WHERE schema_name = '{DATABASE_SCHEMA}'"
            exists = await session.execute(text(q))

            # TODO check why it's always True
            # if DATABASE_SCHEMA not in asyncEngine.dialect.get_schema_names():

            if exists.rowcount == 0:
                logger.info("Creating database schema")
                await session.execute(CreateSchema(DATABASE_SCHEMA, if_not_exists=True))
                await session.run_sync(Base.metadata.create_all)

                rows = [(code.value, code.name) for code in StatusCodeEnum]
                data = insert(StatusCode).values(rows)

                await session.execute(data)
                await session.commit()

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncContextManager[AsyncSession], None]:
        session = self._sessionFactory()

        try:
            yield session
        except Exception:
            logger.exception("Session rollback because of exception")
            await session.rollback()
            raise
        finally:
            await session.close()


dataBase = DataBase()
