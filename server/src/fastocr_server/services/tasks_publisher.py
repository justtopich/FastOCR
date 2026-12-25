import logging

import aiormq
import orjson
from aiormq.abc import AbstractConnection

from ..core.config import settings
from ..models.task import Task

AMQP_SERVER = f"{settings.AMQP_HOST}:{settings.AMQP_PORT}"
AMQP_URL = f"amqp://{settings.AMQP_USER}:{settings.AMQP_PSW}@{AMQP_SERVER}/"
logger = logging.getLogger("")


class TaskPublisher:
    connection: AbstractConnection
    channel: aiormq.Channel

    async def connect(self) -> None:
        logger.info("Connecting to tasks queue %s" % settings.AMQP_TASKS_TOPIC)
        self.connection = await aiormq.connect(AMQP_URL)
        self.channel = await self.connection.channel()
        await self.channel.queue_declare(settings.AMQP_TASKS_TOPIC, durable=True)
        logger.debug("Connected to tasks queue")
        logging.getLogger("aiormq.connection").setLevel("CRITICAL")

    async def publish_task(self, task: Task) -> None:
        logger.info("Publish task %s" % task.token.token)
        msg = task.to_dict()
        msg["token"] = task.token.token

        await self.channel.basic_publish(
            orjson.dumps(msg, default=lambda x: f"{x}"), routing_key=settings.AMQP_TASKS_TOPIC
        )
        logger.debug("Send message %s" % msg)

    async def close(self) -> None:
        logger.info("Close tasks queue")
        if self.connection:
            await self.connection.close()
        logger.info("Closed tasks queue")
