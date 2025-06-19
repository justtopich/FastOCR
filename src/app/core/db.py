from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.ext.asyncio.session import AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, MappedAsDataclass

from .config import settings

DATABASE_URI = settings.POSTGRES_URI
DATABASE_PREFIX = settings.POSTGRES_ASYNC_PREFIX
DATABASE_SCHEMA = settings.POSTGRES_SCHEMA
DATABASE_URL = f"{DATABASE_PREFIX}{DATABASE_URI}"


asyncEngine = create_async_engine(
    DATABASE_URL,
    echo=True,
    execution_options={"schema_translate_map": {None: DATABASE_SCHEMA}},
)


async def async_get_session() -> AsyncGenerator[AsyncSession, None]:
    factory: async_sessionmaker = async_sessionmaker(bind=asyncEngine, expire_on_commit=False)

    async with factory() as session:
        yield session


class Base(DeclarativeBase, MappedAsDataclass):
    pass
