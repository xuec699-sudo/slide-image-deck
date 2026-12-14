#!/usr/bin/env python3
"""Package ordered 16:9 PNG slide images into a full-bleed PPTX and contact sheet."""

from __future__ import annotations

import argparse
import math
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.util import Inches


TARGET_RATIO = 16 / 9
RATIO_TOLERANCE = 0.03
THUMB_W = 480
THUMB_H = round(THUMB_W / TARGET_RATIO)


def natural_key(path: Path):
    return [int(part) if part.isdigit() else part.casefold()
            for part in re.split(r"(\d+)", path.stem)]


def discover_images(folder: Path) -> list[Path]:
    images = [p for p in folder.iterdir()
              if p.is_file() and p.suffix.lower() == ".png"
              and not p.stem.casefold().startswith("contact_sheet")]
    return sorted(images, key=natural_key)


def validate_images(paths: list[Path]) -> None:
    if not paths:
        raise ValueError("No PNG slide images were found in the input folder.")
    problems = []
    for path in paths:
        try:
            with Image.open(path) as image:
                image.verify()
            with Image.open(path) as image:
                ratio = image.width / image.height
            if abs(ratio - TARGET_RATIO) > RATIO_TOLERANCE:
                problems.append(f"{path.name}: {image.width}x{image.height} (ratio {ratio:.4f})")
        except Exception as exc:
            problems.append(f"{path.name}: cannot read PNG ({exc})")
    if problems:
        raise ValueError(
            "Every slide must be a readable 16:9 PNG. Fix these files before packaging:\n  "
            + "\n  ".join(problems)
        )


def build_pptx(paths: list[Path], output: Path) -> None:
    presentation = Presentation()
    presentation.slide_width = Inches(13.333333)
    presentation.slide_height = Inches(7.5)
    blank_layout = presentation.slide_layouts[6]
    for path in paths:
        slide = presentation.slides.add_slide(blank_layout)
        slide.shapes.add_picture(
            str(path), 0, 0,
            width=presentation.slide_width,
            height=presentation.slide_height,
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    presentation.save(output)


def load_caption_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path(r"C:\Windows\Fonts\simsun.ttc"),
        Path(r"C:\Windows\Fonts\arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            try:
                return ImageFont.truetype(str(candidate), size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def build_contact_sheet(paths: list[Path], output: Path, columns: int = 3) -> None:
    margin, gap, caption_h = 28, 20, 44
    rows = math.ceil(len(paths) / columns)
    sheet_w = margin * 2 + columns * THUMB_W + (columns - 1) * gap
    sheet_h = margin * 2 + rows * (THUMB_H + caption_h) + (rows - 1) * gap
    sheet = Image.new("RGB", (sheet_w, sheet_h), "white")
    draw = ImageDraw.Draw(sheet)
    font = load_caption_font(20)

    for index, path in enumerate(paths):
        row, col = divmod(index, columns)
        x = margin + col * (THUMB_W + gap)
        y = margin + row * (THUMB_H + caption_h + gap)
        with Image.open(path) as source:
            thumb = source.convert("RGB")
            thumb.thumbnail((THUMB_W, THUMB_H), Image.Resampling.LANCZOS)
            canvas = Image.new("RGB", (THUMB_W, THUMB_H), "white")
            px = (THUMB_W - thumb.width) // 2
            py = (THUMB_H - thumb.height) // 2
            canvas.paste(thumb, (px, py))
        sheet.paste(canvas, (x, y))
        draw.rectangle((x, y, x + THUMB_W - 1, y + THUMB_H - 1), outline="#D7DEE5", width=1)
        caption = f"{index + 1:02d}  {path.stem}"
        max_width = THUMB_W
        while draw.textbbox((0, 0), caption, font=font)[2] > max_width and len(caption) > 10:
            caption = caption[:-4] + "..."
        draw.text((x + 2, y + THUMB_H + 9), caption, fill="#25344A", font=font)

    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output, format="PNG", optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slides_dir", type=Path, help="Folder containing the slide PNGs")
    parser.add_argument("--output", required=True, type=Path, help="Destination PPTX path")
    parser.add_argument("--contact-sheet", type=Path, help="Optional contact-sheet PNG path")
    parser.add_argument("--columns", type=int, default=3, help="Contact sheet columns (default: 3)")
    parser.add_argument("--expected-count", type=int, help="Reject if the number of slide images differs from this count")
    parser.add_argument("--no-contact-sheet", action="store_true", help="Do not generate a contact sheet")
    args = parser.parse_args()

    folder = args.slides_dir.expanduser().resolve()
    if not folder.is_dir():
        parser.error(f"Slide image folder does not exist: {folder}")
    if args.columns < 1:
        parser.error("--columns must be at least 1")

    paths = discover_images(folder)
    try:
        validate_images(paths)
    except ValueError as exc:
        parser.error(str(exc))

    if args.expected_count is not None and len(paths) != args.expected_count:
        parser.error(f"Expected {args.expected_count} slide images, found {len(paths)}. Check for extra/missing pages.")

    output = args.output.expanduser().resolve()
    contact_sheet = args.contact_sheet.expanduser().resolve() if args.contact_sheet else output.parent / "contact_sheet.png"
    build_pptx(paths, output)
    if not args.no_contact_sheet:
        build_contact_sheet(paths, contact_sheet, columns=args.columns)

    print(f"Slides: {len(paths)}")
    print(f"PPTX: {output}")
    if not args.no_contact_sheet:
        print(f"Contact sheet: {contact_sheet}")


if __name__ == "__main__":
    main()
