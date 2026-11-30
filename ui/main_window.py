"""PySide6 Dark-Mode main window for From Nhom To PDF."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import sys
from typing import Sequence

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QSlider,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.converter import (
    BatchResult,
    ConvertFormatOptions,
    PageSize,
    PdfMode,
    PdfOptions,
    PdfQuality,
    SUPPORTED_EXTENSIONS,
    collect_image_paths,
    format_file_size,
    read_image_metadata,
)
from workers.convert_worker import ConvertWorker

logger = logging.getLogger(__name__)

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0f172a;
    color: #e2e8f0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 13px;
}
QGroupBox {
    background-color: #162033;
    border: 1px solid #26354d;
    border-radius: 10px;
    margin-top: 12px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
    color: #cbd5e1;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #93c5fd;
}
QListWidget {
    background-color: #0b1220;
    border: 1.5px dashed #334155;
    border-radius: 8px;
    padding: 6px;
    outline: none;
}
QListWidget::item {
    background-color: #162033;
    border: 1px solid #223047;
    border-radius: 6px;
    padding: 7px 10px;
    margin: 3px 0px;
}
QListWidget::item:selected {
    background-color: #1d4ed8;
    border-color: #60a5fa;
    color: #ffffff;
}
QListWidget::item:hover:!selected {
    background-color: #1e293b;
}
QTabWidget::pane {
    background-color: #162033;
    border: 1px solid #26354d;
    border-radius: 8px;
    padding: 10px;
}
QTabBar::tab {
    background-color: #111a2b;
    color: #94a3b8;
    border: 1px solid #26354d;
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 8px 16px;
    margin-right: 4px;
    font-weight: 600;
}
QTabBar::tab:selected {
    background-color: #162033;
    color: #f8fafc;
    border-color: #3b82f6;
}
QPushButton {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 7px;
    padding: 6px 10px;
    font-weight: 600;
}
QPushButton:hover:enabled {
    background-color: #283548;
    border-color: #475569;
}
QPushButton:pressed:enabled {
    background-color: #0f172a;
}
QPushButton:disabled {
    background-color: #131b2b;
    color: #475569;
    border-color: #1e293b;
}
QPushButton#primaryBtn {
    background-color: #2563eb;
    border-color: #3b82f6;
    color: #ffffff;
    padding: 9px 18px;
}
QPushButton#primaryBtn:hover:enabled {
    background-color: #3b82f6;
}
QPushButton#primaryBtn:disabled {
    background-color: #1e3a5f;
    color: #64748b;
    border-color: #1e3a5f;
}
QPushButton#dangerBtn {
    background-color: #7f1d1d;
    border-color: #991b1b;
    color: #fee2e2;
}
QPushButton#dangerBtn:hover:enabled {
    background-color: #991b1b;
}
QPushButton#dangerBtn:disabled {
    background-color: #1e293b;
    color: #475569;
    border-color: #26354d;
}
QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {
    background-color: #0b1220;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 8px;
}
QLineEdit, QComboBox, QSpinBox {
    min-height: 22px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border-color: #3b82f6;
}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled {
    background-color: #111827;
    color: #475569;
    border-color: #1e293b;
}
QComboBox::drop-down {
    border: none;
    width: 22px;
}
QComboBox QAbstractItemView {
    background-color: #0f172a;
    color: #e2e8f0;
    border: 1px solid #334155;
    selection-background-color: #2563eb;
}
QProgressBar {
    background-color: #0b1220;
    border: 1px solid #26354d;
    border-radius: 6px;
    text-align: center;
    height: 20px;
    color: #f8fafc;
    font-weight: 600;
}
QProgressBar::chunk {
    background-color: #2563eb;
    border-radius: 5px;
}
QSlider::groove:horizontal {
    height: 6px;
    background: #1e293b;
    border-radius: 3px;
}
QSlider::handle:horizontal {
    background: #3b82f6;
    width: 16px;
    height: 16px;
    margin: -5px 0;
    border-radius: 8px;
}
QSlider::handle:horizontal:disabled {
    background: #475569;
}
QPlainTextEdit {
    font-family: "Consolas", "Cascadia Mono", monospace;
    font-size: 12px;
}
QLabel#mutedLabel {
    color: #94a3b8;
    font-size: 12px;
}
QLabel#titleLabel {
    font-size: 16px;
    font-weight: 700;
    color: #f8fafc;
}
QLabel#badgeLabel {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 2px 10px;
    color: #93c5fd;
    font-size: 12px;
    font-weight: 600;
}
"""


