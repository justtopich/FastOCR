import asyncio
import logging
import os
import uuid
from multiprocessing import Queue
from typing import Tuple

# import easyocr
# import numpy as np
import torch

from ..services.exchange import Exchange
from ..settings import workerSettings

# from PIL import Image


logger = logging.getLogger("handler")


class HandlerOcr:
    def __init__(
        self, tasks: Queue[Tuple[uuid.UUID, str, str]], results: Queue[None | Tuple[int, str | None, str | None]]
    ):
        logger.debug("starting ocr handler")

        torch.set_num_interop_threads(workerSettings.CPU_THREADS)  # operation
        torch.set_num_threads(workerSettings.CPU_THREADS)  # operation parts
        logger.info(
            f"Inter-op tasks={torch.get_num_interop_threads()}, Intra-op task treads={torch.get_num_threads()}"
        )

        self.tasks = tasks
        self.results = results

    async def handler(self, name: int, exchange: Exchange) -> None:  # noqa: C901
        while True:
            async with exchange.get_ocr_task() as task:
                if task == "--stop--":
                    logger.debug(f"stopped ocr handler {name}")
                    break

                logger.info(f"ocr task={task.handlerTask.token}.{task.part}")
                try:
                    await asyncio.sleep(0.3)
                except Exception as e:
                    logger.error(f"convert {task.handlerTask.token}: {type(e).__name__}: {e}")
                    task.error = f"convert file: {e}"
                    task.handlerTask.error = task.error

                try:
                    os.remove(task.file)
                except Exception as e:
                    logger.error(f"delete file {task.file} %s", e)

                task.handlerTask.partsDone += 1
                if task.handlerTask.convertDone and task.handlerTask.partsDone == task.handlerTask.parts:
                    if task.handlerTask.error is None:
                        print("task done", task.handlerTask.token)
                    else:
                        print("task fail", task.handlerTask.token)

                    try:
                        os.rmdir(f"{workerSettings.TEMP_PATH}{task.handlerTask.token}")
                    except Exception as e:
                        logger.error("delete path %s", e)

                    if not task.handlerTask.saveIn:
                        try:
                            os.removedirs(task.file)
                        except Exception as e:
                            logger.error(f"delete file {task.file} %s" % e)
                        else:
                            logger.debug(f"delete file {task.file}")
