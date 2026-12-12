import asyncio
import logging
import os
import signal
from types import FrameType
from typing import Literal

from fastocr_worker_ocr.conf import settings
from fastocr_worker_ocr.models import Task
from fastocr_worker_ocr.services import Consumer, Reporter
from fastocr_worker_ocr.workers import OCRWorker
from fastocr_worker_ocr.workers.ocr import STOP_SIGNAL

logging.basicConfig(level=logging.DEBUG)
logging.getLogger("aiormq").setLevel(logging.INFO)


class Main:
    def __init__(self) -> None:
        self.tasksQueue: asyncio.Queue[Task | Literal["--stop--"]] = asyncio.Queue(maxsize=settings.CPU_THREADS)
        self.reporter: Reporter = Reporter()
        self.consumer: Consumer = Consumer(self.tasksQueue)
        self.worker: OCRWorker = None
        self.__stop = False
        self.__exit = False

        asyncio.run(self._start())

    def shutdown(self, sig: int, frame: FrameType | None) -> None:
        logging.warning(f"Catch {signal.Signals(sig).name}. Shutdown application...")
        if not self.__stop:
            self.__stop = True
            loop = asyncio.get_running_loop()
            loop.call_soon_threadsafe(lambda: asyncio.create_task(self._shutdown()))

    async def _shutdown(self) -> None:
        await self.consumer.close()

        await self.tasksQueue.put(STOP_SIGNAL)
        await self.tasksQueue.join()
        logging.debug("closed queue tasks")

        self.worker.join()

        await self.reporter.close()
        self.__exit = True

    async def _start(self) -> None:
        signal.signal(signal.SIGTERM, self.shutdown)
        signal.signal(signal.SIGINT, self.shutdown)

        await self.reporter.connect()
        await self.consumer.connect()

        self.worker = OCRWorker(0, self.reporter, self.tasksQueue, self.consumer)
        while not self.__exit:
            await asyncio.sleep(1)


def main() -> None:
    if not os.path.exists(settings.TEMP_PATH):
        logging.info("create temp directory")
        os.makedirs(settings.TEMP_PATH, exist_ok=True)

    if not os.path.exists(settings.OUTPUT_PATH):
        logging.info("create results directory")
        os.makedirs(settings.OUTPUT_PATH, exist_ok=True)

    Main()


if __name__ == "__main__":
    main()
