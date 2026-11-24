import asyncio
import logging
import os
import time
import uuid
from multiprocessing import Process, Queue
from threading import Thread
from typing import Tuple

from ..models import HandlerSubTask, HandlerTask

# from ..services import exchange
from ..services.converter import convert_file
from ..services.exchange import Exchange
from ..settings import workerSettings

logger = logging.getLogger("handler")


class ConvertHandler:
    """
    ConvertHandler get convert task from exchange
    and call converter in separate process.
    One handler can process only single task.

    Attributes
    ----------
    name : str
        number of thred/handler

    """
    def __init__(self, name: int, exchange: Exchange):
        self.name = name
        self.exchange = exchange
        self.renderIn: Queue[Tuple[uuid.UUID, str, str]] = Queue()
        self.renderOut: Queue[None | Tuple[int, str | None, str | None]] = Queue()
        self.renderProcess = Process(
            target=convert_file,
            args=(
                name,
                self.renderIn,
                self.renderOut,
            ),
        )
        self.renderProcess.start()

        self.renderReaderQueue: asyncio.Queue[None | Tuple[int, str | None, str | None]] = asyncio.Queue()
        self.renderReader = Thread(target=self._render_reader, args=(asyncio.get_event_loop(),))
        self.renderReader.start()

        logger.info(f"start convert handler {name}")
        self.handlerCoro = asyncio.create_task(self.handler())

    def _render_reader(self, mainLoop: asyncio.AbstractEventLoop) -> None:
        """
        read multiprocessing queue without blocking

        :param mainLoop: loop from main thread
        :return:
        """
        while True:
            result = self.renderOut.get()
            # print('_render_reader', result)
            asyncio.run_coroutine_threadsafe(self.renderReaderQueue.put(result), mainLoop)
            if result == "--stop--":
                logger.debug("stopped render reader")
                break

    async def handler(self) -> None:
        while True:
            async with self.exchange.get_convert_task() as task:
                # print('handler', task)
                if task == "--stop--":
                    self.renderIn.put(task)
                else:
                    start = time.time()
                    logger.info(f"convert task={task.token}")
                    self.renderIn.put((task.token, task.fileIn, f"{workerSettings.TEMP_PATH}{task.token}/"))

                readResults = True
                while readResults:
                    result = await self.renderReaderQueue.get()
                    # print('renderReaderQueue', result)

                    if result == "--stop--":
                        self.renderReaderQueue.task_done()
                        logger.debug(f"stopped convert handler {self.name}")
                        return
                    elif result is None:
                        readResults = False
                        task.convertDone = True
                        logger.debug(f"convert done. task={task.token} time={round(time.time() - start, 2)}")

                        if not task.saveIn:
                            try:
                                os.remove(task.fileIn)
                            except Exception as e:
                                logger.error(f"delete file {task.fileIn} %s" % e)
                            else:
                                logger.debug(f"delete file {task.fileIn}")
                    else:
                        task: HandlerTask  # type: ignore
                        if result[-1] is not None:
                            logger.error(f"convert {task.token}: {result[-1]}")
                            task.error = f"convert file: {result[-1]}"
                        else:
                            subTask = HandlerSubTask(handlerTask=task, part=result[0], file=result[1])
                            task.parts += 1
                            task.subTasks.append(subTask)
                            await self.exchange.add_ocr_task(subTask)
                    self.renderReaderQueue.task_done()
