from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    AMQP_HOST: str = "localhost"
    AMQP_PORT: int = 5672
    AMQP_USER: str = "guest"
    AMQP_PASS: str = "guest"
    AMQP_TASKS_TOPIC: str = "tasks"
    AMQP_REPORTS_TOPIC: str = "reports"
    INPUT_PATH: str = "./fastocr/"
    OUTPUT_PATH: str = "./fastocr/"
    TEMP_PATH: str = "./fastocr/temp/"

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
