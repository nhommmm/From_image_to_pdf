"""Comprehensive unit tests for core.converter and offline/layer constraints."""

from __future__ import annotations

import ast
from pathlib import Path

import img2pdf
import pikepdf
from PIL import Image, ImageDraw
import pytest

from core.converter import (
    ConvertFormatOptions,
    PageSize,
    PdfMode,
    PdfOptions,
    PdfQuality,
    collect_image_paths,
    convert_images_format,
    convert_images_to_pdf,
    read_image_metadata,
)


def _make_rgba_transparent_png(path: Path, size: tuple[int, int] = (80, 60)) -> Path:
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.rectangle((15, 15, size[0] - 15, size[1] - 15), fill=(30, 120, 220, 255))
    img.save(path, format="PNG")
    return path


def test_rgba_png_to_jpg_and_pdf(tmp_path: Path) -> None:
    src = _make_rgba_transparent_png(tmp_path / "alpha.png")
    out_dir = tmp_path / "out"

    jpg_res = convert_images_format(
        [src],
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG", quality=90),
    )
    assert jpg_res.succeeded == 1
    assert jpg_res.failed == 0
    jpg_path = jpg_res.output_files[0]
    with Image.open(jpg_path) as out_img:
        assert out_img.mode == "RGB"
        # Corner was transparent -> must be composited onto white
        corner = out_img.getpixel((0, 0))
        assert all(c >= 250 for c in corner)

    pdf_res = convert_images_to_pdf(
        [src],
        PdfOptions(mode=PdfMode.ONE_PER_IMAGE, output_dir=out_dir),
    )
    assert pdf_res.succeeded == 1
    assert pdf_res.failed == 0
    with pikepdf.open(pdf_res.output_files[0]) as pdf:
        assert len(pdf.pages) == 1


def test_exif_orientation_6_transposed(tmp_path: Path) -> None:
    src = tmp_path / "orient6.jpg"
    img = Image.new("RGB", (120, 60), (200, 80, 40))
    exif = img.getexif()
    exif[0x0112] = 6
    img.save(src, format="JPEG", exif=exif)

    meta = read_image_metadata(src)
    assert meta.error is None
    assert (meta.width, meta.height) == (60, 120)

    out_dir = tmp_path / "out"
    res = convert_images_format(
        [src],
        ConvertFormatOptions(output_dir=out_dir, target_format="PNG"),
    )
    assert res.succeeded == 1
    with Image.open(res.output_files[0]) as out_img:
        assert out_img.size == (60, 120)


def test_palette_and_cmyk_modes_to_jpg_and_pdf(tmp_path: Path) -> None:
    p_opaque = tmp_path / "palette.png"
    Image.new("RGB", (50, 40), (10, 180, 90)).convert("P").save(p_opaque, format="PNG")

    p_trans = tmp_path / "palette_trans.png"
    rgba = Image.new("RGBA", (50, 40), (0, 0, 0, 0))
    ImageDraw.Draw(rgba).rectangle((10, 10, 40, 30), fill=(255, 0, 0, 255))
    rgba.convert("P", palette=Image.Palette.ADAPTIVE).save(p_trans, format="PNG", transparency=0)

    cmyk_jpg = tmp_path / "cmyk.jpg"
    Image.new("CMYK", (60, 50), (0, 200, 150, 10)).save(cmyk_jpg, format="JPEG")

    out_dir = tmp_path / "out"
    fmt_res = convert_images_format(
        [p_opaque, p_trans, cmyk_jpg],
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG"),
    )
    assert fmt_res.succeeded == 3
    assert fmt_res.failed == 0
    for out_file in fmt_res.output_files:
        with Image.open(out_file) as converted:
            assert converted.mode == "RGB"

    pdf_res = convert_images_to_pdf(
        [p_opaque, p_trans, cmyk_jpg],
        PdfOptions(mode=PdfMode.MERGE_SINGLE, output_dir=out_dir, merged_filename="modes.pdf"),
    )
    assert pdf_res.succeeded == 3
    assert pdf_res.failed == 0
    with pikepdf.open(pdf_res.output_files[0]) as pdf:
        assert len(pdf.pages) == 3


