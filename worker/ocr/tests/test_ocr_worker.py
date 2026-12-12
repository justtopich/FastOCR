import asyncio
import uuid
from pathlib import Path
from queue import Queue
from typing import List
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastocr_worker_ocr.conf import WorkerSettings, settings
from fastocr_worker_ocr.models import StatusCodeEnum, Task, TaskReport
from fastocr_worker_ocr.workers.ocr import OCRWorker, _run_ocr_task
from PIL import Image


def _make_task(
    out_path: str = "",
    out_format: str = "txt",
    parts: int = 2,
) -> Task:
    return Task(
        id=1,
        token=uuid.uuid4(),
        lang="ru",
        fileIn="sample.pdf",
        outPath=out_path,
        outFormat=out_format,
        saveIn=True,
        saveOut=True,
        parts=parts,
    )


def test_settings_defaults_and_env() -> None:
    cfg = WorkerSettings()
    assert cfg.tasks_queue == cfg.AMQP_OCR_TOPIC
    assert cfg.results_queue == cfg.AMQP_REPORTS_TOPIC
    assert cfg.INTEROP_THREADS >= 1
    assert cfg.CPU_THREADS >= 1
    assert cfg.OCR_LANGUAGES == ("en",)


def test_resolve_output_file_empty_and_nested_outpath(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "OUTPUT_PATH", str(tmp_path))

    task_root = _make_task(out_path="", out_format="txt")
    assert OCRWorker._resolve_output_file(task_root) == tmp_path.resolve() / f"{task_root.token}.txt"

    task_sub = _make_task(out_path="/nested/dir/", out_format="txt")
    assert OCRWorker._resolve_output_file(task_sub) == tmp_path.resolve() / "nested" / "dir" / f"{task_sub.token}.txt"


def test_resolve_output_file_rejects_traversal_and_bad_format(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "OUTPUT_PATH", str(tmp_path))

    with pytest.raises(ValueError, match="escapes OUTPUT_PATH"):
        OCRWorker._resolve_output_file(_make_task(out_path="../outside"))

    with pytest.raises(ValueError, match="Unsupported outFormat"):
        OCRWorker._resolve_output_file(_make_task(out_format="pdf"))


def test_combine_txt_combines_parts_and_cleans_temp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    temp_dir = tmp_path / "temp"
    out_dir = tmp_path / "out"
    monkeypatch.setattr(settings, "TEMP_PATH", str(temp_dir))
    monkeypatch.setattr(settings, "OUTPUT_PATH", str(out_dir))

    task = _make_task(out_path="sub", out_format="txt", parts=3)
    task_temp = temp_dir / str(task.token)
    task_temp.mkdir(parents=True)
    (task_temp / "1.txt").write_text("page one\nline two", encoding="utf-8")
    (task_temp / "2.txt").write_text("page two", encoding="utf-8")
    (task_temp / "3.txt").write_text("page three", encoding="utf-8")

    output_file = OCRWorker._resolve_output_file(task)
    asyncio.run(OCRWorker._combine_txt(task, output_file))

    assert output_file.is_file()
    assert output_file.read_text(encoding="utf-8") == "page one\nline two\n\npage two\n\npage three\n\n"
    assert not task_temp.exists()


def test_process_task_publishes_done_and_releases_slot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    async def _run() -> None:
        temp_dir = tmp_path / "temp"
        out_dir = tmp_path / "out"
        monkeypatch.setattr(settings, "TEMP_PATH", str(temp_dir))
        monkeypatch.setattr(settings, "OUTPUT_PATH", str(out_dir))

        task = _make_task(out_path="", out_format="txt", parts=2)
        task_temp = temp_dir / str(task.token)
        task_temp.mkdir(parents=True)
        (task_temp / "1.txt").write_text("first", encoding="utf-8")
        (task_temp / "2.txt").write_text("second", encoding="utf-8")

        worker = OCRWorker.__new__(OCRWorker)
        worker.name = 0
        worker.ocrIn = MagicMock()
        worker.ocrResults = asyncio.Queue()
        await worker.ocrResults.put((1, str(task_temp / "1.txt"), None))
        await worker.ocrResults.put((2, str(task_temp / "2.txt"), None))
        await worker.ocrResults.put(None)

        reports: List[TaskReport] = []
        reporter = MagicMock()
        reporter.publish_report = AsyncMock(side_effect=lambda report: reports.append(report))
        consumer = MagicMock()
        consumer.release_slot = AsyncMock()

        await worker._process_task(task, reporter, consumer)

        worker.ocrIn.put.assert_called_once_with((str(task.token), 2))
        consumer.release_slot.assert_awaited_once()
        assert len(reports) == 1
        assert reports[0].statusCode == StatusCodeEnum.DONE
        assert reports[0].endAt is not None
        assert (out_dir / f"{task.token}.txt").read_text(encoding="utf-8") == "first\n\nsecond\n\n"

    asyncio.run(_run())


def test_process_task_publishes_error_on_ocr_failure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    async def _run() -> None:
        monkeypatch.setattr(settings, "TEMP_PATH", str(tmp_path / "temp"))
        monkeypatch.setattr(settings, "OUTPUT_PATH", str(tmp_path / "out"))

        task = _make_task(out_path="", out_format="txt", parts=1)

        worker = OCRWorker.__new__(OCRWorker)
        worker.name = 0
        worker.ocrIn = MagicMock()
        worker.ocrResults = asyncio.Queue()
        await worker.ocrResults.put((1, None, "FileNotFoundError: Missing part image"))
        await worker.ocrResults.put(None)

        reports: List[TaskReport] = []
        reporter = MagicMock()
        reporter.publish_report = AsyncMock(side_effect=lambda report: reports.append(report))
        consumer = MagicMock()
        consumer.release_slot = AsyncMock()

        await worker._process_task(task, reporter, consumer)

        consumer.release_slot.assert_awaited_once()
        assert len(reports) == 1
        assert reports[0].statusCode == StatusCodeEnum.ERROR
        assert reports[0].statusDesc == "ocr file: FileNotFoundError: Missing part image"
        assert reports[0].endAt is not None

    asyncio.run(_run())


def test_run_ocr_task_with_mock_reader(tmp_path: Path) -> None:
    input_dir = tmp_path / "input"
    temp_dir = tmp_path / "temp"
    token = str(uuid.uuid4())
    token_input = input_dir / token
    token_input.mkdir(parents=True)

    for idx in (1, 2):
        Image.new("RGB", (32, 32), color=(255, 255, 255)).save(token_input / f"{idx}.png")

    mock_reader = MagicMock()
    mock_reader.readtext.side_effect = [
        [([[0, 0]], "hello", 0.99), ([[0, 10]], "world", 0.98)],
        [([[0, 0]], "page two", 0.95)],
    ]
    ocr_out: "Queue[object]" = Queue()

    _run_ocr_task(mock_reader, token, 2, str(input_dir), str(temp_dir), ocr_out)  # type: ignore[arg-type]

    items = [ocr_out.get_nowait(), ocr_out.get_nowait()]
    assert items[0][0] == 1 and items[0][2] is None  # type: ignore[index]
    assert items[1][0] == 2 and items[1][2] is None  # type: ignore[index]
    assert (temp_dir / token / "1.txt").read_text(encoding="utf-8") == "hello world "
    assert (temp_dir / token / "2.txt").read_text(encoding="utf-8") == "page two "
