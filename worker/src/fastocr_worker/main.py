import asyncio
import logging
import os
from uuid import uuid4

from fastocr_worker.models import HandlerTask
from fastocr_worker.services.exchange import Exchange
from fastocr_worker.settings import workerSettings
from fastocr_worker.workers import ConvertHandler

logging.basicConfig(level=logging.DEBUG)


async def amain() -> None:
    if not os.path.exists(workerSettings.TEMP_PATH):
        logging.info("create temp directory")
        os.mkdir(workerSettings.TEMP_PATH)

    convertCount = 1
    exchange = Exchange(convertCount)

    convertHandlers = [ConvertHandler(i, exchange) for i in range(convertCount)]  # noqa: F841
    # ocrHandlers = [asyncio.create_task(ocr_handler(i, exchange)) for i in range(1)]

    await asyncio.sleep(2)

    for i in range(1):
        handlerTask = HandlerTask(token=uuid4(), fileIn=f"{workerSettings.INPUT_PATH}test.pdf", saveIn=True)
        await exchange.add_convert_task(handlerTask)

    handlerTask = HandlerTask(token=uuid4(), fileIn=f"{workerSettings.INPUT_PATH}gost.gif", saveIn=True)
    await exchange.add_convert_task(handlerTask)

    await exchange.stop()

    # for i in convertHandlers:
    #     await i


def main() -> None:
    asyncio.run(amain())

    # worker = Worker()
    # asyncio.run(worker.run())


if __name__ == "__main__":
    main()
