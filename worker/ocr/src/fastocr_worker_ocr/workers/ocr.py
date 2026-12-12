import asyncio
import logging
import os
import shutil
import time
from datetime import UTC, datetime
from multiprocessing import Process
from multiprocessing import Queue as mQueue
from pathlib import Path
from threading import Thread
from typing import Any, List, Literal, Tuple

import aiofiles
import easyocr
import numpy as np
import torch
from PIL import Image

from ..conf import settings
from ..models import StatusCodeEnum, Task, TaskReport
from ..services import Consumer, Reporter

logger = logging.getLogger("handler")

STOP_SIGNAL: Literal["--stop--"] = "--stop--"
OcrInItem = Tuple[str, int] | Literal["--stop--"]
OcrOutItem = Tuple[int, str | None, str | None] | None | Literal["--stop--"]


def _run_ocr_task(
    reader: Any,
    token: str,
    parts: int,
    inputPath: str,
    tempPath: str,
    ocrOut: "mQueue[OcrOutItem]",
) -> None:
    """Run EasyOCR across all rendered PNG parts for a single task."""
    if parts < 1:
        ocrOut.put((0, None, f"Invalid parts count: {parts}"))
        return

    tempDir = Path(tempPath) / token
    os.makedirs(tempDir, exist_ok=True)

    part = 0
    try:
        for part in range(1, parts + 1):
            page = Path(inputPath) / token / f"{part}.png"
            if not page.is_file():
                raise FileNotFoundError(f"Missing part image: {page}")

            with Image.open(page) as f:
                img = f.convert("RGB")
                result = reader.readtext(np.array(img), workers=0)

            txt = tempDir / f"{part}.txt"
            with open(txt, "w", encoding="utf-8") as f:
                for _, text, _ in result:
                    f.write(f"{text} ")

            ocrOut.put((part, str(txt), None))
    except Exception as e:
        ocrOut.put((part, None, f"{e.__class__.__name__}: {e}"))


def _ocr_process(
    name: int,
    ocrIn: "mQueue[OcrInItem]",
    ocrOut: "mQueue[OcrOutItem]",
    languages: List[str],
    gpu: bool,
    interopThreads: int,
    cpuThreads: int,
    inputPath: str,
    tempPath: str,
) -> None:
    """Child process loop hosting a pre-initialized EasyOCR reader."""
    torch.set_num_interop_threads(interopThreads)
    torch.set_num_threads(cpuThreads)
    logger.info(
        f"Worker {name}: inter-op threads={torch.get_num_interop_threads()}, "
        f"intra-op threads={torch.get_num_threads()}"
    )

    reader = easyocr.Reader(languages, gpu=gpu)
    logger.info(f"start ocr proc {name}")

    while True:
        try:
            task_item = ocrIn.get()
        except (InterruptedError, KeyboardInterrupt):
            continue

        if task_item == STOP_SIGNAL:
            logger.info(f"stopped ocr proc {name}")
            ocrOut.put(STOP_SIGNAL)
            break

        token, parts = task_item
        _run_ocr_task(reader, token, parts, inputPath, tempPath, ocrOut)
        ocrOut.put(None)


