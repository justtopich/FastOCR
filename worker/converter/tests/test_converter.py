import asyncio
import ctypes
import tempfile
import uuid
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest
from PIL import Image
from pypdfium2 import PdfDocument, raw
from src.fastocr_worker_conv.conf import WorkerSettings, settings
from src.fastocr_worker_conv.models import Task
from src.fastocr_worker_conv.models.status_code import StatusCodeEnum
from src.fastocr_worker_conv.services import Reporter
from src.fastocr_worker_conv.workers.converter import Consumer, Converter


def _make_task(
    outPath: str = "",
    outFormat: str = "txt",
) -> Task:
    return Task(
        id=1,
        token=uuid.uuid4(),
        lang="ru",
        fileIn="sample.pdf",
        outPath=outPath,
        outFormat=outFormat,
        saveIn=True,
        saveOut=True,
        parts=0,
    )


def create_pdf(numPages: int = 1) -> PdfDocument:
    def add_text(text: str, x: int, y: int, size: int = 22, fontName: str = "Helvetica") -> None:
        """Insert a text object on the page at (x, y), origin = bottom-left."""

        font = raw.FPDFText_LoadStandardFont(pdf, fontName.encode())
        text_obj = raw.FPDFPageObj_CreateTextObj(pdf, font, size)

        # pdfium expects a UTF-16LE, null-terminated string
        buf = (text + "\0").encode("utf-16-le")
        wide = ctypes.cast(ctypes.create_string_buffer(buf), ctypes.POINTER(ctypes.c_ushort))
        raw.FPDFText_SetText(text_obj, wide)

        # Move the object to (x, y): matrix a b c d e f -> identity + translate
        raw.FPDFPageObj_Transform(text_obj, 1, 0, 0, 1, x, y)
        raw.FPDFPage_InsertObject(page, text_obj)

    pdf = PdfDocument.new()
    for i in range(numPages):
        page = pdf.new_page(500, 800)
        add_text(f"Page {i + 1}. Sample", 100, 600)
        raw.FPDFPage_GenerateContent(page)

    return pdf


def create_image(width: int = 100, height: int = 100) -> Image:
    img = Image.new(mode="RGB", size=(width, height), color="red")
    return img


def test_settings_defaults_and_env() -> None:
    cfg = WorkerSettings()
    assert cfg.ocr_queue == cfg.AMQP_OCR_TOPIC
    assert cfg.convert_queue == cfg.AMQP_CONVERT_TOPIC
    assert cfg.results_queue == cfg.AMQP_REPORTS_TOPIC
    assert cfg.WORKER_COUNT >= 1
    assert cfg.amqp_url == f"amqp://{cfg.AMQP_USER}:{cfg.AMQP_PSW}@{cfg.AMQP_HOST}:{cfg.AMQP_PORT}/"


def test_convert_pdf_yields_images() -> None:
    pdf = create_pdf(numPages=3)
    with tempfile.TemporaryDirectory(delete=True) as tmp:
        pdfPath = Path(f"{tmp}/sample.pdf")
        pdf.save(pdfPath)

        images = list(Converter.convert_pdf(pdfPath, Path(tmp)))
        assert len(images) == 3
        for i, img in enumerate(images):
            assert Path(img).is_file()
            assert Path(img).stat().st_size > 0
            assert Path(img).name == f"{i + 1}.png"


def test_convert_image() -> None:
    img: Image = create_image()
    with tempfile.TemporaryDirectory(delete=True) as tmp:
        imgPath = Path(f"{tmp}/sample.jpeg")
        img.save(imgPath)

        images = list(Converter.convert_image(imgPath, Path(tmp)))
        assert len(images) == 1
        for i, img in enumerate(images):
            assert Path(img).is_file()
            assert Path(img).stat().st_size > 0
            assert Path(img).stat().st_size != imgPath.stat().st_size
            assert Path(img).name == f"{i + 1}.png"


@pytest.mark.asyncio
async def test_process_task_fail(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "TEMP_PATH", str(tmp_path / "temp"))
    monkeypatch.setattr(settings, "OUTPUT_PATH", str(tmp_path / "out"))
    monkeypatch.setattr(settings, "AMQP_CONSUMER_TAG", "test_node")

    consumer = Consumer.__new__(Consumer)
    consumer.release_slot = AsyncMock()

    reports: asyncio.Queue = asyncio.Queue()
    reporter = Reporter.__new__(Reporter)
    reporter.publish_report = reports.put

    converter = Converter.__new__(Converter)
    converter.results = asyncio.Queue()
    converter.renderIn = MagicMock()
    converter.renderResults = asyncio.Queue()

    task = _make_task()
    gw = asyncio.create_task(converter._process_task(task, reporter, consumer))

    async with asyncio.timeout(5):
        report = await reports.get()
        reports.task_done()

    assert report.taskId == task.id
    assert report.token == task.token
    assert report.statusCode == StatusCodeEnum.INWORK
    assert report.statusDesc == "Converter: processing"
    assert report.workerName == settings.AMQP_CONSUMER_TAG

    error = "FileNotFoundError: Missing input file"
    await converter.renderResults.put((task.token, None, error))
    await converter.renderResults.put(None)

    async with asyncio.timeout(5):
        await gw

    consumer.release_slot.assert_awaited_once()
    async with asyncio.timeout(5):
        report = await reports.get()
        reports.task_done()

    assert report.taskId == task.id
    assert report.token == task.token
    assert report.statusCode == StatusCodeEnum.ERROR
    assert report.statusDesc == f"convert file: {error}"
    assert report.workerName == settings.AMQP_CONSUMER_TAG

    assert reports.empty()


@pytest.mark.asyncio
async def test_process_task_done(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "TEMP_PATH", str(tmp_path / "temp"))
    monkeypatch.setattr(settings, "OUTPUT_PATH", str(tmp_path / "out"))
    monkeypatch.setattr(settings, "AMQP_CONSUMER_TAG", "test_node")

    consumer = Consumer.__new__(Consumer)
    consumer.release_slot = AsyncMock()

    reports: asyncio.Queue = asyncio.Queue()
    reporter = Reporter.__new__(Reporter)
    reporter.publish_report = reports.put

    converter = Converter.__new__(Converter)
    converter.results = asyncio.Queue()
    converter.renderIn = MagicMock()
    converter.renderResults = asyncio.Queue()

    task = _make_task()
    gw = asyncio.create_task(converter._process_task(task, reporter, consumer))

    async with asyncio.timeout(5):
        report = await reports.get()
        reports.task_done()

    assert report.taskId == task.id
    assert report.token == task.token
    assert report.statusCode == StatusCodeEnum.INWORK
    assert report.statusDesc == "Converter: processing"
    assert report.workerName == settings.AMQP_CONSUMER_TAG

    for part in range(5):
        await converter.renderResults.put((part, f"{task.fileIn}_{part + 1}.png", None))
    await converter.renderResults.put(None)

    async with asyncio.timeout(5):
        await gw

    consumer.release_slot.assert_awaited_once()
    async with asyncio.timeout(5):
        report = await reports.get()
        reports.task_done()

    assert report.taskId == task.id
    assert report.token == task.token
    assert report.statusCode == StatusCodeEnum.INWORK
    assert report.statusDesc == "OCR: queued"
    assert report.workerName == settings.AMQP_CONSUMER_TAG

    assert reports.empty()

    result = await converter.results.get()
    converter.results.task_done()
    assert result == task
    assert result.parts == 5
    assert converter.results.empty()
