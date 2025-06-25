import logging
import uuid

import aiormq
import orjson
from aio_pika.abc import AbstractConnection

from ..core.config import settings
from ..models.task import Task

AMQP_SERVER = f"{settings.AMQP_HOST}:{settings.AMQP_PORT}"
AMQP_URL = f"amqp://{settings.AMQP_USER}:{settings.AMQP_PSW}@{AMQP_SERVER}/"
logger = logging.getLogger("")


class TaskPublisher:
    connection: AbstractConnection
    channel: aiormq.Channel

    async def connect(self) -> None:
        logger.info("Connecting to queue broker %s" % AMQP_SERVER)

        self.connection = await aiormq.connect(AMQP_URL)
        self.channel = await self.connection.channel()

        logger.debug("Declare tasks topic %s" % settings.AMQP_TASKS_TOPIC)
        _ = await self.channel.queue_declare(settings.AMQP_TASKS_TOPIC)

        logger.debug("Declare reports topic %s" % settings.AMQP_REPORTS_TOPIC)
        _ = await self.channel.queue_declare(settings.AMQP_REPORTS_TOPIC)

        logger.info("TaskPublisher ready")

    async def publish_task(self, task: Task, token: uuid.UUID) -> None:
        logger.info("Publish task %s" % task.id)
        msg = task.to_dict()
        msg["token"] = token

        consume_ok = await self.channel.basic_publish(
            orjson.dumps(msg, default=lambda x: f"{x}"), routing_key=settings.AMQP_TASKS_TOPIC
        )
        print("!#", consume_ok)

    async def close(self) -> None:
        logger.info("Close connections")
        if self.connection:
            await self.connection.close()