def test_vietnamese_filename_webp_ico_and_a4_pdf(tmp_path: Path) -> None:
    vn_img = tmp_path / "tài_liệu_thử_nghiệm.png"
    Image.new("RGBA", (400, 300), (40, 90, 200, 255)).save(vn_img, format="PNG")
    img2 = tmp_path / "ảnh số 2 (đặc biệt).jpg"
    Image.new("RGB", (300, 450), (220, 120, 40)).save(img2, format="JPEG")

    out_dir = tmp_path / "đầu_ra_tiếng_việt"

    webp_res = convert_images_format(
        [vn_img],
        ConvertFormatOptions(output_dir=out_dir, target_format="WEBP", quality=85),
    )
    assert webp_res.succeeded == 1
    assert webp_res.output_files[0].suffix == ".webp"
    assert "tài_liệu_thử_nghiệm" in webp_res.output_files[0].name

    ico_res = convert_images_format(
        [vn_img],
        ConvertFormatOptions(output_dir=out_dir, target_format="ICO"),
    )
    assert ico_res.succeeded == 1
    with Image.open(ico_res.output_files[0]) as ico_img:
        assert max(ico_img.size) <= 256
        # 400x300 aspect ratio 4:3 -> 256x192
        assert ico_img.size == (256, 192)

    a4_portrait_res = convert_images_to_pdf(
        [vn_img, img2],
        PdfOptions(
            mode=PdfMode.MERGE_SINGLE,
            output_dir=out_dir,
            merged_filename="báo_cáo_a4.pdf",
            page_size=PageSize.A4_PORTRAIT,
            quality_mode=PdfQuality.JPEG,
            jpeg_quality=85,
        ),
    )
    assert a4_portrait_res.succeeded == 2
    assert len(a4_portrait_res.output_files) == 1
    expected_w = img2pdf.mm_to_pt(210)
    expected_h = img2pdf.mm_to_pt(297)
    with pikepdf.open(a4_portrait_res.output_files[0]) as pdf:
        assert len(pdf.pages) == 2
        for page in pdf.pages:
            box = [float(x) for x in page.MediaBox]
            assert abs((box[2] - box[0]) - expected_w) < 1.0
            assert abs((box[3] - box[1]) - expected_h) < 1.0

    a4_landscape_res = convert_images_to_pdf(
        [vn_img],
        PdfOptions(
            mode=PdfMode.ONE_PER_IMAGE,
            output_dir=out_dir,
            page_size=PageSize.A4_LANDSCAPE,
        ),
    )
    assert a4_landscape_res.succeeded == 1
    with pikepdf.open(a4_landscape_res.output_files[0]) as pdf:
        box = [float(x) for x in pdf.pages[0].MediaBox]
        assert abs((box[2] - box[0]) - expected_h) < 1.0
        assert abs((box[3] - box[1]) - expected_w) < 1.0


def test_animated_gif_to_jpg_and_pdf(tmp_path: Path) -> None:
    gif_path = tmp_path / "anim.gif"
    f1 = Image.new("RGB", (64, 48), (255, 0, 0))
    f2 = Image.new("RGB", (64, 48), (0, 255, 0))
    f1.save(gif_path, format="GIF", save_all=True, append_images=[f2], duration=100, loop=0)

    out_dir = tmp_path / "out"
    jpg_res = convert_images_format(
        [gif_path],
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG"),
    )
    assert jpg_res.succeeded == 1
    with Image.open(jpg_res.output_files[0]) as out_img:
        assert out_img.mode == "RGB"
        r, g, b = out_img.getpixel((10, 10))
        assert r > 200 and g < 50

    pdf_res = convert_images_to_pdf(
        [gif_path],
        PdfOptions(mode=PdfMode.ONE_PER_IMAGE, output_dir=out_dir),
    )
    assert pdf_res.succeeded == 1
    with pikepdf.open(pdf_res.output_files[0]) as pdf:
        assert len(pdf.pages) == 1


