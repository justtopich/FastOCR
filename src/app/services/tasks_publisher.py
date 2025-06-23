import uuid

import aiormq
import orjson
from aio_pika.abc import AbstractConnection
from loguru import logger

from ..core.config import settings
from ..models.task import Task

MQ_SERVER = f"{settings.API_HOST}:{settings.MQ_PORT}"
MQ_URL = f"amqp://{settings.MQ_USER}:{settings.MQ_PSW}@{MQ_SERVER}/"


class TaskPublisher:
    connection: AbstractConnection
    channel: aiormq.Channel

    async def connect(self) -> None:
        logger.info("Connecting to queue broker %s" % MQ_SERVER)

        self.connection = await aiormq.connect("amqp://guest:guest@localhost/")
        self.channel = await self.connection.channel()

        logger.debug("Declare tasks topic %s" % settings.MQ_TASKS_TOPIC)
        _ = await self.channel.queue_declare(settings.MQ_TASKS_TOPIC)

        logger.debug("Declare reports topic %s" % settings.MQ_REPORTS_TOPIC)
        _ = await self.channel.queue_declare(settings.MQ_REPORTS_TOPIC)

        logger.info("TaskPublisher ready")

    async def publish_task(self, task: Task, token: uuid.UUID) -> None:
        logger.info("Publish task %s" % task.id)
        msg = task.to_dict()
        msg["token"] = token

        consume_ok = await self.channel.basic_publish(
            orjson.dumps(msg, default=lambda x: f"{x}"), routing_key=settings.MQ_TASKS_TOPIC
        )
        print(consume_ok)

    async def close(self) -> None:
        logger.info("Close connections")
        if self.connection:
            await self.connection.close()
