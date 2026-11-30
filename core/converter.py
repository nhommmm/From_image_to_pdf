"""Pure offline image-to-PDF and batch image format conversion logic."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
import logging
import os
from pathlib import Path
import tempfile
from typing import Callable, Sequence
import warnings

import img2pdf
from PIL import Image, ImageOps, UnidentifiedImageError

logger = logging.getLogger(__name__)

try:
    import pillow_heif

    pillow_heif.register_heif_opener()
    HEIF_SUPPORTED = True
except ImportError:
    HEIF_SUPPORTED = False

SUPPORTED_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".webp",
        ".bmp",
        ".tif",
        ".tiff",
        ".gif",
        ".ico",
        ".heic",
        ".heif",
    }
)

FORMAT_SPECS: dict[str, tuple[str, str, bool]] = {
    "JPG": ("JPEG", ".jpg", False),
    "JPEG": ("JPEG", ".jpg", False),
    "PNG": ("PNG", ".png", True),
    "WEBP": ("WEBP", ".webp", True),
    "BMP": ("BMP", ".bmp", False),
    "TIFF": ("TIFF", ".tiff", True),
    "ICO": ("ICO", ".ico", True),
}

ProgressCallback = Callable[[int, int, str], None]
LogCallback = Callable[[str], None]
CancelCallback = Callable[[], bool]


class PageSize(str, Enum):
    """Supported PDF page sizing options."""

    AUTO = "auto"
    A4_PORTRAIT = "a4_portrait"
    A4_LANDSCAPE = "a4_landscape"


class PdfMode(str, Enum):
    """Output PDF grouping mode."""

    MERGE_SINGLE = "merge_single"
    ONE_PER_IMAGE = "one_per_image"


class PdfQuality(str, Enum):
    """Compression mode for PDF generation."""

    LOSSLESS = "lossless"
    JPEG = "jpeg"


@dataclass(slots=True)
class ImageMetadata:
    """Lightweight image metadata read without decoding pixel buffers."""

    path: Path
    format_name: str
    width: int
    height: int
    size_bytes: int
    error: str | None = None


@dataclass(slots=True)
class FileResult:
    """Result for a single processed input or output operation."""

    source: Path
    output: Path | None
    success: bool
    message: str
    cancelled: bool = False


@dataclass(slots=True)
class BatchResult:
    """Summary of a batch conversion run."""

    results: list[FileResult]
    output_files: list[Path]
    cancelled: bool
    succeeded: int
    failed: int


@dataclass(slots=True)
class PdfOptions:
    """Options for converting images into PDF(s)."""

    mode: PdfMode
    output_dir: Path
    merged_filename: str = "merged.pdf"
    page_size: PageSize = PageSize.AUTO
    quality_mode: PdfQuality = PdfQuality.LOSSLESS
    jpeg_quality: int = 85
    overwrite: bool = False


@dataclass(slots=True)
class ConvertFormatOptions:
    """Options for batch image format conversion."""

    output_dir: Path
    target_format: str = "JPG"
    quality: int = 90
    resize_enabled: bool = False
    max_width: int = 1920
    overwrite: bool = False


def _norm_key(path: Path) -> str:
    """Return a normalized case-insensitive key for path deduplication."""
    return os.path.normcase(str(path.resolve(strict=False)))


def format_file_size(size_bytes: int) -> str:
    """Format byte size into human-readable B, KB, or MB."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    if size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    return f"{size_bytes / (1024 * 1024):.2f} MB"


def collect_image_paths(
    inputs: Sequence[Path],
    existing: Sequence[Path] = (),
) -> list[Path]:
    """Expand files and directories recursively into deduplicated supported image paths."""
    seen: set[str] = {_norm_key(Path(p)) for p in existing}
    collected: list[Path] = []

    def _maybe_add(candidate: Path) -> None:
        if not candidate.is_file():
            return
        if candidate.suffix.lower() not in SUPPORTED_EXTENSIONS:
            return
        key = _norm_key(candidate)
        if key in seen:
            return
        seen.add(key)
        collected.append(candidate)

    for raw in inputs:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*"), key=lambda p: str(p).lower()):
                _maybe_add(child)
        else:
            _maybe_add(path)

    return collected


