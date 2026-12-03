import logging

import aiormq
import orjson
from aio_pika.abc import AbstractConnection

from ..conf import settings
from ..models.task import Task

AMQP_SERVER = f"{settings.AMQP_HOST}:{settings.AMQP_PORT}"
AMQP_URL = f"amqp://{settings.AMQP_USER}:{settings.AMQP_PSW}@{AMQP_SERVER}/"
logger = logging.getLogger("")


class TaskPublisher:
    connection: AbstractConnection
    channel: aiormq.Channel

    async def connect(self) -> None:
        logger.info("Connecting to ocr queue %s" % settings.AMQP_OCR_TOPIC)
        self.connection = await aiormq.connect(AMQP_URL)
        self.channel = await self.connection.channel()
        await self.channel.queue_declare(settings.AMQP_OCR_TOPIC, durable=True)
        logger.debug("Connected to ocr queue")

    async def publish_task(self, taskOcr: Task) -> None:
        logger.info("Publish ocr task %s" % taskOcr.token)
        msg = taskOcr.to_dict()

        await self.channel.basic_publish(
            orjson.dumps(msg, default=lambda x: f"{x}"), routing_key=settings.AMQP_OCR_TOPIC
        )
        logger.debug("Send message %s" % msg)

    async def close(self) -> None:
        if self.connection:
            await self.connection.close()
        logger.info("Task publisher closed")
