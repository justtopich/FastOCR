import logging

import aiormq
import orjson
from aiormq.abc import AbstractConnection

from ..conf import settings
from ..models import TaskReport

logger = logging.getLogger("")


class Reporter:
    _connection: AbstractConnection
    _channel: aiormq.Channel

    async def connect(self) -> None:
        logger.info("Connecting to reports queue %s" % settings.results_queue)

        self._connection = await aiormq.connect(settings.amqp_url)
        self._channel = await self._connection.channel()

        logger.debug("Declare reports topic %s" % settings.results_queue)
        await self._channel.queue_declare(settings.results_queue, durable=True)

        logger.debug("Connected to reports queue")

    async def publish_report(self, report: TaskReport) -> None:
        logger.debug("Publish report %s" % report.token)
        msg = report.to_dict()

        await self._channel.basic_publish(
            orjson.dumps(msg, default=lambda x: f"{x}"), routing_key=settings.results_queue
        )
        logger.debug("Send message %s" % msg)

    async def close(self) -> None:
        if hasattr(self, "_connection") and self._connection:
            await self._connection.close()
        logger.info("Reporter closed")
