import datetime as dtime
import logging
import os
from typing import Final

from pydantic import field_validator
from pydantic_settings import BaseSettings
from starlette.config import Config

envFile = os.getenv("ENV_FILE", default=".env")
thisDir = os.path.dirname(os.path.realpath(__file__))
evnPath = os.path.join(thisDir, "..", "..", "..", envFile)
config = Config(evnPath)  # if not file, used environment

UPTIME: Final = dtime.datetime.now()
PID: Final = os.getpid()


class AppSettings(BaseSettings):
    APP_NAME: str = config("APP_NAME", default="fastocr")
    APP_VERSION: str = config("APP_VERSION")


class PostgresSettings(BaseSettings):
    POSTGRES_USER: str = config("POSTGRES_USER", default="postgres")
    POSTGRES_PASSWORD: str = config("POSTGRES_PASSWORD")
    POSTGRES_SERVER: str = config("POSTGRES_SERVER")
    POSTGRES_PORT: int = config("POSTGRES_PORT", default=5432)
    POSTGRES_DB: str = config("POSTGRES_DB", default="postgres")
    POSTGRES_SCHEMA: str = config("POSTGRES_SCHEMA", default="public")
    POSTGRES_SYNC_PREFIX: str = config("POSTGRES_SYNC_PREFIX", default="postgresql+psycopg2://")
    POSTGRES_ASYNC_PREFIX: str = config("POSTGRES_ASYNC_PREFIX", default="postgresql+asyncpg://")
    POSTGRES_URI: str = f"{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_SERVER}:{POSTGRES_PORT}/{POSTGRES_DB}"
    POSTGRES_URL: str | None = config("POSTGRES_URL", default=None)
    POSTGRES_LOG_ECHO: bool = config("POSTGRES_LOG_ECHO", default=False)


class RabbitMqSettings(BaseSettings):
    AMQP_HOST: str = config("AMQP_HOST", default="localhost")
    AMQP_PORT: int = config("AMQP_PORT", default=5672)
    AMQP_USER: str = config("AMQP_USER")
    AMQP_PSW: str = config("AMQP_PSW")
    AMQP_TASKS_TOPIC: str = config("AMQP_TASKS_TOPIC", default="convert")
    AMQP_REPORTS_TOPIC: str = config("AMQP_REPORTS_TOPIC", default="reports")
    AMQP_NAME_PREFIX: str = config("AMQP_NAME_PREFIX", default="worker")
    AMQP_THREADS: int = config("AMQP_THREADS", default=2)


class TaskSettings(BaseSettings):
    TASK_EXPIRE_H: int = config("TASK_EXPIRE_H")
    TASK_CLEAN_CRON: str = config("TASK_CLEAN_CRON")
    CELERY_AMQP_HOST: str = config("CELERY_AMQP_HOST")
    CELERY_AMQP_PORT: int = config("CELERY_AMQP_PORT", default=5432)
    CELERY_AMQP_USER: str = config("CELERY_AMQP_USER")
    CELERY_AMQP_PSW: str = config("CELERY_AMQP_PSW")
    # CELERY_TOPIC: str = config("CELERY_TOPIC", default="celery")

    @field_validator("TASK_EXPIRE_H", mode="after")
    @classmethod
    def task_expire_h_validator(cls, val: int) -> int:
        assert val == -1 or val > 0, ValueError("TASK_EXPIRE_H")
        return val


class ApiSettings(BaseSettings):
    API_HOST: str = config("API_HOST", default="0.0.0.0")
    API_PORT: int = config("API_PORT", default=1752)
    API_CORS: str = config("API_CORS", default="*")
    API_STATIC_PATH: str = config("API_STATIC_PATH", default="static")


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


ALLOWED_JWT_ALGORITHMS: Final[tuple[str, ...]] = ("HS256", "HS384", "HS512")


class SecuritySettings(BaseSettings):
    SECRET_KEY: str = config("SECRET_KEY")
    ALGORITHM: str = config("ALGORITHM", default="HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = config("ACCESS_TOKEN_EXPIRE_MINUTES", default=30)
    REFRESH_TOKEN_EXPIRE_DAYS: int = config("REFRESH_TOKEN_EXPIRE_DAYS", default=7)

    @field_validator("SECRET_KEY", mode="after")
    @classmethod
    def validate_secret_key(cls, val: str) -> str:
        if len(val.strip()) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters long")
        return val

    @field_validator("ALGORITHM", mode="before")
    @classmethod
    def validate_algorithm(cls, val: str) -> str:
        val = val.upper()
        if val not in ALLOWED_JWT_ALGORITHMS:
            raise ValueError(f"wrong ALGORITHM settings, allowed: {', '.join(ALLOWED_JWT_ALGORITHMS)}")
        return val

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES", "REFRESH_TOKEN_EXPIRE_DAYS", mode="after")
    @classmethod
    def validate_token_expire(cls, val: int) -> int:
        if val <= 0:
            raise ValueError("token expiration must be positive")
        return val


class Settings(
    AppSettings, ApiSettings, PostgresSettings, RabbitMqSettings, TaskSettings, LoggerSettings, SecuritySettings
): ...  # noqa: E701


settings = Settings()
