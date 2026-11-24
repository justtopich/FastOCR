import asyncio
import logging
import os

import easyocr
import numpy as np
from PIL import Image
import torch
import aiofiles

from ..services.exchange import Exchange
from ..settings import workerSettings
from ..models.handler_task import HandlerTask


logger = logging.getLogger("handler")

torch.set_num_interop_threads(workerSettings.CPU_THREADS)  # tasks
torch.set_num_threads(1)  # task parts
logger.info(
    f"Inter-op tasks={torch.get_num_interop_threads()}, Intra-op task treads={torch.get_num_threads()}"
)

OCRreader = easyocr.Reader(["en", "ru"], gpu=False)


def ocr_file(fileIn: str, fileOut: str):
    # try:
    image = Image.open(fileIn)
    # except Exception as e:
    #     print(f'Fail to open pic {pic}: {e}')

    image.convert("RGB")
    result = OCRreader.readtext(np.array(image), workers=0)

    with open(fileOut, "w", encoding="UTF-8") as f:
        for bbox, text, conf in result:
            # print(f"{text} ({conf:.2%})")
            f.write(text + "\n")


async def combine_txt(task: HandlerTask):
    logger.debug(f'create out file {task.token}')

    async with aiofiles.open(f'{workerSettings.OUTPUT_PATH}{task.token}.out', 'wb') as out:
        for i in range(1, task.parts + 1):
            partTxt = f"{workerSettings.TEMP_PATH}{task.token}/{i}.txt"

            async with aiofiles.open(partTxt, 'rb') as part:
                await out.write(await part.read())
                await out.write('\n\n'.encode())

            os.remove(partTxt)


async def ocr_handler(exchange: Exchange) -> None:
    """
    Getting tasks from Exchange, call ocr service, clear tmp

    :param name:
    :param exchange:
    :return:
    """
    logger.debug(f"starting ocr handler")

    while True:
        async with exchange.get_ocr_task() as task:
            print(f'{task=}')

            if task == "--stop--":
                logger.debug(f"stopped ocr handler")
                break

            logger.info(f"ocr task={task.handlerTask.token}.{task.part}")
            try:
                await asyncio.to_thread(
                    ocr_file,
                    task.file,
                    f'{workerSettings.TEMP_PATH}{task.handlerTask.token}/{task.part}.txt'
                )
            except Exception as e:
                logger.error(f"ocr {task.handlerTask.token}: {type(e).__name__}: {e}")
                task.error = f"ocr file: {e}"
                task.handlerTask.error = task.error

            try:
                os.remove(task.file)
            except Exception as e:
                logger.error(f"delete file {task.file} %s", e)

            task.handlerTask.partsDone += 1
            if task.handlerTask.convertDone and task.handlerTask.partsDone == task.handlerTask.parts:
                if task.handlerTask.error is None:
                    try:
                        await combine_txt(task.handlerTask)
                    except Exception as e:
                        logger.error(f"join out file [{task.handlerTask.token}]: {e}")
                    else:
                        print("task done", task.handlerTask.token)
                else:
                    logger.error(f"task failed {task.handlerTask.token}")

                try:
                    os.rmdir(f"{workerSettings.TEMP_PATH}{task.handlerTask.token}")
                except Exception as e:
                    logger.error("delete dir %s", e)

                # if not task.handlerTask.saveIn:
                #     try:
                #         os.removedirs(task.file)
                #     except Exception as e:
                #         logger.error(f"delete file {task.file} %s" % e)
                #     else:
                #         logger.debug(f"delete file {task.file}")
