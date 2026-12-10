import socket
from pathlib import Path
from typing import Tuple

from easyocr.config import all_lang_list
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(ENV_FILE, ".env"), extra="ignore")

    AMQP_HOST: str = "localhost"
    AMQP_PORT: int = 5672
    AMQP_USER: str = "guest"
    AMQP_PSW: str = "guest"
    AMQP_OCR_TOPIC: str = "ocr"
    AMQP_REPORTS_TOPIC: str = "reports"
    AMQP_CONSUMER_TAG: str = socket.gethostname()

    INPUT_PATH: str = "../../assets/renders/"
    OUTPUT_PATH: str = "../../assets/text/"
    TEMP_PATH: str = "./temp/"

    INTEROP_THREADS: int = 2
    CPU_THREADS: int = 1
    OCR_LANGUAGES: str = "en"
    OCR_GPU: bool = False

    @field_validator("CPU_THREADS", "INTEROP_THREADS", mode="after")
    @classmethod
    def min_one_validator(cls, val: int) -> int:
        return max(1, val)

    @field_validator("OCR_LANGUAGES", mode="after")
    @classmethod
    def ocr_languages_validator(cls, val: str) -> Tuple[str, ...]:
        langs = set(i.strip() for i in val.split(","))
        if len(langs) == 0:
            raise ValueError("OCR_LANGUAGES must contain at least one language code")

        badCodes = langs.difference(set(all_lang_list))
        if badCodes:
            raise ValueError(f"OCR_LANGUAGES contains invalid language codes: {', '.join(badCodes)}")

        return tuple(langs)

    @property
    def amqp_url(self) -> str:
        return f"amqp://{self.AMQP_USER}:{self.AMQP_PSW}@{self.AMQP_HOST}:{self.AMQP_PORT}/"

    @property
    def tasks_queue(self) -> str:
        return self.AMQP_OCR_TOPIC

    @property
    def results_queue(self) -> str:
        return self.AMQP_REPORTS_TOPIC


settings = WorkerSettings()
