import logging
import multiprocessing.queues as mqueues  # bug typing 99509
import os
import uuid
from typing import Any, Generator, Tuple

import pypdfium2 as pdfium
from PIL import Image, ImageSequence

logger = logging.getLogger("handler")


def convert_pdf(fileIn: str, outPath: str) -> Generator[str, Any, None]:
    pdf = pdfium.PdfDocument(fileIn)
    maxPages = len(pdf)

    try:
        for part in range(maxPages):
            page = pdf.get_page(part)
            pil_image = page.render(
                scale=2,  # 300dpi
                rotation=0,
                crop=(0, 0, 0, 0),
                fill_color=(255, 255, 255, 255),
                draw_annots=True,
                grayscale=False,
                optimize_mode=None,
            ).to_pil()
            result = f"{outPath}{part + 1}.png"
            pil_image.save(result)
            yield result
    finally:
        pdf.close()


def convert_image(fileIn: str, outPath: str) -> Generator[str, Any, None]:
    with Image.open(fileIn) as img:
        if hasattr(img, "seek"):
            for part, frame in enumerate(ImageSequence.Iterator(img)):
                result = f"{outPath}{part + 1}.png"
                frame.save(result, format="PNG")
                yield result
        else:
            result = f"{outPath}0.png"
            img.save(result)
            yield result


def convert_file(
    name: int,
    tasks: mqueues.Queue[Tuple[uuid.UUID, str, str]],
    results: mqueues.Queue[str | None | Tuple[int, str | None, str | None]],
) -> None:
    """
    Converting different incoming files to3 compatible format

    :param name: worker/thread number
    :param tasks: input files queue as [UUID, input file, output path]
    :param results: results queue as [part, output file, error]
    :return:
    """
    logger.info(f"start convert proc {name}")
    while True:
        task = tasks.get()
        # print('convert_pdf_sync', task)
        if task == "--stop--":
            logger.info(f"stop convert proc {name}")
            results.put(task)
            break

        # token = task[0]
        fileIn = task[1]
        outPath = task[2]

        try:
            os.mkdir(outPath)
        except FileExistsError:
            pass

        if os.path.basename(fileIn).lower().endswith("pdf"):
            func = convert_pdf
        else:
            func = convert_image

        part = 0
        try:
            for part, result in enumerate(func(fileIn, outPath), start=1):
                results.put((part, result, None))
        except Exception as e:
            results.put((part, None, "%s" % e))

        results.put(None)
