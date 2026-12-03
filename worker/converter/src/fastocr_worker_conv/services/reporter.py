import logging

import aiormq
import orjson
from aiormq.abc import AbstractConnection

from ..conf import settings
from ..models import TaskReport

AMQP_SERVER = f"{settings.AMQP_HOST}:{settings.AMQP_PORT}"
AMQP_URL = f"amqp://{settings.AMQP_USER}:{settings.AMQP_PSW}@{AMQP_SERVER}/"
logger = logging.getLogger("")


class Reporter:
    _connection: AbstractConnection
    _channel: aiormq.Channel

    async def connect(self) -> None:
        logger.info("Connecting to reports queue %s" % settings.AMQP_REPORTS_TOPIC)

        self._connection = await aiormq.connect(AMQP_URL)
        self._channel = await self._connection.channel()

        logger.debug("Declare reports topic %s" % settings.AMQP_REPORTS_TOPIC)
        await self._channel.queue_declare(settings.AMQP_REPORTS_TOPIC, durable=True)

        logger.debug("Connected to reports queue")

    async def publish_report(self, report: TaskReport) -> None:
        logger.debug("Publish report %s" % report.token)
        msg = report.to_dict()
        # msg["token"] = report.token

        await self._channel.basic_publish(
            orjson.dumps(msg, default=lambda x: f"{x}"), routing_key=settings.AMQP_REPORTS_TOPIC
        )
        logger.debug("Send message %s" % msg)

    async def close(self) -> None:
        if self._connection:
            await self._connection.close()
        logger.info("Reporter closed")