def read_image_metadata(path: Path) -> ImageMetadata:
    """Read image dimensions, format, and size without loading full pixel data."""
    p = Path(path)
    try:
        size_bytes = p.stat().st_size
    except OSError as exc:
        return ImageMetadata(
            path=p,
            format_name="ERR",
            width=0,
            height=0,
            size_bytes=0,
            error=str(exc),
        )

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(p) as img:
                width, height = img.size
                fmt = (img.format or p.suffix.lstrip(".") or "?").upper()
                try:
                    orientation = img.getexif().get(0x0112)
                except Exception:
                    orientation = None
                if orientation in (5, 6, 7, 8):
                    width, height = height, width
        return ImageMetadata(
            path=p,
            format_name=fmt,
            width=width,
            height=height,
            size_bytes=size_bytes,
            error=None,
        )
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        ValueError,
        Exception,
    ) as exc:
        logger.warning("Failed to read metadata for %s: %s", p, exc)
        return ImageMetadata(
            path=p,
            format_name="ERR",
            width=0,
            height=0,
            size_bytes=size_bytes,
            error=str(exc),
        )


def reserve_output_path(
    output_dir: Path,
    stem: str,
    ext: str,
    overwrite: bool,
    reserved: set[str],
) -> Path:
    """Reserve a collision-free output path within a batch run."""
    normalized_ext = ext if ext.startswith(".") else f".{ext}"
    clean_stem = stem.strip() or "output"

    index = 0
    while True:
        suffix = "" if index == 0 else f"_{index}"
        candidate = output_dir / f"{clean_stem}{suffix}{normalized_ext}"
        key = _norm_key(candidate)
        in_batch = key in reserved
        on_disk = (not overwrite) and candidate.exists()
        if not in_batch and not on_disk:
            reserved.add(key)
            return candidate
        index += 1


def normalize_image(img: Image.Image, allow_alpha: bool = False) -> Image.Image:
    """Normalize frame index, EXIF orientation, and color mode for safe export."""
    if getattr(img, "is_animated", False) or getattr(img, "n_frames", 1) > 1:
        img.seek(0)

    transposed = ImageOps.exif_transpose(img)
    has_transparency = (
        transposed.mode in ("RGBA", "LA", "PA")
        or "transparency" in transposed.info
    )

    if not allow_alpha:
        if has_transparency:
            rgba = transposed.convert("RGBA")
            background = Image.new("RGB", rgba.size, (255, 255, 255))
            background.paste(rgba, mask=rgba.getchannel("A"))
            return background
        if transposed.mode not in ("RGB", "L"):
            return transposed.convert("RGB")
        return transposed.copy()

    if transposed.mode == "P" and "transparency" in transposed.info:
        return transposed.convert("RGBA")
    if transposed.mode == "PA":
        return transposed.convert("RGBA")
    if transposed.mode not in ("RGB", "RGBA", "L", "LA"):
        return transposed.convert("RGB")
    return transposed.copy()


def _open_and_normalize(path: Path, allow_alpha: bool) -> Image.Image:
    """Open an image safely with bomb protection, load pixels, and normalize."""
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(path) as raw:
            if getattr(raw, "is_animated", False) or getattr(raw, "n_frames", 1) > 1:
                raw.seek(0)
            raw.load()
            return normalize_image(raw, allow_alpha=allow_alpha)


def _atomic_write_bytes(target: Path, data: bytes) -> None:
    """Write bytes atomically via a temporary file in target's directory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=target.parent,
            prefix=".tmp_",
            suffix=target.suffix,
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, target)
        tmp_path = None
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _atomic_save_image(
    target: Path,
    img: Image.Image,
    pillow_format: str,
    save_kwargs: dict[str, object],
) -> None:
    """Save a Pillow image atomically via a temporary file in target's directory."""
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=target.parent,
            prefix=".tmp_",
            suffix=target.suffix,
            delete=False,
        ) as handle:
            tmp_path = Path(handle.name)
        img.save(tmp_path, format=pillow_format, **save_kwargs)
        os.replace(tmp_path, target)
        tmp_path = None
    finally:
        if tmp_path is not None and tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _build_layout_fun(page_size: PageSize) -> object | None:
    """Return img2pdf layout function for the requested PDF page size."""
    if page_size == PageSize.AUTO:
        return None
    if page_size == PageSize.A4_PORTRAIT:
        pagesize = (img2pdf.mm_to_pt(210), img2pdf.mm_to_pt(297))
        return img2pdf.get_layout_fun(pagesize)
    if page_size == PageSize.A4_LANDSCAPE:
        pagesize = (img2pdf.mm_to_pt(297), img2pdf.mm_to_pt(210))
        return img2pdf.get_layout_fun(pagesize)
    return None


