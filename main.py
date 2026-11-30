"""Entrypoint for From Nhom To PDF offline Windows desktop application."""

from __future__ import annotations

import ctypes
import logging
from pathlib import Path
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow


APP_USER_MODEL_ID = "Nhom.FromNhomToPDF.Desktop.1.0"


def resource_path(relative_path: str) -> Path:
    """Resolve resource path both from source checkout and PyInstaller bundle."""
    base_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base_dir / relative_path


def configure_logging() -> None:
    """Configure application-wide logging without stdout print statements."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )


def set_windows_app_user_model_id() -> None:
    """Set Windows AppUserModelID before QApplication creation for Taskbar icon grouping."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception as exc:
        logging.getLogger(__name__).warning("Unable to set AppUserModelID: %s", exc)


def main() -> int:
    """Initialize Qt6 application, load icon, and run the MainWindow event loop."""
    configure_logging()
    set_windows_app_user_model_id()
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("From Nhom To PDF")
    app.setOrganizationName("Nhom")
    app.setStyle("Fusion")

    icon_file = resource_path("assets/app_icon.ico")
    app_icon = QIcon(str(icon_file)) if icon_file.exists() else QIcon()
    if not app_icon.isNull():
        app.setWindowIcon(app_icon)

    window = MainWindow()
    if not app_icon.isNull():
        window.setWindowIcon(app_icon)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
