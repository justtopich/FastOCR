import socket

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../../../.env", extra="ignore")

    AMQP_HOST: str = "localhost"
    AMQP_PORT: int = 5672
    AMQP_USER: str = "guest"
    AMQP_PSW: str = "guest"
    AMQP_CONVERT_TOPIC: str = "convert"
    AMQP_REPORTS_TOPIC: str = "reports"
    AMQP_OCR_TOPIC: str = "ocr"
    INPUT_PATH: str = "./file/"
    OUTPUT_PATH: str = "./image/"
    TEMP_PATH: str = "./temp/"
    WORKER_COUNT: int = 2
    AMQP_CONSUMER_TAG: str = socket.gethostname()

    @field_validator("WORKER_COUNT", mode="after")
    @classmethod
    def worker_count_validator(cls, val: int) -> int:
        return max(1, val)

    @property
    def amqp_url(self) -> str:
        return f"amqp://{self.AMQP_USER}:{self.AMQP_PSW}@{self.AMQP_HOST}:{self.AMQP_PORT}/"

    @property
    def ocr_queue(self) -> str:
        return self.AMQP_OCR_TOPIC

    @property
    def convert_queue(self) -> str:
        return self.AMQP_CONVERT_TOPIC

    @property
    def results_queue(self) -> str:
        return self.AMQP_REPORTS_TOPIC


settings = WorkerSettings()
