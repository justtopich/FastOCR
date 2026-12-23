import asyncio
import logging
import os
import time
import uuid
from multiprocessing import Process
from multiprocessing import Queue as mQueue
from pathlib import Path
from threading import Thread
from typing import Any, Generator, Tuple

import pypdfium2 as pdfium
from PIL import Image, ImageSequence

from ..conf import settings
from ..models import StatusCodeEnum, Task, TaskReport
from ..services import Consumer, Reporter

logger = logging.getLogger("handler")


class Converter:
    def __init__(
        self,
        name: int,
        reporter: Reporter,
        tasks: asyncio.Queue[Task],
        results: asyncio.Queue[Task],
        consumer: Consumer,
    ) -> None:
        self.name = name
        self.tasks = tasks
        self.results = results
        self.renderIn: mQueue[Tuple[uuid.UUID, str, str]] = mQueue()
        self.renderOut: mQueue[None | Tuple[int, str | None, str | None]] = mQueue()
        self.renderProcess = Process(target=self._render)
        self.renderProcess.start()

        self.renderResults: asyncio.Queue[None | Tuple[int, str | None, str | None]] = asyncio.Queue()
        self.renderReader = Thread(
            target=self._render_reader,
            args=(name, asyncio.get_event_loop()),
        )
        self.renderReader.start()

        logger.info(f"start convert handler {name}")
        self.handlerCoro = asyncio.create_task(self.run(reporter, consumer))

    def _render_reader(self, name: int, mainLoop: asyncio.AbstractEventLoop) -> None:
        """
        read multiprocessing queue without blocking

        :param name: number
        :param mainLoop: loop from main thread
        :return:
        """
        while True:
            result = self.renderOut.get()
            if result == "--stop--":
                logger.debug(f"stopped render reader {name}")
                break
            asyncio.run_coroutine_threadsafe(self.renderResults.put(result), mainLoop)

    async def _process_task(self, task: Task, reporter: Reporter, consumer: Consumer) -> None:
        start = time.time()
        error: str = ""

        logger.info(f"[{task.token}]: start")
        self.renderIn.put((task.token, f"{settings.INPUT_PATH}{task.fileIn}", f"{settings.OUTPUT_PATH}{task.token}/"))

        taskReport = TaskReport(
            taskId=task.id,
            token=task.token,
            statusCode=StatusCodeEnum.INWORK,
            statusDesc="Converter: processing",
            workerName=settings.AMQP_CONSUMER_TAG,
        )

        try:
            await reporter.publish_report(taskReport)
        except Exception as e:
            logger.error(f"[{task.token}]: Failed to publish report: {e}")

        while True:
            result = await self.renderResults.get()
            if result:
                if result[-1] is not None:
                    error = result[-1]
                else:
                    print("task.parts", task.parts)
                    task.parts += 1
            else:
                await consumer.release_slot()

                if error:
                    logger.error(f"[{task.token}]: {error}. Time (s)={round(time.time() - start, 2)}")
                    taskReport.statusCode = StatusCodeEnum.ERROR
                    taskReport.statusDesc = f"convert file: {error}"
                else:
                    logger.debug(
                        f"[{task.token}]: done. Parts: {task.parts}. Time(s): {round(time.time() - start, 2)}"
                    )
                    taskReport.statusDesc = "OCR: queued"
                    await self.results.put(task)

                try:
                    await reporter.publish_report(taskReport)
                except Exception as e:
                    logger.error(f"[{task.token}]: Failed to publish report: {e}")

                break

            self.renderResults.task_done()

    async def run(self, reporter: Reporter, consumer: Consumer) -> None:
        while True:
            task = await self.tasks.get()

            if task == "--stop--":
                self.renderIn.put(task)
                self.tasks.task_done()
                break
            else:
                await self._process_task(task, reporter, consumer)
                self.tasks.task_done()
        logger.info(f"stopped converter {self.name}")

    @staticmethod
    def convert_pdf(fileIn: Path, outPath: Path) -> Generator[Path, Any, None]:
        assert fileIn.is_file(), f"File not found: {fileIn}"
        assert outPath.is_dir(), f"Output path not found: {outPath}"

        pdf = pdfium.PdfDocument(fileIn)
        maxPages = len(pdf)
        num = 0

        while num < maxPages:
            try:
                page = pdf.get_page(num)
                pil_image = page.render(
                    scale=2,  # 300dpi
                    rotation=0,
                    crop=(0, 0, 0, 0),
                    fill_color=(255, 255, 255, 255),
                    draw_annots=True,
                    grayscale=False,
                    optimize_mode=None,
                ).to_pil()

                result = outPath / f"{num + 1}.png"
                pil_image.save(result)
                yield result
                num += 1
            except KeyboardInterrupt:
                pass
            except Exception as e:
                pdf.close()
                raise e
        pdf.close()

    @staticmethod
    def convert_image(fileIn: Path, outPath: Path) -> Generator[Path, Any, None]:
        with Image.open(fileIn) as img:
            if hasattr(img, "seek"):
                for part, frame in enumerate(ImageSequence.Iterator(img)):
                    result = outPath / f"{part + 1}.png"
                    frame.save(result, format="PNG")
                    yield result
            else:
                result = outPath / "1.png"
                img.save(result)
                yield result

    def _render(self) -> None:  # noqa: C901
        """
        Converting different incoming files to3 compatible format

        :param name: worker/thread number
        :param renderIn: input files queue as [UUID, input file, output path]
        :param renderOut: results queue as [part, output file, error]
        :return:
        """

        # s = signal.signal(signal.SIGINT, signal.SIG_IGN)
        logger.info(f"start convert proc {self.name}")

        while True:
            try:
                task = self.renderIn.get()
            except (InterruptedError, KeyboardInterrupt):
                continue

            if task == "--stop--":
                logger.info(f"stopped convert proc {self.name}")
                self.renderOut.put(task)  # type: ignore[arg-type]
                break

            # token = task[0]
            fileIn = Path(task[1])
            outPath = Path(task[2])

            try:
                os.mkdir(outPath)
            except FileExistsError:
                pass
            except Exception as e:
                self.renderOut.put((0, None, "%s: %s" % (e.__class__.__name__, e)))
                continue

            if fileIn.name.lower().endswith("pdf"):
                func = self.convert_pdf
            else:
                func = self.convert_image

            part = 0
            try:
                for part, result in enumerate(func(fileIn, outPath), start=1):
                    self.renderOut.put((part, str(result), None))
            except Exception as e:
                self.renderOut.put((part, None, "%s: %s" % (e.__class__.__name__, e)))

            self.renderOut.put(None)
