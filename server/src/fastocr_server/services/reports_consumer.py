import logging
from typing import Dict

import aiormq
import orjson
from aiormq.abc import AbstractConnection, DeliveredMessage

from ..core.config import settings
from ..models.status_code import StatusCodeEnum
from ..schemas.task_report import TaskReport
from ..services.task_service import TaskService
from ..services.tasks_publisher import AMQP_URL
from ..utils.exceptions import ReportRejectError

logger = logging.getLogger("")


class ReportsConsumer:
    _connection: AbstractConnection
    _channel: aiormq.Channel
    taskService: TaskService

    async def _on_message(self, message: DeliveredMessage) -> None:
        """
        content_type: application/json
        {
        "taskId":3,
        "token":"791cae2e-b57b-4414-ad87-cf033a1e368c",
        "startAt": "2025-06-26T17:05:11.577401",
        "endAt": "2025-06-26T17:06:16",
        "statusCode": "ERROR",
        "statusDesc": "fail to save results",
        "workerName": "node1"
        }

        :param message:
        :return:
        """

        try:
            fields: Dict[str, str] = orjson.loads(message.body)
            fields["statusCode"] = getattr(StatusCodeEnum, fields["statusCode"])
            report = TaskReport(**fields)
        except Exception as e:
            logger.error("Invalid task report %s" % e)
            return

        logger.debug("New report %s" % fields)
        try:
            await self.taskService.update_task_status(report)
        except ReportRejectError as e:
            logger.error("Reject report %s: %s" % (report.token, e))
        except Exception as e:
            logger.error("Error with report %s: %s" % (report.token, e))

        # await message.channel.basic_ack(message.delivery.delivery_tag)

    async def _connect(self) -> None:
        logger.info("Connecting to reports queue %s" % settings.AMQP_REPORTS_TOPIC)

        self._connection = await aiormq.connect(AMQP_URL)
        self._channel = await self._connection.channel()

        logger.debug("Declare reports topic %s" % settings.AMQP_REPORTS_TOPIC)
        declare = await self._channel.queue_declare(settings.AMQP_REPORTS_TOPIC, durable=True)

        # TODO disable ack and redirect to DLX if failed
        await self._channel.basic_consume(declare.queue, self._on_message, no_ack=True)

    async def start(self, taskService: TaskService) -> None:
        self.taskService = taskService
        await self._connect()

    async def stop(self) -> None:
        logger.info("Close reports queue")
        await self._connection.close()
        logger.info("Closed reports queue")


reportsConsumer = ReportsConsumer()
