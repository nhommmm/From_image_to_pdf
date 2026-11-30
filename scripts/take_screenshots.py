"""Generate README screenshots offline using Qt offscreen rendering."""

from __future__ import annotations

import os
from pathlib import Path
import sys
import tempfile

os.environ["QT_QPA_PLATFORM"] = "offscreen"
if Path(r"C:\Windows\Fonts").is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from PIL import Image, ImageDraw
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtGui import QFont, QFontDatabase, QIcon
from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


def _create_sample_images(sample_dir: Path) -> list[Path]:
    """Generate 6 clean synthetic sample images (no personal photos)."""
    specs = [
        ("01_cover_report.png", "PNG", (1280, 720), (37, 99, 235), (14, 165, 233)),
        ("02_revenue_chart.jpg", "JPEG", (1024, 768), (16, 185, 129), (5, 150, 105)),
        ("03_architecture_diagram.webp", "WEBP", (1200, 900), (139, 92, 246), (236, 72, 153)),
        ("04_scanned_invoice.tiff", "TIFF", (800, 1120), (245, 158, 11), (239, 68, 68)),
        ("05_product_photo.png", "PNG", (960, 640), (20, 184, 166), (59, 130, 246)),
        ("06_appendix_notes.jpg", "JPEG", (1100, 800), (99, 102, 241), (168, 85, 247)),
    ]
    created: list[Path] = []
    for idx, (filename, fmt, size, c1, c2) in enumerate(specs, start=1):
        w, h = size
        img = Image.new("RGB", (w, h), c1)
        draw = ImageDraw.Draw(img)
        # Simple diagonal gradient bands & geometric card shapes
        bands = 16
        for b in range(bands):
            t = b / max(1, bands - 1)
            r = int(c1[0] * (1 - t) + c2[0] * t)
            g = int(c1[1] * (1 - t) + c2[1] * t)
            bl = int(c1[2] * (1 - t) + c2[2] * t)
            y0 = int(h * b / bands)
            y1 = int(h * (b + 1) / bands)
            draw.rectangle((0, y0, w, y1), fill=(r, g, bl))
        draw.rounded_rectangle(
            (int(w * 0.12), int(h * 0.16), int(w * 0.88), int(h * 0.84)),
            radius=28,
            outline=(255, 255, 255),
            width=8,
        )
        draw.ellipse(
            (int(w * 0.22), int(h * 0.28), int(w * 0.42), int(h * 0.56)),
            fill=(255, 255, 255),
        )
        out_path = sample_dir / filename
        img.save(out_path, format=fmt)
        created.append(out_path)
    return created


def main() -> int:
    out_dir = PROJECT_ROOT / "docs" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)

    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    for font_name in ("segoeui.ttf", "segoeuib.ttf", "consola.ttf"):
        font_path = Path(r"C:\Windows\Fonts") / font_name
        if font_path.exists():
            QFontDatabase.addApplicationFont(str(font_path))
    app.setFont(QFont("Segoe UI", 10))
    icon_path = PROJECT_ROOT / "assets" / "app_icon.ico"
    if icon_path.exists():
        app.setWindowIcon(QIcon(str(icon_path)))

    with tempfile.TemporaryDirectory(prefix="nhom_screenshots_") as tmp_dir:
        tmp_path = Path(tmp_dir)
        sample_dir = tmp_path / "samples"
        sample_dir.mkdir(parents=True, exist_ok=True)
        samples = _create_sample_images(sample_dir)

        win = MainWindow()
        if icon_path.exists():
            win.setWindowIcon(QIcon(str(icon_path)))
        win.resize(1120, 740)
        win.show()
        win.add_paths(samples)
        win.image_list.setCurrentRow(0)
        app.processEvents()

        # Screenshot 1: "Images to PDF" tab
        win.tabs.setCurrentIndex(0)
        win.merged_name_edit.setText("combined_document.pdf")
        win.page_size_combo.setCurrentIndex(1)  # A4 Portrait
        app.processEvents()
        shot1 = out_dir / "01-image-to-pdf.png"
        win.grab().save(str(shot1), "PNG")

        # Screenshot 2: "Batch image conversion" tab
        win.tabs.setCurrentIndex(1)
        win.target_format_combo.setCurrentText("WEBP")
        win.format_quality_slider.setValue(90)
        win.resize_checkbox.setChecked(True)
        win.max_width_spin.setValue(1600)
        app.processEvents()
        shot2 = out_dir / "02-convert-format.png"
        win.grab().save(str(shot2), "PNG")

        # Screenshot 3: After running a conversion batch, showing progress & log
        win.tabs.setCurrentIndex(0)
        app.processEvents()
        loop = QEventLoop()
        QTimer.singleShot(15000, loop.quit)
        win.start_conversion()
        assert win._worker is not None
        win._worker.finished_batch.connect(loop.quit)
        loop.exec()
        app.processEvents()
        shot3 = out_dir / "03-progress.png"
        win.grab().save(str(shot3), "PNG")

        win.close()
        app.processEvents()

    for shot in (shot1, shot2, shot3):
        if not shot.exists():
            raise RuntimeError(f"Screenshot missing: {shot}")
        size = shot.stat().st_size
        if size <= 10240:
            raise RuntimeError(f"Screenshot too small ({size} bytes): {shot}")
        print(f"Saved {shot} ({size} bytes)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