def _emit_log(log_cb: LogCallback | None, message: str) -> None:
    """Log to Python logger and forward to UI/caller callback if provided."""
    logger.info(message)
    if log_cb is not None:
        log_cb(message)


def _emit_progress(
    progress_cb: ProgressCallback | None,
    current: int,
    total: int,
    label: str,
) -> None:
    if progress_cb is not None:
        progress_cb(current, total, label)


def _prepare_temp_image_for_pdf(
    src: Path,
    temp_dir: Path,
    index: int,
    quality_mode: PdfQuality,
    jpeg_quality: int,
) -> Path:
    """Normalize source image to a temporary disk file for low-RAM img2pdf conversion."""
    img = _open_and_normalize(src, allow_alpha=False)
    try:
        if quality_mode == PdfQuality.JPEG:
            q = max(60, min(95, int(jpeg_quality)))
            temp_out = temp_dir / f"page_{index:05d}.jpg"
            img.save(temp_out, format="JPEG", quality=q, optimize=True)
        else:
            temp_out = temp_dir / f"page_{index:05d}.png"
            img.save(temp_out, format="PNG")
        return temp_out
    finally:
        img.close()


def convert_images_to_pdf(
    paths: Sequence[Path],
    options: PdfOptions,
    progress_cb: ProgressCallback | None = None,
    log_cb: LogCallback | None = None,
    is_cancelled: CancelCallback | None = None,
) -> BatchResult:
    """Convert a sequence of image paths into a merged PDF or per-image PDFs."""
    source_paths = [Path(p) for p in paths]
    total = len(source_paths)
    results: list[FileResult] = []
    output_files: list[Path] = []
    cancelled = False

    if total == 0:
        _emit_log(log_cb, "Không có ảnh nào để chuyển đổi.")
        return BatchResult(results=[], output_files=[], cancelled=False, succeeded=0, failed=0)

    options.output_dir.mkdir(parents=True, exist_ok=True)
    layout_fun = _build_layout_fun(options.page_size)
    reserved: set[str] = set()

    with tempfile.TemporaryDirectory(prefix="from_nhom_pdf_") as tmp_dir_str:
        tmp_dir = Path(tmp_dir_str)

        if options.mode == PdfMode.MERGE_SINGLE:
            prepared_paths: list[Path] = []
            valid_sources: list[Path] = []

            for idx, src in enumerate(source_paths, start=1):
                if is_cancelled is not None and is_cancelled():
                    cancelled = True
                    _emit_log(log_cb, "Đã hủy tiến trình chuyển đổi PDF.")
                    break

                _emit_progress(progress_cb, idx - 1, total, f"Đang xử lý {src.name}...")
                try:
                    prepared = _prepare_temp_image_for_pdf(
                        src=src,
                        temp_dir=tmp_dir,
                        index=idx,
                        quality_mode=options.quality_mode,
                        jpeg_quality=options.jpeg_quality,
                    )
                    prepared_paths.append(prepared)
                    valid_sources.append(src)
                    _emit_log(log_cb, f"[OK] Đã chuẩn bị: {src.name}")
                except (
                    Image.DecompressionBombError,
                    Image.DecompressionBombWarning,
                    UnidentifiedImageError,
                    OSError,
                    ValueError,
                    Exception,
                ) as exc:
                    msg = f"Bỏ qua {src.name}: {exc}"
                    logger.warning(msg)
                    _emit_log(log_cb, f"[LỖI] {msg}")
                    results.append(
                        FileResult(source=src, output=None, success=False, message=str(exc))
                    )
                _emit_progress(progress_cb, idx, total, f"Đã xử lý {src.name}")

            if cancelled:
                return BatchResult(
                    results=results,
                    output_files=[],
                    cancelled=True,
                    succeeded=0,
                    failed=sum(1 for r in results if not r.success),
                )

            if not prepared_paths:
                _emit_log(log_cb, "[LỖI] Không có ảnh hợp lệ nào để tạo file PDF.")
                return BatchResult(
                    results=results,
                    output_files=[],
                    cancelled=False,
                    succeeded=0,
                    failed=len(results),
                )

            raw_name = Path(options.merged_filename).stem or "merged"
            target_pdf = reserve_output_path(
                output_dir=options.output_dir,
                stem=raw_name,
                ext=".pdf",
                overwrite=options.overwrite,
                reserved=reserved,
            )

            if is_cancelled is not None and is_cancelled():
                cancelled = True
                _emit_log(log_cb, "Đã hủy trước khi ghi file PDF.")
                return BatchResult(
                    results=results,
                    output_files=[],
                    cancelled=True,
                    succeeded=0,
                    failed=sum(1 for r in results if not r.success),
                )

            try:
                convert_kwargs: dict[str, object] = {}
                if layout_fun is not None:
                    convert_kwargs["layout_fun"] = layout_fun
                pdf_bytes = img2pdf.convert([str(p) for p in prepared_paths], **convert_kwargs)
                _atomic_write_bytes(target_pdf, pdf_bytes)
                output_files.append(target_pdf)
                for src in valid_sources:
                    results.append(
                        FileResult(
                            source=src,
                            output=target_pdf,
                            success=True,
                            message=f"Đã gộp vào {target_pdf.name}",
                        )
                    )
                _emit_log(
                    log_cb,
                    f"[THÀNH CÔNG] Đã tạo {target_pdf.name} ({len(valid_sources)}/{total} ảnh).",
                )
            except Exception as exc:
                msg = f"Không thể tạo {target_pdf.name}: {exc}"
                logger.exception(msg)
                _emit_log(log_cb, f"[LỖI] {msg}")
                for src in valid_sources:
                    results.append(
                        FileResult(source=src, output=None, success=False, message=str(exc))
                    )
        else:
            for idx, src in enumerate(source_paths, start=1):
                if is_cancelled is not None and is_cancelled():
                    cancelled = True
                    _emit_log(log_cb, "Đã hủy tiến trình chuyển đổi PDF.")
                    break

                _emit_progress(progress_cb, idx - 1, total, f"Đang tạo PDF cho {src.name}...")
                temp_img: Path | None = None
                try:
                    temp_img = _prepare_temp_image_for_pdf(
                        src=src,
                        temp_dir=tmp_dir,
                        index=idx,
                        quality_mode=options.quality_mode,
                        jpeg_quality=options.jpeg_quality,
                    )
                    if is_cancelled is not None and is_cancelled():
                        cancelled = True
                        _emit_log(log_cb, "Đã hủy tiến trình chuyển đổi PDF.")
                        break

                    target_pdf = reserve_output_path(
                        output_dir=options.output_dir,
                        stem=src.stem,
                        ext=".pdf",
                        overwrite=options.overwrite,
                        reserved=reserved,
                    )
                    convert_kwargs = {}
                    if layout_fun is not None:
                        convert_kwargs["layout_fun"] = layout_fun
                    pdf_bytes = img2pdf.convert([str(temp_img)], **convert_kwargs)
                    _atomic_write_bytes(target_pdf, pdf_bytes)
                    output_files.append(target_pdf)
                    results.append(
                        FileResult(
                            source=src,
                            output=target_pdf,
                            success=True,
                            message=f"Đã xuất {target_pdf.name}",
                        )
                    )
                    _emit_log(log_cb, f"[OK] {src.name} -> {target_pdf.name}")
                except (
                    Image.DecompressionBombError,
                    Image.DecompressionBombWarning,
                    UnidentifiedImageError,
                    OSError,
                    ValueError,
                    Exception,
                ) as exc:
                    msg = f"{src.name}: {exc}"
                    logger.warning(msg)
                    _emit_log(log_cb, f"[LỖI] {msg}")
                    results.append(
                        FileResult(source=src, output=None, success=False, message=str(exc))
                    )
                finally:
                    if temp_img is not None and temp_img.exists():
                        try:
                            temp_img.unlink()
                        except OSError:
                            pass

                _emit_progress(progress_cb, idx, total, f"Xong {src.name}")

    succeeded = sum(1 for r in results if r.success)
    failed = sum(1 for r in results if not r.success)
    return BatchResult(
        results=results,
        output_files=output_files,
        cancelled=cancelled,
        succeeded=succeeded,
        failed=failed,
    )