class OCRWorker:
    """Async worker bridging RabbitMQ tasks to an EasyOCR child process."""

    def __init__(
        self,
        name: int,
        reporter: Reporter,
        tasks: asyncio.Queue[Task | Literal["--stop--"]],
        consumer: Consumer,
    ) -> None:
        self.name = name
        self.tasks = tasks
        self.ocrIn: "mQueue[OcrInItem]" = mQueue()
        self.ocrOut: "mQueue[OcrOutItem]" = mQueue()
        self.ocrProcess = Process(
            target=_ocr_process,
            args=(
                name,
                self.ocrIn,
                self.ocrOut,
                settings.OCR_LANGUAGES,
                settings.OCR_GPU,
                settings.INTEROP_THREADS,
                settings.CPU_THREADS,
                settings.INPUT_PATH,
                settings.TEMP_PATH,
            ),
        )
        self.ocrProcess.start()

        self.ocrResults: asyncio.Queue[Tuple[int, str | None, str | None] | None] = asyncio.Queue()
        self.ocrReader = Thread(
            target=self._ocr_reader,
            args=(name, asyncio.get_running_loop()),
        )
        self.ocrReader.start()

        logger.info(f"start ocr handler {name}")
        self.handlerCoro = asyncio.create_task(self.run(reporter, consumer))

    def _ocr_reader(self, name: int, mainLoop: asyncio.AbstractEventLoop) -> None:
        """Read multiprocessing queue without blocking the asyncio loop."""
        while True:
            result = self.ocrOut.get()
            if result == STOP_SIGNAL:
                logger.debug(f"stopped ocr reader {name}")
                break
            asyncio.run_coroutine_threadsafe(self.ocrResults.put(result), mainLoop)

    @staticmethod
    def _resolve_output_file(task: Task) -> Path:
        """Resolve `{OUTPUT_PATH}/{task.outPath}/{task.token}.{task.outFormat}` safely."""
        ext = task.outFormat.strip().lstrip(".") or "txt"
        if ext.lower() != "txt":
            raise ValueError(f"Unsupported outFormat: {task.outFormat}")

        baseOut = Path(settings.OUTPUT_PATH).resolve()
        subPath = task.outPath.strip().strip("/\\") if task.outPath else ""
        targetDir = (baseOut / subPath).resolve() if subPath else baseOut

        if not targetDir.is_relative_to(baseOut):
            raise ValueError(f"Invalid outPath escapes OUTPUT_PATH: {task.outPath}")

        return targetDir / f"{task.token}.{ext}"

    @staticmethod
    async def _combine_txt(task: Task, output_file: Path) -> None:
        """Combine per-part `.txt` files into a single staged file, then move to output_file."""
        tempDir = Path(settings.TEMP_PATH) / str(task.token)
        joinFile = tempDir / output_file.name

        try:
            async with aiofiles.open(joinFile, "wb") as out:
                for part in range(1, task.parts + 1):
                    partFile = tempDir / f"{part}.txt"
                    if not partFile.is_file():
                        raise FileNotFoundError(f"Missing part text file: {partFile}")

                    async with aiofiles.open(partFile, "rb") as part:
                        await out.write(await part.read())
                    await out.write(b"\n\n")

            os.makedirs(output_file.parent, exist_ok=True)
            shutil.move(str(joinFile), str(output_file))
        finally:
            shutil.rmtree(tempDir, ignore_errors=True)

    async def _collect_ocr_error(self) -> str:
        """Consume all part results for a task until sentinel None and return last error if any."""
        error = ""
        while True:
            result = await self.ocrResults.get()
            self.ocrResults.task_done()
            if result is None:
                return error
            if result[-1] is not None:
                error = result[-1]

    async def _publish_report(self, reporter: Reporter, report: TaskReport) -> None:
        try:
            await reporter.publish_report(report=report)
        except Exception as e:
            logger.error(f"[{report.token}]: Failed to publish report: {e}")

    async def _process_task(self, task: Task, reporter: Reporter, consumer: Consumer) -> None:
        start = time.time()
        logger.info(f"[{task.token}]: start")

        try:
            output = self._resolve_output_file(task)
        except Exception as e:
            error = str(e)
        else:
            self.ocrIn.put((str(task.token), task.parts))
            error = await self._collect_ocr_error()

        if not error:
            try:
                await self._combine_txt(task, output)
            except Exception as e:
                shutil.rmtree(Path(settings.TEMP_PATH) / str(task.token), ignore_errors=True)
                error = f"{e.__class__.__name__}: {e}"

        await consumer.release_slot()

        task_report = TaskReport(
            taskId=task.id,
            token=task.token,
            statusCode=StatusCodeEnum.ERROR if error else StatusCodeEnum.DONE,
            statusDesc=f"ocr file: {error}" if error else "OCR: done",
            endAt=datetime.now(UTC),
            workerName=settings.AMQP_CONSUMER_TAG,
        )

        if error:
            logger.error(f"[{task.token}]: {error}. Time(s)={round(time.time() - start, 2)}")
        else:
            logger.debug(f"[{task.token}]: done. Parts: {task.parts}. Time(s): {round(time.time() - start, 2)}")

        await self._publish_report(reporter, task_report)

    async def run(self, reporter: Reporter, consumer: Consumer) -> None:
        while True:
            task = await self.tasks.get()

            if task == STOP_SIGNAL:
                self.ocrIn.put(STOP_SIGNAL)
                self.tasks.task_done()
                break

            await self._process_task(task, reporter, consumer)
            self.tasks.task_done()

        logger.info(f"stopped ocr worker {self.name}")

    def join(self) -> None:
        self.ocrReader.join(timeout=10)
        self.ocrProcess.join(timeout=10)
