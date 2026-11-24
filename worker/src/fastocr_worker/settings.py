import socket
from typing import Optional

from pydantic import field_validator, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../../../.env", extra="ignore")

    AMQP_HOST: str = "localhost"
    AMQP_PORT: int = 5672
    AMQP_USER: str = "guest"
    AMQP_PASS: str = "guest"
    AMQP_TASKS_TOPIC: str = "tasks"
    AMQP_REPORTS_TOPIC: str = "reports"
    INPUT_PATH: str = "./input/"
    OUTPUT_PATH: str = "./input/"
    TEMP_PATH: str = "./temp/"
    CPU_THREADS: int = 2
    CONVERTER_THREADS: Optional[int] = None
    AMQP_CONSUMER_TAG: str = socket.gethostname()

    @field_validator("CPU_THREADS", mode="after")
    @classmethod
    def cpu_threads_validator(cls, val: int) -> int:
        return max(1, val)

    @field_validator("CONVERTER_THREADS", mode="after")
    @classmethod
    def converter_threads_validator(cls, val: int) -> int:
        return max(1, val)

    @property
    def amqp_url(self) -> str:
        return f"amqp://{self.AMQP_USER}:{self.AMQP_PASS}@{self.AMQP_HOST}:{self.AMQP_PORT}/"

    @property
    def tasks_queue(self) -> str:
        return self.AMQP_TASKS_TOPIC

    @property
    def results_queue(self) -> str:
        return self.AMQP_REPORTS_TOPIC


workerSettings = WorkerSettings()
