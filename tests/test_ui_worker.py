"""Offscreen UI and QThread worker tests for From Nhom To PDF."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pikepdf
from PIL import Image
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication
import pytest

from core.converter import (
    BatchResult,
    ConvertFormatOptions,
    PageSize,
    PdfMode,
    PdfOptions,
)
from ui.main_window import MainWindow
from workers.convert_worker import ConvertWorker


@pytest.fixture(scope="module")
def qapp() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    yield app
    app.processEvents()
    app.quit()
    app.processEvents()


def test_main_window_init_controls_and_queue(qapp: QApplication, tmp_path: Path) -> None:
    win = MainWindow()
    try:
        assert win.tabs.count() == 2
        assert win.tabs.tabText(0) == "Images to PDF"
        assert win.tabs.tabText(1) == "Batch image conversion"

        # Quality slider enabled for JPG/WEBP, disabled for PNG/ICO
        win.tabs.setCurrentIndex(1)
        win.target_format_combo.setCurrentText("JPG")
        assert win.format_quality_slider.isEnabled()
        win.target_format_combo.setCurrentText("PNG")
        assert not win.format_quality_slider.isEnabled()
        win.target_format_combo.setCurrentText("WEBP")
        assert win.format_quality_slider.isEnabled()
        win.target_format_combo.setCurrentText("ICO")
        assert not win.format_quality_slider.isEnabled()

        img1 = tmp_path / "01.png"
        img2 = tmp_path / "02.jpg"
        corrupt = tmp_path / "bad.png"
        Image.new("RGB", (80, 60), (10, 100, 200)).save(img1)
        Image.new("RGB", (60, 80), (200, 100, 10)).save(img2)
        corrupt.write_bytes(b"corrupt")

        added = win.add_paths([img1, img2, corrupt, img1])
        assert added == 3
        assert win.image_list.count() == 3
        assert win.output_dir_edit.text() == str(tmp_path / "converted_output")

        # Reorder down/up
        win.image_list.setCurrentRow(0)
        win.move_selected_down()
        assert win.get_image_paths()[0] == img2
        win.move_selected_up()
        assert win.get_image_paths()[0] == img1

        # Remove selected
        win.image_list.setCurrentRow(2)
        win._on_remove_selected()
        assert win.get_image_paths() == [img1, img2]
    finally:
        win.close()
        win.deleteLater()
        qapp.processEvents()


def test_main_window_batch_conversion_via_worker(qapp: QApplication, tmp_path: Path) -> None:
    img1 = tmp_path / "page1.png"
    img2 = tmp_path / "page2.png"
    Image.new("RGBA", (100, 80), (255, 0, 0, 180)).save(img1)
    Image.new("RGB", (120, 90), (0, 180, 90)).save(img2)

    win = MainWindow()
    try:
        win.add_paths([img1, img2])
        win.tabs.setCurrentIndex(0)
        win.merged_name_edit.setText("ui_output.pdf")

        loop = QEventLoop()
        QTimer.singleShot(10000, loop.quit)

        win.start_conversion()
        assert win._worker is not None
        win._worker.finished_batch.connect(loop.quit)
        loop.exec()

        out_pdf = tmp_path / "converted_output" / "ui_output.pdf"
        assert out_pdf.exists()
        with pikepdf.open(out_pdf) as pdf:
            assert len(pdf.pages) == 2
        assert "Completed" in win.status_label.text()
        assert win.log_box.toPlainText().strip() != ""
    finally:
        win.close()
        win.deleteLater()
        qapp.processEvents()


def test_convert_worker_cancellation(qapp: QApplication, tmp_path: Path) -> None:
    imgs: list[Path] = []
    for i in range(6):
        p = tmp_path / f"frame_{i}.png"
        Image.new("RGB", (120, 120), (i * 40, 80, 160)).save(p)
        imgs.append(p)

    out_dir = tmp_path / "cancel_out"
    worker = ConvertWorker(
        imgs,
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG", quality=85),
    )

    progress_events: list[tuple[int, int, str]] = []
    logs: list[str] = []
    results: list[BatchResult] = []

    loop = QEventLoop()
    QTimer.singleShot(10000, loop.quit)

    def _on_progress(cur: int, total: int, label: str) -> None:
        progress_events.append((cur, total, label))
        if cur >= 1:
            worker.cancel()

    worker.progress.connect(_on_progress)
    worker.log_message.connect(logs.append)
    worker.finished_batch.connect(lambda res: (results.append(res), loop.quit()))

    worker.start()
    loop.exec()
    worker.wait(5000)

    assert len(results) == 1
    res = results[0]
    assert res.cancelled is True
    assert res.succeeded < len(imgs)
    assert list(out_dir.glob(".tmp_*")) == []
    assert progress_events
    assert logs
    worker.deleteLater()
    qapp.processEvents()
