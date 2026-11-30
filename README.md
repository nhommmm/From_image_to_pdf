# From Nhom To PDF

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-22C55E)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?logo=windows&logoColor=white)
![Offline](https://img.shields.io/badge/Network-100%25%20Offline-0F172A)

A fast, minimalist Windows desktop application for batch converting images to PDF and converting between image formats — **100% offline**, with zero network requests and zero telemetry.

---

## 100% Offline Guarantee

- Application source code (`main.py`, `core/`, `workers/`, `ui/`) **never imports** any networking libraries (`requests`, `urllib`, `urllib3`, `httpx`, `aiohttp`, `socket`, `http`, `ftplib`, `smtplib`, `telnetlib`, `xmlrpc`, `ssl`, `webbrowser`, `PySide6.QtNetwork`, `PySide6.QtWebEngine*`).
- No telemetry, analytics, update checks, or external uploads — all files stay strictly on your machine.
- An automated AST test in `tests/test_converter.py` (`test_offline_no_network_imports_and_core_no_pyside6`) scans the entire application source tree to verify zero forbidden network imports and full separation of `core/` from `PySide6`.

---

## Key Features

- **Modern Dark-Mode UI (PySide6 / Qt6)**: High-DPI ready, with dedicated application icon on the window, Windows Start Menu, and Taskbar.
- **Flexible Drag & Drop**: Drop multiple image files or entire folders from Windows Explorer (scanned recursively with automatic deduplication), and drag rows directly inside the queue to reorder.
- **Images to PDF**:
  - Merge multiple images into a single PDF file or export one PDF per image.
  - Page sizes: `Fit to original image (Auto)`, `A4 Portrait`, and `A4 Landscape` (centered on page while preserving aspect ratio).
  - Quality options: `Lossless` or `JPEG compression (60–95%)`.
- **Batch Image Conversion**:
  - Supported output formats: `JPG`, `PNG`, `WEBP`, `BMP`, `TIFF`, and `ICO` (automatically downscales ICO images to max `256×256` while preserving aspect ratio).
  - `Quality` slider (1–100) for `JPG` and `WEBP`.
  - Optional max-width resize (preserves aspect ratio and **never upscales** smaller images).
- **Robust Edge-Case Handling**:
  - Normalizes `RGBA`/`LA`/`P`/`CMYK` color modes and composites transparency onto white before `JPG`/`PDF` export.
  - Applies EXIF orientation automatically (`ImageOps.exif_transpose`).
  - Supports `.heic`/`.heif` via `pillow-heif`, animated GIFs (first frame), and Unicode / accented file paths.
  - Per-file error isolation (corrupt files and `DecompressionBomb` guards), atomic temp-file writes, safe mid-batch cancellation with zero partial output files, and automatic `_1`, `_2` suffixing on name collisions.

---

## Screenshots

> *Note: These screenshots were captured automatically using Qt's `QT_QPA_PLATFORM=offscreen` backend, so font rendering may differ slightly from a live Windows desktop session.*

### 1. Images to PDF Tab
![Images to PDF](docs/screenshots/01-image-to-pdf.png)

### 2. Batch Image Conversion Tab
![Batch image conversion](docs/screenshots/02-convert-format.png)

### 3. Progress & Processing Log
![Progress and log](docs/screenshots/03-progress.png)

---

## Run from Source

Requires **Python 3.11+** on Windows:

```powershell
git clone https://github.com/nhommmm/From_image_to_pdf.git
cd From_image_to_pdf
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

---

## Build & Install on Windows

1. Install packaging dependencies (one-time setup):
   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
   ```
2. Run the build and install script (no Administrator privileges required):
   ```cmd
   build_and_install.bat
   ```
   This packages the app with `PyInstaller --onedir --windowed` and installs it to:
   - Installation directory: `%LOCALAPPDATA%\Programs\FromNhomToPDF\FromNhomToPDF.exe`
   - Shortcuts: Start Menu (`Programs`) and Desktop (`From Nhom To PDF.lnk`).

---

## Running Tests

```powershell
set QT_QPA_PLATFORM=offscreen
.\.venv\Scripts\python.exe -m pytest -v
```

The test suite verifies color mode normalization (`RGBA`, `LA`, `P`, `CMYK`), EXIF Orientation handling, Unicode filenames, A4 PDF layout dimensions, animated GIFs, corrupt files and `DecompressionBomb` guards, batch name collision reservation, safe cancellation with zero temp leftovers, AST-based offline enforcement, and offscreen Qt UI/worker behavior.

---

## Project Structure

```text
From_image_to_pdf/
├── .github/workflows/ci.yml
├── assets/
│   └── app_icon.ico
├── core/
│   ├── __init__.py
│   └── converter.py
├── docs/
│   └── screenshots/
│       ├── 01-image-to-pdf.png
│       ├── 02-convert-format.png
│       └── 03-progress.png
├── scripts/
│   ├── create_shortcuts.ps1
│   ├── generate_icon.py
│   └── take_screenshots.py
├── tests/
│   ├── conftest.py
│   ├── test_converter.py
│   └── test_ui_worker.py
├── ui/
│   ├── __init__.py
│   └── main_window.py
├── workers/
│   ├── __init__.py
│   └── convert_worker.py
├── build_and_install.bat
├── uninstall_app.bat
├── main.py
├── requirements.txt
├── requirements-dev.txt
├── LICENSE
└── README.md
```

---

## Notes

- **SmartScreen / Windows Defender Warning**: Because the locally packaged `.exe` is not signed with a commercial Code Signing Certificate, Windows SmartScreen or Defender may show a warning on first launch. Click **More info → Run anyway**, or inspect the source and build locally with `build_and_install.bat`.
- **Uninstall**: Run `uninstall_app.bat` to stop any running instance, remove `%LOCALAPPDATA%\Programs\FromNhomToPDF`, and delete the Start Menu and Desktop shortcuts.

---

## Author

**Nguyễn Đình Hữu Minh**
- GitHub: [https://github.com/nhommmm](https://github.com/nhommmm)

Released under the [MIT License](LICENSE).
