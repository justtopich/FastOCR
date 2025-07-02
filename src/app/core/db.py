import logging
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio.session import AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass

from .config import settings

DATABASE_URI = settings.POSTGRES_URI
DATABASE_PREFIX = settings.POSTGRES_ASYNC_PREFIX
DATABASE_SCHEMA = settings.POSTGRES_SCHEMA
DATABASE_URL = f"{DATABASE_PREFIX}{DATABASE_URI}"
DATABASE_URL_LOG = (
    f"{settings.POSTGRES_SERVER}:{settings.POSTGRES_PORT}/" f"{settings.POSTGRES_DB}.{settings.POSTGRES_SCHEMA}"
)

logger = logging.getLogger("")


if "asyncEngine" not in locals():
    logger.info(f"Connecting to database ({DATABASE_URL_LOG})")

    asyncEngine = create_async_engine(
        DATABASE_URL,
        echo=settings.POSTGRES_LOG_ECHO,
        execution_options={"schema_translate_map": {None: DATABASE_SCHEMA}},
    )

    factory: async_sessionmaker = async_sessionmaker(bind=asyncEngine, expire_on_commit=False)

    async def async_get_session() -> AsyncGenerator[AsyncSession, None]:
        async with factory() as session:
            print("!#session open", session)
            yield session

        print("!#session close", session)

    class Base(DeclarativeBase, MappedAsDataclass):
        pass
