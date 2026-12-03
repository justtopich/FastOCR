import asyncio
import logging
import traceback
from typing import Any, Dict

import aiormq
import orjson
from aiormq.abc import AbstractConnection, DeliveredMessage

from ..conf import settings
from ..models import Task

logger = logging.getLogger("")
AMQP_SERVER = f"{settings.AMQP_HOST}:{settings.AMQP_PORT}"
AMQP_URL = f"amqp://{settings.AMQP_USER}:{settings.AMQP_PSW}@{AMQP_SERVER}/"


class SlotPool:
    def __init__(self, size: int) -> None:
        self.q: asyncio.Queue[int] = asyncio.Queue(size)

    async def release_slot(self) -> None:
        await self.q.put(1)

    async def get_slot(self) -> int:
        slot = await self.q.get()
        self.q.task_done()
        return slot

    def get_slot_nowait(self) -> int:
        slot = self.q.get_nowait()
        self.q.task_done()
        return slot


class Consumer:
    _connection: AbstractConnection
    _channel: aiormq.Channel

    def __init__(self, tasksQueue: asyncio.Queue[Task]):
        self.tasksQueue = tasksQueue
        self._lock: asyncio.Lock = asyncio.Lock()
        self._pool = SlotPool(settings.WORKER_COUNT)
        self._tasks: set[asyncio.Task] = set()
        self._stop = False

    async def release_slot(self) -> None:
        await self._pool.release_slot()

    async def _on_message(self, message: DeliveredMessage) -> None:
        """
        {
            "id": 465,
            "lang": "ru",
            "token": "4793d8fa-fc27-4ca0-82e2-7a48536ab0d9",  # gitleaks:allow
            "outFormat": "txt",
            "outPath": "out",
            "fileIn": "test.pdf",
            "saveIn": true,
            "saveOut": true
        }
        :param message:
        :return:
        """
        if self._stop:
            await asyncio.sleep(1)
            return

        onTask = asyncio.current_task()
        if onTask:
            self._tasks.add(onTask)

        try:
            fields: Dict[str, Any] = orjson.loads(message.body)
            task = Task(**fields)
        except Exception as e:
            logger.error("Invalid task %s" % e)
            logger.debug(traceback.format_exc())
            self._tasks.discard(onTask)

            await message.channel.basic_nack(message.delivery.delivery_tag, requeue=True)
            await asyncio.sleep(5)
            return

        logger.info(f"Received message {task}")
        try:
            self.tasksQueue.put_nowait(task)
        except asyncio.QueueFull:
            logger.warning("Reject task: No slots")
            self._tasks.discard(onTask)
            await message.channel.basic_nack(message.delivery.delivery_tag, requeue=True)
            await asyncio.sleep(5)
            return

        await self._pool.get_slot()
        await message.channel.basic_ack(message.delivery.delivery_tag)
        self._tasks.discard(onTask)

    async def connect(self) -> None:
        logger.info("Connecting to tasks queue %s" % settings.AMQP_TASKS_TOPIC)

        self._connection = await aiormq.connect(AMQP_URL)
        self._channel = await self._connection.channel()
        await self._channel.basic_qos(prefetch_count=settings.WORKER_COUNT)

        logger.debug("Declare tasks topic %s" % settings.AMQP_TASKS_TOPIC)
        declare = await self._channel.queue_declare(
            settings.AMQP_TASKS_TOPIC, durable=True, arguments={"x-single-active-consumer": True}
        )

        await self._channel.basic_consume(declare.queue, self._on_message, no_ack=False)
        logger.debug("Connected to tasks queue")

    async def close(self) -> None:
        self._stop = True

        if self._tasks:
            logger.info("Waiting for tasks to complete before close connection")
            done, pending = await asyncio.wait(self._tasks, timeout=60 * 1000)
            if pending:
                print(f"{len(pending)} handlers did not finish in time")

        await self._connection.close()
        logger.info("Consumer closed")