def test_corrupt_file_in_batch_and_zero_valid_pdf(tmp_path: Path) -> None:
    good = tmp_path / "good.png"
    Image.new("RGB", (40, 40), (10, 20, 30)).save(good, format="PNG")
    corrupt = tmp_path / "broken.png"
    corrupt.write_bytes(b"this is definitely not a valid png file 12345")

    meta_bad = read_image_metadata(corrupt)
    assert meta_bad.error is not None

    out_dir = tmp_path / "out"
    fmt_res = convert_images_format(
        [good, corrupt],
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG"),
    )
    assert fmt_res.succeeded == 1
    assert fmt_res.failed == 1
    assert len(fmt_res.output_files) == 1

    merge_res = convert_images_to_pdf(
        [good, corrupt],
        PdfOptions(mode=PdfMode.MERGE_SINGLE, output_dir=out_dir, merged_filename="partial.pdf"),
    )
    assert merge_res.succeeded == 1
    assert merge_res.failed == 1
    assert len(merge_res.output_files) == 1
    with pikepdf.open(merge_res.output_files[0]) as pdf:
        assert len(pdf.pages) == 1

    zero_dir = tmp_path / "zero_out"
    zero_res = convert_images_to_pdf(
        [corrupt],
        PdfOptions(mode=PdfMode.MERGE_SINGLE, output_dir=zero_dir, merged_filename="empty.pdf"),
    )
    assert zero_res.succeeded == 0
    assert zero_res.failed == 1
    assert zero_res.output_files == []
    assert not (zero_dir / "empty.pdf").exists()


def test_decompression_bomb_handled_per_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    big = tmp_path / "bomb.png"
    Image.new("RGB", (50, 50), (100, 150, 200)).save(big, format="PNG")
    small = tmp_path / "tiny.png"
    Image.new("RGB", (8, 8), (50, 100, 150)).save(small, format="PNG")

    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 100)

    meta = read_image_metadata(big)
    assert meta.error is not None

    out_dir = tmp_path / "out"
    res = convert_images_format(
        [big, small],
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG"),
    )
    assert res.succeeded == 1
    assert res.failed == 1
    assert res.output_files[0].stem == "tiny"


def test_collision_rename_overwrite_and_same_stem_batch(tmp_path: Path) -> None:
    a_png = tmp_path / "a.png"
    a_jpg = tmp_path / "a.jpg"
    Image.new("RGB", (30, 30), (255, 0, 0)).save(a_png, format="PNG")
    Image.new("RGB", (30, 30), (0, 0, 255)).save(a_jpg, format="JPEG")

    out_dir = tmp_path / "out"
    # First batch: a.png + a.jpg -> a.pdf and a_1.pdf
    res1 = convert_images_to_pdf(
        [a_png, a_jpg],
        PdfOptions(mode=PdfMode.ONE_PER_IMAGE, output_dir=out_dir, overwrite=False),
    )
    assert [p.name for p in res1.output_files] == ["a.pdf", "a_1.pdf"]

    # Second batch with overwrite=False -> a_2.pdf
    res2 = convert_images_to_pdf(
        [a_png],
        PdfOptions(mode=PdfMode.ONE_PER_IMAGE, output_dir=out_dir, overwrite=False),
    )
    assert [p.name for p in res2.output_files] == ["a_2.pdf"]

    # Third batch with overwrite=True -> overwrites a.pdf, and a.jpg still reserves a_1.pdf
    res3 = convert_images_to_pdf(
        [a_png, a_jpg],
        PdfOptions(mode=PdfMode.ONE_PER_IMAGE, output_dir=out_dir, overwrite=True),
    )
    assert [p.name for p in res3.output_files] == ["a.pdf", "a_1.pdf"]


def test_cancel_mid_batch_leaves_no_partial_files(tmp_path: Path) -> None:
    imgs = []
    for i in range(4):
        p = tmp_path / f"img_{i}.png"
        Image.new("RGB", (40, 40), (i * 50, 100, 150)).save(p, format="PNG")
        imgs.append(p)

    out_dir = tmp_path / "out"
    calls = 0

    def _cancel_after_one() -> bool:
        nonlocal calls
        calls += 1
        return calls > 2

    res = convert_images_format(
        imgs,
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG"),
        is_cancelled=_cancel_after_one,
    )
    assert res.cancelled is True
    assert res.succeeded == 1
    leftovers = list(out_dir.glob(".tmp_*"))
    assert leftovers == []


