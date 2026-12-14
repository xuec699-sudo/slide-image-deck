#!/usr/bin/env python3
"""Check one staged slide image or a folder of slides for technical constraints."""
from __future__ import annotations

import argparse
from pathlib import Path
from PIL import Image


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Slide image or directory of staged slide images")
    parser.add_argument("--single", action="store_true", help="Require exactly one image in directory")
    parser.add_argument("--slide", type=int, help="Requested slide index (reports only; does not OCR the image)")
    parser.add_argument("--total", type=int, help="Expected deck length (reports only; does not OCR the image)")
    parser.add_argument("--min-width", type=int, default=1600)
    parser.add_argument("--min-height", type=int, default=900)
    args = parser.parse_args()

    if args.path.is_dir():
        images = sorted(p for p in args.path.iterdir() if p.suffix.lower() in {".png", ".jpeg", ".jpg", ".webp"})
    elif args.path.is_file():
        images = [args.path]
    else:
        parser.error(f"Path does not exist: {args.path}")
    errors = []
    if not images:
        errors.append("No images found.")
    if args.single and len(images) != 1:
        errors.append(f"Exactly one image required in staging; found {len(images)}")
    if args.slide and args.total and (args.slide <= 0 or args.slide > args.total):
        errors.append(f"Invalid slide page {args.slide}/{args.total}")
    for p in images:
        try:
            with Image.open(p) as im:
                im.verify()
            with Image.open(p) as im:
                w, h = im.size
            if w < args.min_width or h < args.min_height:
                errors.append(f"{p.name}: {w}×{h} below {args.min_width}×{args.min_height}")
            if abs(w / h - 16 / 9) > 0.025:
                errors.append(f"{p.name}: {w}×{h} is not 16:9")
            print(f"IMAGE: {p.name} – {w}×{h}")
        except Exception as e:
            errors.append(f"{p.name}: unreadable image: {e}")
    for err in errors:
        print(f"ERROR: {err}")
    if errors:
        return 2
    print("PASS: technical image checks. Manual Chinese copy/layout/content review is still required.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
