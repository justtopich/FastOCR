import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastocr_worker.models import HandlerSubTask, HandlerTask
from fastocr_worker.settings import workerSettings

loggerMain = logging.getLogger("main")
loggerHandler = logging.getLogger("handler")


# class HandlerLogAdapter(logging.LoggerAdapter):
#     def __init__(self, prefix: str, logger, extra=None):
#         super(HandlerLogAdapter, self).__init__(logger, extra)
#
#         self.logger = logger
#         self.extra = extra
#         self.prefix = prefix
#
#     def process(self, msg, kwargs):
#         return f"{self.prefix} {msg}", kwargs


class Exchange:
    """
    Manage queues with tasks and provides access to them.
    Use exchange to stop handlers and close queues in correct order.

    Exchange contain three queues: convert, ocr, results. For processing using concurrency threads that is limited by
    settings CPU_THREADS. Converter have extra thread limiter under the main because it usually needs less time for
    processing. OCR can take all slots, converter part of them (if not set different).

    Attributes
    ----------
    _slots : int
        limiter for threads tasks (convert and OCR both). Get from setting CPU_THREADS.
    _convertSlots: int
        limiter for convert tasks. Default is CPU_THREADS // 2
    _convertQueue: asyncio.Queue
        queue for converter tasks
    _ocrQueue: asyncio.Queue
        queue for OCR tasks
    _resultQueue: asyncio.Queue
        queue for results
    isClosed: bool
        exit flag
    """
    def __init__(self):
        self._slots = workerSettings.CPU_THREADS
        self._convertSlots = workerSettings.CONVERTER_THREADS
        self._convertQueue: asyncio.Queue[HandlerTask] = asyncio.Queue(maxsize=10)
        self._ocrQueue: asyncio.Queue[HandlerSubTask] = asyncio.Queue()
        self._resultQueue: asyncio.Queue[HandlerTask] = asyncio.Queue()
        self.isClosed = False
        loggerMain.info(f"threads set: all={self._slots}, converter={self._convertSlots}")

    # async def close(self):
    #     self.isClosed = True

    async def stop(self) -> None:
        # if not self.isClosed:
        #     raise Exception('exchange is not closed')

        self.isClosed = True
        loggerHandler.debug("stopping exchange")

        for _ in range(workerSettings.CONVERTER_THREADS):
            await self._convertQueue.put("--stop--")

        while True:
            # print(self._convertQueue)
            await asyncio.sleep(1)
            if self._convertQueue.qsize() == 0:
                break
        await self._convertQueue.join()

        loggerHandler.debug('stopping ocr')
        for _ in range(1):
            await self._ocrQueue.put('--stop--')

        await self._ocrQueue.join()

        # loggerHandler.debug('sending results')
        # while True:
        #     print(self._resultQueue)
        #     await asyncio.sleep(1)
        #     if self._resultQueue.qsize() == 0:
        #         break
        # await self._resultQueue.join()
        print("exchange stopped")

    @asynccontextmanager
    async def get_convert_task(self) -> AsyncGenerator[HandlerTask, None]:
        while self._convertSlots < 1:
            await asyncio.sleep(0.1)

        self._convertSlots -= 1

        while self._slots < 1:
            await asyncio.sleep(0.1)

        self._slots -= 1
        task = await self._convertQueue.get()

        try:
            yield task
        finally:
            self._slots += 1
            self._convertSlots += 1
            # print('_convertQueue.task_done()', f'slots={self._slots}, convslots={self._convertSlots}')
            self._convertQueue.task_done()

    @asynccontextmanager
    async def get_ocr_task(self) -> AsyncGenerator[HandlerSubTask, None]:
        while self._slots < 1:
            await asyncio.sleep(0.1)

        self._slots -= 1
        task = await self._ocrQueue.get()

        try:
            yield task
        finally:
            self._slots += 1
            print("_ocrQueue.task_done()", f"slots={self._slots}")
            self._ocrQueue.task_done()

    async def add_convert_task(self, task: HandlerTask) -> None:
        # print('add', task)
        if self.isClosed:
            raise PermissionError("exchange is closed")
        await self._convertQueue.put(task)

    async def add_ocr_task(self, task: HandlerSubTask) -> None:
        await self._ocrQueue.put(task)

    async def add_task_result(self, task: HandlerTask) -> None:
        await self._resultQueue.put(task)
