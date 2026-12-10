import asyncio
import logging
import traceback
from typing import Any, Dict, Literal

import aiormq
import orjson
from aiormq.abc import AbstractConnection, DeliveredMessage

from ..conf import settings
from ..models import Task

logger = logging.getLogger("")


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

    def __init__(self, tasksQueue: asyncio.Queue[Task | Literal["--stop--"]]) -> None:
        self.tasksQueue = tasksQueue
        self._lock: asyncio.Lock = asyncio.Lock()
        self._pool = SlotPool(settings.CPU_THREADS)
        self._tasks: set[asyncio.Task[Any]] = set()
        self._stop = False

    async def release_slot(self) -> None:
        await self._pool.release_slot()

    @staticmethod
    def _parse_task(body: bytes) -> Task | None:
        try:
            fields: Dict[str, Any] = orjson.loads(body)
            return Task(**fields)
        except Exception as e:
            logger.error("Invalid task %s" % e)
            logger.debug(traceback.format_exc())
            return None

    @staticmethod
    async def _ack(message: DeliveredMessage) -> None:
        if message.delivery.delivery_tag is not None:
            await message.channel.basic_ack(message.delivery.delivery_tag)

    @staticmethod
    async def _nack(message: DeliveredMessage, requeue: bool) -> None:
        if message.delivery.delivery_tag is not None:
            await message.channel.basic_nack(message.delivery.delivery_tag, requeue=requeue)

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
            "saveOut": true,
            "parts": 2
        }
        :param message:
        :return:
        """
        if self._stop:
            await asyncio.sleep(1)
            return

        onTask = asyncio.current_task()
        if onTask is not None:
            self._tasks.add(onTask)

        try:
            task = self._parse_task(message.body)
            if task is None:
                await self._nack(message, requeue=False)
                return

            logger.info(f"Received message {task}")
            try:
                self.tasksQueue.put_nowait(task)
            except asyncio.QueueFull:
                logger.warning("Reject task: No slots")
                await self._nack(message, requeue=True)
                await asyncio.sleep(5)
                return

            await self._pool.get_slot()
            await self._ack(message)
        finally:
            if onTask is not None:
                self._tasks.discard(onTask)

    async def connect(self) -> None:
        logger.info("Connecting to ocr queue %s" % settings.tasks_queue)

        self._connection = await aiormq.connect(settings.amqp_url)
        self._channel = await self._connection.channel()
        await self._channel.basic_qos(prefetch_count=1)

        logger.debug("Declare ocr topic %s" % settings.tasks_queue)
        declare = await self._channel.queue_declare(settings.tasks_queue, durable=True)

        if declare.queue is not None:
            await self._channel.basic_consume(declare.queue, self._on_message, no_ack=False)
        logger.debug("Connected to ocr queue")

    async def close(self) -> None:
        self._stop = True

        if self._tasks:
            logger.info("Waiting for tasks to complete before close connection")
            _, pending = await asyncio.wait(self._tasks, timeout=60)
            if pending:
                logger.warning(f"{len(pending)} handlers did not finish in time")

        if hasattr(self, "_connection") and self._connection:
            await self._connection.close()
        logger.info("Consumer closed")
