from datetime import timedelta

from celery import Celery

from ..core.config import settings
from .tasks_cleaner import TasksCleaner

CELERY_BROKER_URL = (
    f"amqp://{settings.CELERY_AMQP_USER}:{settings.CELERY_AMQP_PSW}"
    f"@{settings.CELERY_AMQP_HOST}:{settings.CELERY_AMQP_PORT}//"
)

celeryApp = Celery(
    "worker",
    broker=CELERY_BROKER_URL,
    # backend='rpc://'
)

celeryApp.conf.update(timezone="Europe/Moscow", enable_utc=True, worker_hijack_root_logger=False)

celeryApp.conf.beat_schedule = {
    "test": {
        "task": "TasksCleaner",
        "schedule": timedelta(seconds=5),
    },
}

celeryApp.register_task(TasksCleaner())
