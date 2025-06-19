import datetime as dtime
import os
from typing import Final

from pydantic_settings import BaseSettings
from starlette.config import Config

thisDir = os.path.dirname(os.path.realpath(__file__))
evnPath = os.path.join(thisDir, "..", "..", "..", ".env")
config = Config(evnPath)

UPTIME: Final = dtime.datetime.now()


class AppSettings(BaseSettings):
    APP_NAME: str = config("APP_NAME")
    APP_VERSION: str = config("APP_VERSION")


class PostgresSettings(BaseSettings):
    POSTGRES_USER: str = config("POSTGRES_USER", default="postgres")
    POSTGRES_PASSWORD: str = config("POSTGRES_PASSWORD")
    POSTGRES_SERVER: str = config("POSTGRES_SERVER")
    POSTGRES_PORT: int = config("POSTGRES_PORT", default=5432)
    POSTGRES_DB: str = config("POSTGRES_DB", default="postgres")
    POSTGRES_SCHEMA: str = config("POSTGRES_SCHEMA", default="public")
    POSTGRES_SYNC_PREFIX: str = config("POSTGRES_SYNC_PREFIX", default="postgresql://")
    POSTGRES_ASYNC_PREFIX: str = config("POSTGRES_ASYNC_PREFIX", default="postgresql+asyncpg://")
    POSTGRES_URI: str = f"{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_SERVER}:{POSTGRES_PORT}/{POSTGRES_DB}"
    POSTGRES_URL: str | None = config("POSTGRES_URL", default=None)
    POSTGRES_LOG_ECHO: bool = config("POSTGRES_LOG_ECHO", default=False)


class RabbitMqSettings(BaseSettings):
    MQ_SERVER: str = config("MQ_SERVER", default="localhost")
    MQ_PORT: int = config("MQ_PORT", default=15672)
    MQ_TASK_TOPIC: str = config("MQ_TASK_TOPIC", default="tasks")
    MQ_REPORT_TOPIC: str = config("MQ_REPORT_TOPIC", default="reports")
    MQ_NAME_PREFIX: str = config("MQ_NAME_PREFIX", default="worker")
    MQ_THREADS: int = config("MQ_PORT", default=2)


class ApiSettings(BaseSettings):
    API_HOST: str = config("API_HOST", default="0.0.0.0")
    API_PORT: int = config("API_PORT", default=1752)
    API_CORS: str = config("API_CORS", default="*")


class Settings(AppSettings, ApiSettings, PostgresSettings, RabbitMqSettings):
    pass


settings = Settings()