def test_resize_downscale_only_no_upscale(tmp_path: Path) -> None:
    large = tmp_path / "large.png"
    small = tmp_path / "small.png"
    Image.new("RGB", (400, 200), (10, 20, 30)).save(large, format="PNG")
    Image.new("RGB", (100, 80), (40, 50, 60)).save(small, format="PNG")

    out_dir = tmp_path / "out"
    res = convert_images_format(
        [large, small],
        ConvertFormatOptions(
            output_dir=out_dir,
            target_format="PNG",
            resize_enabled=True,
            max_width=200,
        ),
    )
    assert res.succeeded == 2
    with Image.open(out_dir / "large.png") as l_img:
        assert l_img.size == (200, 100)
    with Image.open(out_dir / "small.png") as s_img:
        assert s_img.size == (100, 80)


def test_collect_image_paths_recursive_and_deduplicated(tmp_path: Path) -> None:
    sub = tmp_path / "nested"
    sub.mkdir()
    p1 = tmp_path / "one.png"
    p2 = sub / "two.JPG"
    ignored = sub / "notes.txt"
    Image.new("RGB", (10, 10)).save(p1)
    Image.new("RGB", (10, 10)).save(p2)
    ignored.write_text("hello", encoding="utf-8")

    found = collect_image_paths([tmp_path, p1], existing=[p1])
    assert found == [p2]


def test_heic_roundtrip_if_supported(tmp_path: Path) -> None:
    pillow_heif = pytest.importorskip("pillow_heif")
    heic_path = tmp_path / "sample.heic"
    src = Image.new("RGB", (64, 48), (120, 180, 240))
    try:
        heif_file = pillow_heif.from_pillow(src)
        heif_file.save(heic_path)
    except Exception as exc:
        pytest.skip(f"pillow-heif build does not support HEIC encoding: {exc}")

    out_dir = tmp_path / "out"
    fmt_res = convert_images_format(
        [heic_path],
        ConvertFormatOptions(output_dir=out_dir, target_format="JPG"),
    )
    assert fmt_res.succeeded == 1

    pdf_res = convert_images_to_pdf(
        [heic_path],
        PdfOptions(mode=PdfMode.ONE_PER_IMAGE, output_dir=out_dir),
    )
    assert pdf_res.succeeded == 1


def test_offline_no_network_imports_and_core_no_pyside6(project_root: Path) -> None:
    forbidden_network = {
        "requests",
        "urllib",
        "urllib3",
        "httpx",
        "aiohttp",
        "socket",
        "http",
        "ftplib",
        "smtplib",
        "telnetlib",
        "xmlrpc",
        "ssl",
        "webbrowser",
    }
    forbidden_qt_network = {
        "QtNetwork",
        "QtWebEngineCore",
        "QtWebEngineWidgets",
        "QtWebEngineQuick",
    }

    target_files: list[Path] = []
    main_py = project_root / "main.py"
    if main_py.exists():
        target_files.append(main_py)
    for folder in ("core", "workers", "ui"):
        dir_path = project_root / folder
        if dir_path.exists():
            target_files.extend(sorted(dir_path.rglob("*.py")))

    assert target_files, "Expected at least core/*.py to be present"

    for py_file in target_files:
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        is_core = (project_root / "core") in py_file.parents

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    assert top not in forbidden_network, f"Forbidden import {alias.name} in {py_file}"
                    assert not any(
                        alias.name.startswith(f"PySide6.{qt_mod}") for qt_mod in forbidden_qt_network
                    ), f"Forbidden Qt network import {alias.name} in {py_file}"
                    if is_core:
                        assert top != "PySide6", f"core/ must not import PySide6 ({py_file})"
            elif isinstance(node, ast.ImportFrom):
                module = node.module or ""
                top = module.split(".")[0]
                assert top not in forbidden_network, f"Forbidden import from {module} in {py_file}"
                if module == "PySide6":
                    for alias in node.names:
                        assert alias.name not in forbidden_qt_network, (
                            f"Forbidden Qt network import PySide6.{alias.name} in {py_file}"
                        )
                elif module.startswith("PySide6."):
                    sub = module.split(".", 1)[1].split(".")[0]
                    assert sub not in forbidden_qt_network, (
                        f"Forbidden Qt network import {module} in {py_file}"
                    )
                if is_core:
                    assert top != "PySide6", f"core/ must not import PySide6 ({py_file})"
