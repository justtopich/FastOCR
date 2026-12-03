import asyncio
import logging
import os
import signal
from types import FrameType

from fastocr_worker_conv.conf import settings
from fastocr_worker_conv.models import Task
from fastocr_worker_conv.services import Consumer, Reporter, TaskPublisher
from fastocr_worker_conv.workers import Converter

logging.basicConfig(level=logging.DEBUG)
logging.getLogger("aiormq").setLevel(logging.INFO)


class Main:
    def __init__(self) -> None:
        self.tasksQueue: asyncio.Queue[Task] = asyncio.Queue(maxsize=settings.WORKER_COUNT)
        self.resultsQueue: asyncio.Queue[Task] = asyncio.Queue()
        self.taskPublisher: TaskPublisher = TaskPublisher()
        self.reporter: Reporter = Reporter()
        self.consumer: Consumer = Consumer(self.tasksQueue)
        self.__stop = False
        self.__exit = False

        asyncio.run(self._start())

    def shutdown(self, sig: int, frame: FrameType) -> None:  # type: ignore
        logging.warning(f"handle {signal.Signals(sig).name}. Stop application...")
        if not self.__stop:
            self.__stop = True
            asyncio.create_task(self._shutdown())

    async def _shutdown(self) -> None:
        await self.consumer.close()

        for _ in range(settings.WORKER_COUNT):
            await self.tasksQueue.put("--stop--")
        await self.tasksQueue.join()
        logging.debug("closed queue tasks")

        await self.resultsQueue.put("--stop--")
        await self.resultsQueue.join()
        logging.debug("closed queue results")

        await self.reporter.close()
        await self.taskPublisher.close()
        self.__exit = True

    async def _start(self) -> None:
        signal.signal(signal.SIGTERM, self.shutdown)  # type: ignore[arg-type]
        signal.signal(signal.SIGINT, self.shutdown)  # type: ignore[arg-type]

        await self.taskPublisher.connect()
        await self.reporter.connect()
        await self.consumer.connect()

        for i in range(settings.WORKER_COUNT):
            Converter(i, self.reporter, self.tasksQueue, self.resultsQueue)

        while True:
            result = await self.resultsQueue.get()
            if result == "--stop--":
                self.resultsQueue.task_done()
                break
            else:
                await self.consumer.release_slot()
                await self.taskPublisher.publish_task(result)
                self.resultsQueue.task_done()

        while not self.__exit:
            await asyncio.sleep(1)


if __name__ == "__main__":
    if not os.path.exists(settings.TEMP_PATH):
        logging.info("create temp directory")
        os.mkdir(settings.TEMP_PATH)

    if not os.path.exists(settings.OUTPUT_PATH):
        logging.info("create results directory")
        os.mkdir(settings.OUTPUT_PATH)

    Main()
