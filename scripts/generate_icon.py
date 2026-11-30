"""Generate multi-size Windows icon assets/app_icon.ico for From Nhom To PDF."""

from __future__ import annotations

from pathlib import Path
import struct

from PIL import Image, ImageDraw


ICON_SIZES = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def _draw_thick_line(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    width: int,
    fill: tuple[int, int, int, int],
) -> None:
    """Draw a rounded-cap polyline."""
    if len(pts) < 2:
        return
    draw.line(pts, fill=fill, width=width, joint="curve")
    r = width / 2.0
    for x, y in pts:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def render_icon_master(size: int = 1024) -> Image.Image:
    """Render a crisp 1024x1024 master icon image."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer dark slate-indigo rounded square background
    pad = int(size * 0.05)
    radius = int(size * 0.22)
    draw.rounded_rectangle(
        (pad, pad, size - pad, size - pad),
        radius=radius,
        fill=(24, 34, 56, 255),
        outline=(59, 130, 246, 255),
        width=max(4, int(size * 0.025)),
    )

    # Document sheet with folded top-right corner
    doc_l = int(size * 0.22)
    doc_t = int(size * 0.14)
    doc_r = int(size * 0.78)
    doc_b = int(size * 0.86)
    fold = int(size * 0.16)
    doc_poly = [
        (doc_l, doc_t),
        (doc_r - fold, doc_t),
        (doc_r, doc_t + fold),
        (doc_r, doc_b),
        (doc_l, doc_b),
    ]
    draw.polygon(doc_poly, fill=(244, 247, 252, 255))

    # Folded corner triangle
    fold_poly = [
        (doc_r - fold, doc_t),
        (doc_r - fold, doc_t + fold),
        (doc_r, doc_t + fold),
    ]
    draw.polygon(fold_poly, fill=(203, 213, 225, 255))

    # Minimalist image emblem (sky frame + sun + twin mountains)
    frame_l = int(size * 0.29)
    frame_t = int(size * 0.25)
    frame_r = int(size * 0.71)
    frame_b = int(size * 0.56)
    draw.rounded_rectangle(
        (frame_l, frame_t, frame_r, frame_b),
        radius=int(size * 0.03),
        fill=(219, 234, 254, 255),
    )

    # Sun circle
    sun_r = int(size * 0.045)
    sun_cx = int(size * 0.61)
    sun_cy = int(size * 0.34)
    draw.ellipse(
        (sun_cx - sun_r, sun_cy - sun_r, sun_cx + sun_r, sun_cy + sun_r),
        fill=(245, 158, 11, 255),
    )

    # Mountains
    mtn_back = [
        (frame_l + int(size * 0.02), frame_b - int(size * 0.02)),
        (int(size * 0.43), int(size * 0.36)),
        (int(size * 0.58), frame_b - int(size * 0.02)),
    ]
    draw.polygon(mtn_back, fill=(59, 130, 246, 255))

    mtn_front = [
        (int(size * 0.45), frame_b - int(size * 0.02)),
        (int(size * 0.59), int(size * 0.41)),
        (frame_r - int(size * 0.02), frame_b - int(size * 0.02)),
    ]
    draw.polygon(mtn_front, fill=(37, 99, 235, 255))

    # Coral-red PDF badge across lower half of page
    badge_l = int(size * 0.16)
    badge_t = int(size * 0.60)
    badge_r = int(size * 0.84)
    badge_b = int(size * 0.81)
    draw.rounded_rectangle(
        (badge_l, badge_t, badge_r, badge_b),
        radius=int(size * 0.05),
        fill=(239, 68, 68, 255),
    )

    # Geometric vector "PDF" letters (crisp across all icon sizes, no font dependency)
    stroke = max(4, int(size * 0.028))
    white = (255, 255, 255, 255)
    top_y = size * 0.655
    mid_y = size * 0.705
    bot_y = size * 0.755

    # Letter P
    px = size * 0.295
    pw = size * 0.075
    _draw_thick_line(draw, [(px, bot_y), (px, top_y), (px + pw, top_y), (px + pw, mid_y), (px, mid_y)], stroke, white)

    # Letter D
    dx = size * 0.455
    dw = size * 0.08
    _draw_thick_line(
        draw,
        [
            (dx, top_y),
            (dx, bot_y),
            (dx + dw * 0.72, bot_y),
            (dx + dw, bot_y - size * 0.02),
            (dx + dw, top_y + size * 0.02),
            (dx + dw * 0.72, top_y),
            (dx, top_y),
        ],
        stroke,
        white,
    )

    # Letter F
    fx = size * 0.625
    fw = size * 0.075
    _draw_thick_line(draw, [(fx, bot_y), (fx, top_y), (fx + fw, top_y)], stroke, white)
    _draw_thick_line(draw, [(fx, mid_y), (fx + fw * 0.82, mid_y)], stroke, white)

    return img


def read_ico_sizes(ico_path: Path) -> list[tuple[int, int]]:
    """Parse ICO directory header and return embedded (width, height) pairs."""
    data = ico_path.read_bytes()
    if len(data) < 6:
        raise ValueError("Invalid ICO file: header too short")
    _reserved, ico_type, count = struct.unpack_from("<HHH", data, 0)
    if ico_type != 1:
        raise ValueError(f"Unexpected ICO type: {ico_type}")
    sizes: list[tuple[int, int]] = []
    for idx in range(count):
        offset = 6 + idx * 16
        w, h = struct.unpack_from("<BB", data, offset)
        sizes.append((256 if w == 0 else w, 256 if h == 0 else h))
    return sizes


def generate_app_icon(output_path: Path) -> list[tuple[int, int]]:
    """Generate assets/app_icon.ico and verify all expected sizes are present."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    master = render_icon_master(1024)
    master.save(output_path, format="ICO", sizes=ICON_SIZES)
    return read_ico_sizes(output_path)


def main() -> None:
    project_root = Path(__file__).resolve().parent.parent
    ico_path = project_root / "assets" / "app_icon.ico"
    sizes = generate_app_icon(ico_path)
    print(f"Generated {ico_path} ({ico_path.stat().st_size} bytes) with sizes: {sizes}")


if __name__ == "__main__":
    main()