class ImageListWidget(QListWidget):
    """QListWidget supporting both external file/folder drops and internal drag reorder."""

    files_dropped = Signal(list)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setAlternatingRowColors(False)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event: QDragMoveEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event: QDropEvent) -> None:
        if event.mimeData().hasUrls():
            dropped_paths: list[Path] = []
            for url in event.mimeData().urls():
                if url.isLocalFile():
                    dropped_paths.append(Path(url.toLocalFile()))
            if dropped_paths:
                self.files_dropped.emit(dropped_paths)
            event.acceptProposedAction()
            return
        super().dropEvent(event)


class MainWindow(QMainWindow):
    """Main desktop window for From Nhom To PDF."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("From Nhom To PDF")
        self.resize(1120, 740)
        self.setMinimumSize(920, 640)
        self.setStyleSheet(DARK_STYLESHEET)

        self._worker: ConvertWorker | None = None
        self._custom_output_dir: bool = False
        self._last_output_dir: Path | None = None

        self._build_ui()
        self._wire_signals()
        self._update_controls_state()

    def _build_ui(self) -> None:
        central = QWidget(self)
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(14, 12, 14, 12)
        root_layout.setSpacing(10)

        # Header
        header_row = QHBoxLayout()
        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.title_label = QLabel("From Nhom To PDF")
        self.title_label.setObjectName("titleLabel")
        self.subtitle_label = QLabel(
            "Chuyển ảnh sang PDF & đổi định dạng hàng loạt — 100% Offline trên Windows"
        )
        self.subtitle_label.setObjectName("mutedLabel")
        title_col.addWidget(self.title_label)
        title_col.addWidget(self.subtitle_label)
        header_row.addLayout(title_col, 1)

        self.offline_badge = QLabel("100% OFFLINE")
        self.offline_badge.setObjectName("badgeLabel")
        header_row.addWidget(self.offline_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        root_layout.addLayout(header_row)

        # Main splitter: left = image list, right = options + output + log
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        root_layout.addWidget(splitter, 1)

        # Left pane: Queue
        queue_group = QGroupBox("Danh sách ảnh đầu vào")
        queue_layout = QVBoxLayout(queue_group)
        queue_layout.setSpacing(8)

        queue_top = QHBoxLayout()
        self.drop_hint_label = QLabel("Kéo thả nhiều ảnh hoặc cả thư mục vào đây (hỗ trợ kéo để đổi thứ tự)")
        self.drop_hint_label.setObjectName("mutedLabel")
        self.drop_hint_label.setWordWrap(True)
        self.count_label = QLabel("0 ảnh")
        self.count_label.setObjectName("badgeLabel")
        queue_top.addWidget(self.drop_hint_label, 1)
        queue_top.addWidget(self.count_label, 0)
        queue_layout.addLayout(queue_top)

        self.image_list = ImageListWidget()
        queue_layout.addWidget(self.image_list, 1)

        list_btn_row = QHBoxLayout()
        list_btn_row.setSpacing(6)
        self.add_btn = QPushButton("Thêm ảnh")
        self.remove_selected_btn = QPushButton("Xóa ảnh đang chọn")
        self.clear_all_btn = QPushButton("Xóa tất cả")
        self.move_up_btn = QPushButton("Lên")
        self.move_down_btn = QPushButton("Xuống")
        list_btn_row.addWidget(self.add_btn)
        list_btn_row.addWidget(self.remove_selected_btn)
        list_btn_row.addWidget(self.clear_all_btn)
        list_btn_row.addStretch(1)
        list_btn_row.addWidget(self.move_up_btn)
        list_btn_row.addWidget(self.move_down_btn)
        queue_layout.addLayout(list_btn_row)

        splitter.addWidget(queue_group)

        # Right pane: Tabs + Output + Progress/Log
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(10)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_pdf_tab(), "Ảnh sang PDF")
        self.tabs.addTab(self._build_format_tab(), "Đổi định dạng ảnh hàng loạt")
        right_layout.addWidget(self.tabs)

        # Output group
        out_group = QGroupBox("Thư mục lưu && Xử lý")
        out_layout = QVBoxLayout(out_group)
        out_layout.setSpacing(8)

        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("Thư mục lưu:"))
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setPlaceholderText("Mặc định: converted_output trong thư mục ảnh đầu tiên")
        self.browse_output_btn = QPushButton("Chọn thư mục...")
        dir_row.addWidget(self.output_dir_edit, 1)
        dir_row.addWidget(self.browse_output_btn)
        out_layout.addLayout(dir_row)

        self.overwrite_checkbox = QCheckBox("Ghi đè nếu trùng tên (tắt = tự thêm _1, _2...)")
        self.overwrite_checkbox.setChecked(False)
        out_layout.addWidget(self.overwrite_checkbox)

        action_row = QHBoxLayout()
        action_row.setSpacing(8)
        self.start_btn = QPushButton("Bắt đầu chuyển đổi")
        self.start_btn.setObjectName("primaryBtn")
        self.cancel_btn = QPushButton("Hủy")
        self.cancel_btn.setObjectName("dangerBtn")
        self.open_output_btn = QPushButton("Mở thư mục kết quả")
        action_row.addWidget(self.start_btn)
        action_row.addWidget(self.cancel_btn)
        action_row.addStretch(1)
        action_row.addWidget(self.open_output_btn)
        out_layout.addLayout(action_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        out_layout.addWidget(self.progress_bar)

        self.status_label = QLabel("Sẵn sàng.")
        self.status_label.setObjectName("mutedLabel")
        out_layout.addWidget(self.status_label)

        right_layout.addWidget(out_group)

        # Log box
        log_group = QGroupBox("Nhật ký xử lý")
        log_layout = QVBoxLayout(log_group)
        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumBlockCount(1000)
        log_layout.addWidget(self.log_box)
        right_layout.addWidget(log_group, 1)

        splitter.addWidget(right_panel)
        splitter.setSizes([500, 600])

    def _build_pdf_tab(self) -> QWidget:
        tab = QWidget()
        layout = QGridLayout(tab)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(10)

        # Grouping mode
        self.pdf_merge_radio = QRadioButton("Gộp thành 1 file PDF")
        self.pdf_split_radio = QRadioButton("Mỗi ảnh 1 file PDF riêng")
        self.pdf_merge_radio.setChecked(True)
        mode_group = QButtonGroup(self)
        mode_group.addButton(self.pdf_merge_radio)
        mode_group.addButton(self.pdf_split_radio)

        mode_row = QHBoxLayout()
        mode_row.addWidget(self.pdf_merge_radio)
        mode_row.addWidget(self.pdf_split_radio)
        mode_row.addStretch(1)
        layout.addWidget(QLabel("Chế độ xuất:"), 0, 0)
        layout.addLayout(mode_row, 0, 1)

        # Merged PDF filename
        self.merged_name_edit = QLineEdit("merged.pdf")
        layout.addWidget(QLabel("Tên file PDF gộp:"), 1, 0)
        layout.addWidget(self.merged_name_edit, 1, 1)

        # Page size
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItem("Vừa khít theo ảnh gốc (Auto)", PageSize.AUTO)
        self.page_size_combo.addItem("A4 Dọc", PageSize.A4_PORTRAIT)
        self.page_size_combo.addItem("A4 Ngang", PageSize.A4_LANDSCAPE)
        layout.addWidget(QLabel("Khổ giấy:"), 2, 0)
        layout.addWidget(self.page_size_combo, 2, 1)

        # Quality
        self.pdf_lossless_radio = QRadioButton("Lossless (không nén mất dữ liệu)")
        self.pdf_jpeg_radio = QRadioButton("Nén JPEG")
        self.pdf_lossless_radio.setChecked(True)
        q_group = QButtonGroup(self)
        q_group.addButton(self.pdf_lossless_radio)
        q_group.addButton(self.pdf_jpeg_radio)

        qual_row = QHBoxLayout()
        qual_row.addWidget(self.pdf_lossless_radio)
        qual_row.addWidget(self.pdf_jpeg_radio)
        self.pdf_jpeg_spin = QSpinBox()
        self.pdf_jpeg_spin.setRange(60, 95)
        self.pdf_jpeg_spin.setValue(85)
        self.pdf_jpeg_spin.setSuffix("%")
        qual_row.addWidget(self.pdf_jpeg_spin)
        qual_row.addStretch(1)
        layout.addWidget(QLabel("Chất lượng:"), 3, 0)
        layout.addLayout(qual_row, 3, 1)

        layout.setRowStretch(4, 1)
        return tab

    def _build_format_tab(self) -> QWidget:
        tab = QWidget()
        layout = QGridLayout(tab)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(10)

        # Target format
        self.target_format_combo = QComboBox()
        for fmt in ("JPG", "PNG", "WEBP", "BMP", "TIFF", "ICO"):
            self.target_format_combo.addItem(fmt, fmt)
        layout.addWidget(QLabel("Định dạng đích:"), 0, 0)
        layout.addWidget(self.target_format_combo, 0, 1)

        # Quality slider 1-100 (default 90)
        q_row = QHBoxLayout()
        self.format_quality_slider = QSlider(Qt.Orientation.Horizontal)
        self.format_quality_slider.setRange(1, 100)
        self.format_quality_slider.setValue(90)
        self.format_quality_value_label = QLabel("90")
        self.format_quality_value_label.setMinimumWidth(32)
        q_row.addWidget(self.format_quality_slider, 1)
        q_row.addWidget(self.format_quality_value_label)
        layout.addWidget(QLabel("Quality (JPG/WEBP):"), 1, 0)
        layout.addLayout(q_row, 1, 1)

        # Resize toggle + max width
        resize_row = QHBoxLayout()
        self.resize_checkbox = QCheckBox("Giới hạn chiều rộng tối đa")
        self.max_width_spin = QSpinBox()
        self.max_width_spin.setRange(64, 20000)
        self.max_width_spin.setValue(1920)
        self.max_width_spin.setSuffix(" px")
        resize_row.addWidget(self.resize_checkbox)
        resize_row.addWidget(self.max_width_spin)
        resize_row.addStretch(1)
        layout.addWidget(QLabel("Thu nhỏ ảnh:"), 2, 0)
        layout.addLayout(resize_row, 2, 1)

        note = QLabel("Giữ đúng tỷ lệ khung hình; không phóng to ảnh nhỏ hơn chiều rộng tối đa.")
        note.setObjectName("mutedLabel")
        note.setWordWrap(True)
        layout.addWidget(note, 3, 1)

        layout.setRowStretch(4, 1)
        return tab

    def _wire_signals(self) -> None:
        self.image_list.files_dropped.connect(self.add_paths)
        self.image_list.itemSelectionChanged.connect(self._update_controls_state)

        self.add_btn.clicked.connect(self._on_add_images_clicked)
        self.remove_selected_btn.clicked.connect(self._on_remove_selected)
        self.clear_all_btn.clicked.connect(self.clear_images)
        self.move_up_btn.clicked.connect(self.move_selected_up)
        self.move_down_btn.clicked.connect(self.move_selected_down)

        self.pdf_merge_radio.toggled.connect(self._update_controls_state)
        self.pdf_jpeg_radio.toggled.connect(self._update_controls_state)
        self.target_format_combo.currentIndexChanged.connect(self._update_controls_state)
        self.format_quality_slider.valueChanged.connect(
            lambda val: self.format_quality_value_label.setText(str(val))
        )
        self.resize_checkbox.toggled.connect(self._update_controls_state)

        self.browse_output_btn.clicked.connect(self._on_browse_output)
        self.output_dir_edit.textEdited.connect(self._on_output_dir_edited)

        self.start_btn.clicked.connect(self.start_conversion)
        self.cancel_btn.clicked.connect(self.cancel_conversion)
        self.open_output_btn.clicked.connect(self._on_open_output_folder)

    def _on_output_dir_edited(self, text: str) -> None:
        self._custom_output_dir = bool(text.strip())

    def _update_default_output_dir(self) -> None:
        if self._custom_output_dir:
            return
        paths = self.get_image_paths()
        if paths:
            default_dir = paths[0].parent / "converted_output"
            self.output_dir_edit.setText(str(default_dir))
        else:
            self.output_dir_edit.clear()

    def _on_add_images_clicked(self) -> None:
        ext_globs = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_EXTENSIONS))
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Chọn ảnh để chuyển đổi",
            "",
            f"Tệp ảnh ({ext_globs});;Tất cả tệp (*.*)",
        )
        if files:
            self.add_paths([Path(f) for f in files])

    def _on_browse_output(self) -> None:
        initial = self.output_dir_edit.text().strip() or ""
        chosen = QFileDialog.getExistingDirectory(self, "Chọn thư mục lưu kết quả", initial)
        if chosen:
            self._custom_output_dir = True
            self.output_dir_edit.setText(chosen)

    def add_paths(self, inputs: Sequence[Path]) -> int:
        """Add files/folders recursively to the image list, deduplicating existing entries."""
        existing = self.get_image_paths()
        new_paths = collect_image_paths(inputs, existing=existing)
        for path in new_paths:
            meta = read_image_metadata(path)
            if meta.error:
                text = f"{path.name}  |  LỖI ({format_file_size(meta.size_bytes)})  —  {meta.error}"
                item = QListWidgetItem(text)
                item.setForeground(QColor("#f87171"))
            else:
                text = (
                    f"{path.name}  |  {meta.format_name}  |  "
                    f"{meta.width}×{meta.height} px  |  {format_file_size(meta.size_bytes)}"
                )
                item = QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            item.setToolTip(str(path))
            self.image_list.addItem(item)

        self._update_default_output_dir()
        self._update_controls_state()
        return len(new_paths)

    def get_image_paths(self) -> list[Path]:
        """Return ordered image Paths currently in the list widget."""
        result: list[Path] = []
        for idx in range(self.image_list.count()):
            item = self.image_list.item(idx)
            raw = item.data(Qt.ItemDataRole.UserRole)
            if raw:
                result.append(Path(str(raw)))
        return result

    def _on_remove_selected(self) -> None:
        selected = self.image_list.selectedItems()
        for item in selected:
            row = self.image_list.row(item)
            self.image_list.takeItem(row)
        self._update_default_output_dir()
        self._update_controls_state()

    def clear_images(self) -> None:
        """Remove all items from the image list."""
        self.image_list.clear()
        self._update_default_output_dir()
        self._update_controls_state()

    def move_selected_up(self) -> None:
        """Move selected rows up by one position."""
        rows = sorted(self.image_list.row(item) for item in self.image_list.selectedItems())
        if not rows or rows[0] == 0:
            return
        for row in rows:
            item = self.image_list.takeItem(row)
            self.image_list.insertItem(row - 1, item)
            item.setSelected(True)
        self._update_default_output_dir()

    def move_selected_down(self) -> None:
        """Move selected rows down by one position."""
        rows = sorted(
            (self.image_list.row(item) for item in self.image_list.selectedItems()),
            reverse=True,
        )
        if not rows or rows[0] >= self.image_list.count() - 1:
            return
        for row in rows:
            item = self.image_list.takeItem(row)
            self.image_list.insertItem(row + 1, item)
            item.setSelected(True)
        self._update_default_output_dir()

    def _update_controls_state(self) -> None:
        running = self._worker is not None and self._worker.isRunning()
        count = self.image_list.count()
        has_selection = bool(self.image_list.selectedItems())

        self.count_label.setText(f"{count} ảnh")
        self.add_btn.setEnabled(not running)
        self.remove_selected_btn.setEnabled(not running and has_selection)
        self.clear_all_btn.setEnabled(not running and count > 0)
        self.move_up_btn.setEnabled(not running and has_selection)
        self.move_down_btn.setEnabled(not running and has_selection)
        self.image_list.setEnabled(not running)
        self.tabs.setEnabled(not running)
        self.output_dir_edit.setEnabled(not running)
        self.browse_output_btn.setEnabled(not running)
        self.overwrite_checkbox.setEnabled(not running)

        self.merged_name_edit.setEnabled(not running and self.pdf_merge_radio.isChecked())
        self.pdf_jpeg_spin.setEnabled(not running and self.pdf_jpeg_radio.isChecked())

        fmt = str(self.target_format_combo.currentData() or "JPG").upper()
        self.format_quality_slider.setEnabled(not running and fmt in ("JPG", "WEBP"))
        self.max_width_spin.setEnabled(not running and self.resize_checkbox.isChecked())

        self.start_btn.setEnabled(not running and count > 0)
        self.cancel_btn.setEnabled(running)
        can_open = (
            not running
            and self._last_output_dir is not None
            and self._last_output_dir.exists()
        )
        self.open_output_btn.setEnabled(can_open)

    def build_current_options(self) -> PdfOptions | ConvertFormatOptions:
        """Construct conversion options from current UI state."""
        paths = self.get_image_paths()
        out_text = self.output_dir_edit.text().strip()
        if out_text:
            output_dir = Path(out_text)
        elif paths:
            output_dir = paths[0].parent / "converted_output"
        else:
            output_dir = Path.cwd() / "converted_output"

        overwrite = self.overwrite_checkbox.isChecked()
        if self.tabs.currentIndex() == 0:
            mode = PdfMode.MERGE_SINGLE if self.pdf_merge_radio.isChecked() else PdfMode.ONE_PER_IMAGE
            page_size = self.page_size_combo.currentData()
            quality_mode = (
                PdfQuality.JPEG if self.pdf_jpeg_radio.isChecked() else PdfQuality.LOSSLESS
            )
            return PdfOptions(
                mode=mode,
                output_dir=output_dir,
                merged_filename=self.merged_name_edit.text().strip() or "merged.pdf",
                page_size=page_size if isinstance(page_size, PageSize) else PageSize.AUTO,
                quality_mode=quality_mode,
                jpeg_quality=self.pdf_jpeg_spin.value(),
                overwrite=overwrite,
            )

        return ConvertFormatOptions(
            output_dir=output_dir,
            target_format=str(self.target_format_combo.currentData() or "JPG"),
            quality=self.format_quality_slider.value(),
            resize_enabled=self.resize_checkbox.isChecked(),
            max_width=self.max_width_spin.value(),
            overwrite=overwrite,
        )

    def start_conversion(self) -> None:
        """Start background worker conversion for the current image queue."""
        if self._worker is not None and self._worker.isRunning():
            return
        paths = self.get_image_paths()
        if not paths:
            QMessageBox.information(self, "Thông báo", "Vui lòng thêm ít nhất một ảnh.")
            return

        options = self.build_current_options()
        self._last_output_dir = options.output_dir
        self.log_box.clear()
        self.progress_bar.setRange(0, len(paths))
        self.progress_bar.setValue(0)
        self.status_label.setText("Đang khởi chạy...")
        self.append_log(f"Bắt đầu xử lý {len(paths)} ảnh -> {options.output_dir}")

        self._worker = ConvertWorker(paths=paths, options=options, parent=self)
        self._worker.progress.connect(self._on_worker_progress)
        self._worker.log_message.connect(self.append_log)
        self._worker.finished_batch.connect(self._on_worker_finished)
        self._worker.start()
        self._update_controls_state()

    def cancel_conversion(self) -> None:
        """Request cancellation of the active worker."""
        if self._worker is not None and self._worker.isRunning():
            self.status_label.setText("Đang hủy...")
            self.cancel_btn.setEnabled(False)
            self._worker.cancel()

    def _on_worker_progress(self, current: int, total: int, label: str) -> None:
        self.progress_bar.setRange(0, max(1, total))
        self.progress_bar.setValue(current)
        self.status_label.setText(f"{current}/{total}: {label}")

    def append_log(self, message: str) -> None:
        """Append a line to the log box."""
        self.log_box.appendPlainText(message)

    def _on_worker_finished(self, result: BatchResult) -> None:
        if self._worker is not None:
            self._worker.wait(2000)
            self._worker.deleteLater()
            self._worker = None

        if result.cancelled:
            self.status_label.setText(
                f"Đã hủy. Thành công: {result.succeeded}, lỗi: {result.failed}."
            )
        else:
            self.progress_bar.setValue(self.progress_bar.maximum())
            self.status_label.setText(
                f"Hoàn tất: {result.succeeded} thành công, {result.failed} lỗi, "
                f"{len(result.output_files)} tệp đầu ra."
            )
        self._update_controls_state()

    def _on_open_output_folder(self) -> None:
        target = self._last_output_dir
        if target is None or not target.exists():
            text = self.output_dir_edit.text().strip()
            target = Path(text) if text else None
        if target is not None and target.exists():
            if sys.platform == "win32":
                os.startfile(str(target))  # type: ignore[attr-defined]
            else:
                logger.info("Output directory: %s", target)

    def closeEvent(self, event) -> None:
        if self._worker is not None and self._worker.isRunning():
            self._worker.cancel()
            self._worker.wait(5000)
        super().closeEvent(event)
