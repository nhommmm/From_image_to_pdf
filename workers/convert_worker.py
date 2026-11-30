"""QThread worker wrapping core conversion functions."""

from __future__ import annotations

import logging
from pathlib import Path
import threading
from typing import Sequence

from PySide6.QtCore import QThread, Signal

from core.converter import (
    BatchResult,
    ConvertFormatOptions,
    PdfOptions,
    convert_images_format,
    convert_images_to_pdf,
)

logger = logging.getLogger(__name__)


class ConvertWorker(QThread):
    """Background worker executing image-to-PDF or format conversion."""

    progress = Signal(int, int, str)
    log_message = Signal(str)
    finished_batch = Signal(object)

    def __init__(
        self,
        paths: Sequence[Path],
        options: PdfOptions | ConvertFormatOptions,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._paths = [Path(p) for p in paths]
        self._options = options
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        """Request safe cancellation at the next checkpoint."""
        self._cancel_event.set()

    def is_cancelled(self) -> bool:
        """Return True if cancellation has been requested."""
        return self._cancel_event.is_set()

    def run(self) -> None:
        """Execute the configured conversion job and emit finished_batch."""
        try:
            if isinstance(self._options, PdfOptions):
                result = convert_images_to_pdf(
                    self._paths,
                    self._options,
                    progress_cb=self._on_progress,
                    log_cb=self._on_log,
                    is_cancelled=self.is_cancelled,
                )
            elif isinstance(self._options, ConvertFormatOptions):
                result = convert_images_format(
                    self._paths,
                    self._options,
                    progress_cb=self._on_progress,
                    log_cb=self._on_log,
                    is_cancelled=self.is_cancelled,
                )
            else:
                raise TypeError(f"Unsupported options type: {type(self._options)!r}")
        except Exception as exc:
            logger.exception("Unexpected error in ConvertWorker: %s", exc)
            self.log_message.emit(f"[LỖI NGHIÊM TRỌNG] {exc}")
            result = BatchResult(
                results=[],
                output_files=[],
                cancelled=self.is_cancelled(),
                succeeded=0,
                failed=len(self._paths),
            )
        self.finished_batch.emit(result)

    def _on_progress(self, current: int, total: int, label: str) -> None:
        self.progress.emit(current, total, label)

    def _on_log(self, message: str) -> None:
        self.log_message.emit(message)