def convert_images_format(
    paths: Sequence[Path],
    options: ConvertFormatOptions,
    progress_cb: ProgressCallback | None = None,
    log_cb: LogCallback | None = None,
    is_cancelled: CancelCallback | None = None,
) -> BatchResult:
    """Batch-convert images to another format with optional downscale-only resize."""
    fmt_key = options.target_format.strip().upper()
    if fmt_key not in FORMAT_SPECS:
        raise ValueError(f"Định dạng đích không được hỗ trợ: {options.target_format}")

    pillow_format, out_ext, allow_alpha = FORMAT_SPECS[fmt_key]
    source_paths = [Path(p) for p in paths]
    total = len(source_paths)
    results: list[FileResult] = []
    output_files: list[Path] = []
    cancelled = False

    if total == 0:
        _emit_log(log_cb, "Không có ảnh nào để chuyển đổi.")
        return BatchResult(results=[], output_files=[], cancelled=False, succeeded=0, failed=0)

    options.output_dir.mkdir(parents=True, exist_ok=True)
    reserved: set[str] = set()
    quality = max(1, min(100, int(options.quality)))

    for idx, src in enumerate(source_paths, start=1):
        if is_cancelled is not None and is_cancelled():
            cancelled = True
            _emit_log(log_cb, "Đã hủy tiến trình chuyển đổi định dạng.")
            break

        _emit_progress(progress_cb, idx - 1, total, f"Đang chuyển {src.name}...")
        img: Image.Image | None = None
        try:
            img = _open_and_normalize(src, allow_alpha=allow_alpha)

            if options.resize_enabled and options.max_width > 0 and img.width > options.max_width:
                new_width = int(options.max_width)
                new_height = max(1, round(img.height * (new_width / img.width)))
                resized = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                img.close()
                img = resized

            save_kwargs: dict[str, object] = {}
            if pillow_format == "ICO":
                if img.width > 256 or img.height > 256:
                    img.thumbnail((256, 256), Image.Resampling.LANCZOS)
                save_kwargs["sizes"] = [(img.width, img.height)]
            elif pillow_format == "JPEG":
                save_kwargs["quality"] = quality
                save_kwargs["optimize"] = True
            elif pillow_format == "WEBP":
                save_kwargs["quality"] = quality

            if is_cancelled is not None and is_cancelled():
                cancelled = True
                _emit_log(log_cb, "Đã hủy tiến trình chuyển đổi định dạng.")
                break

            target_path = reserve_output_path(
                output_dir=options.output_dir,
                stem=src.stem,
                ext=out_ext,
                overwrite=options.overwrite,
                reserved=reserved,
            )
            _atomic_save_image(target_path, img, pillow_format, save_kwargs)
            output_files.append(target_path)
            results.append(
                FileResult(
                    source=src,
                    output=target_path,
                    success=True,
                    message=f"Đã lưu {target_path.name}",
                )
            )
            _emit_log(log_cb, f"[OK] {src.name} -> {target_path.name}")
        except (
            Image.DecompressionBombError,
            Image.DecompressionBombWarning,
            UnidentifiedImageError,
            OSError,
            ValueError,
            Exception,
        ) as exc:
            msg = f"{src.name}: {exc}"
            logger.warning(msg)
            _emit_log(log_cb, f"[LỖI] {msg}")
            results.append(
                FileResult(source=src, output=None, success=False, message=str(exc))
            )
        finally:
            if img is not None:
                img.close()

        _emit_progress(progress_cb, idx, total, f"Xong {src.name}")

    succeeded = sum(1 for r in results if r.success)
    failed = sum(1 for r in results if not r.success)
    return BatchResult(
        results=results,
        output_files=output_files,
        cancelled=cancelled,
        succeeded=succeeded,
        failed=failed,
    )
