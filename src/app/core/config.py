import datetime as dtime
import logging
import os
from typing import Final

from pydantic import field_validator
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
    MQ_USER: str = config("MQ_USER", default="guest")
    MQ_PSW: str = config("MQ_PSW", default="guest")
    MQ_TASKS_TOPIC: str = config("MQ_TASKS_TOPIC", default="tasks")
    MQ_REPORTS_TOPIC: str = config("MQ_REPORTS_TOPIC", default="reports")
    MQ_NAME_PREFIX: str = config("MQ_NAME_PREFIX", default="worker")
    MQ_THREADS: int = config("MQ_PORT", default=2)


class ApiSettings(BaseSettings):
    API_HOST: str = config("API_HOST", default="0.0.0.0")
    API_PORT: int = config("API_PORT", default=1752)
    API_CORS: str = config("API_CORS", default="*")


class LoggerSettings(BaseSettings):
    LOG_ENABLE: bool = config("LOG_ENABLE", default=True)
    LOG_LEVEL: str = config("LOG_LEVEL", default="info")
    LOG_MAX_SIZE: str = config("LOG_MAX_SIZE", default="100 MB")
    LOG_MAX_FILES: int = config("LOG_MAX_FILES", default=10)
    LOG_OLD_ACTION: str = config("LOG_OLD_ACTION", default="compress")

    @field_validator("LOG_LEVEL", mode="before")
    @classmethod
    def decode_log_level(cls, val: str) -> str:
        val = val.upper()
        if not isinstance(logging.getLevelName(val), int):
            raise ValueError("wrong LOG_LEVEL settings")
        return val

    @field_validator("LOG_OLD_ACTION", mode="before")
    @classmethod
    def decode_log_old_action(cls, val: str) -> str:
        val = val.lower()
        assert val in ("compress", "delete"), ValueError("wrong LOG_OLD_ACTION settings")
        return val


class Settings(AppSettings, ApiSettings, PostgresSettings, RabbitMqSettings, LoggerSettings):
    pass


settings = Settings()
