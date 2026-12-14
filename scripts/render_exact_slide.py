#!/usr/bin/env python3
"""Deterministically render ONE source-locked 16:9 Chinese academic slide from JSON.

This is an accurate-text fallback, not a substitute for a user-approved visual theme.
No logos, real photographs, metrics, or brand evidence are synthesized here.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from validate_slide_brief import inspect


FONT_DIRS = [
    Path("/usr/share/fonts/opentype/noto"),
    Path(r"C:\Windows\Fonts"),
    Path("/System/Library/Fonts"),
]


def choose_font(paths: list[str], size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in paths:
        p = Path(candidate)
        for path in ([p] if p.is_absolute() else [root / p for root in FONT_DIRS]):
            if path.exists():
                try:
                    return ImageFont.truetype(str(path), size=size)
                except OSError:
                    continue
    return ImageFont.load_default()


def serif(size: int, bold: bool = False):
    return choose_font([
        "NotoSerifCJK-Bold.ttc" if bold else "NotoSerifCJK-Regular.ttc",
        "simsun.ttc", "simhei.ttf", "DejaVuSans.ttf",
    ], size)


def sans(size: int, bold: bool = False):
    return choose_font([
        "NotoSansCJK-Bold.ttc" if bold else "NotoSansCJK-Regular.ttc",
        "msyhbd.ttc" if bold else "msyh.ttc", "simhei.ttf", "DejaVuSans.ttf",
    ], size)


def color(theme: dict, key: str, fallback: str) -> str:
    return theme.get(key, fallback)


def text_width(draw: ImageDraw.ImageDraw, s: str, font) -> float:
    return draw.textlength(s, font=font)


def wrap_by_width(draw: ImageDraw.ImageDraw, s: str, font, max_width: float) -> list[str]:
    """Unicode-safe line break preserving supplied characters and not inventing text."""
    lines: list[str] = []
    for para in s.split("\n"):
        if not para:
            lines.append("")
            continue
        line = ""
        for c in para:
            if line and text_width(draw, line + c, font) > max_width:
                lines.append(line)
                line = c
            else:
                line += c
        if line:
            lines.append(line)
    return lines


def draw_fitted(draw: ImageDraw.ImageDraw, s: str, area: tuple[int, int, int, int],
                *, base_size: int, min_size: int, fill: str, family: str = "sans", bold: bool = False,
                line_gap: float = 1.35) -> int:
    x0, y0, x1, y1 = area
    for size in range(base_size, min_size - 1, -1):
        font = serif(size, bold) if family == "serif" else sans(size, bold)
        lines = wrap_by_width(draw, s, font, x1 - x0)
        step = int(size * line_gap)
        if len(lines) * step <= y1 - y0:
            for i, line in enumerate(lines):
                draw.text((x0, y0 + i * step), line, font=font, fill=fill,
                          stroke_width=0)
            return y0 + len(lines) * step
    raise ValueError(f"Text will not fit at minimum {min_size}pt: {s[:70]}...")


def fill_background(im: Image.Image, pale: str):
    # Subtle very pale blue/white gradient, not a fabricated evidence photograph.
    w, h = im.size
    from PIL import ImageColor
    r0, g0, b0 = ImageColor.getrgb("#FFFFFF")
    r1, g1, b1 = ImageColor.getrgb(pale)
    draw = ImageDraw.Draw(im)
    for y in range(h):
        alpha = 0.65 * y / max(1, h - 1)
        rgb = (int(r0 * (1 - alpha) + r1 * alpha), int(g0 * (1 - alpha) + g1 * alpha),
               int(b0 * (1 - alpha) + b1 * alpha))
        draw.line([(0, y), (w, y)], fill=rgb)


def draw_footer(draw, w, h, palette, current, total):
    dark = color(palette, "teal_dark", "#045563")
    teal = color(palette, "teal", "#0C7D83")
    gold = color(palette, "gold", "#D7B779")
    # 3 smooth polyline waves close to bottom edge.
    for k, shade in enumerate(["#D9EFF3", "#9ED8DF", dark]):
        pts = []
        for x in range(0, w + 1, 12):
            base = h - (96 - k * 17)
            y = base + math.sin(x / 190 + k * 0.7) * 22 + x * (k * 0.00015)
            pts.append((x, int(y)))
        pts.extend([(w, h), (0, h)])
        draw.polygon(pts, fill=shade)
    draw.line([(0, h - 78), (w * .35, h - 53), (w * .65, h - 65), (w, h - 81)], fill=gold, width=4)
    # Page badge
    x0, y0, x1, y1 = w - 310, h - 85, w - 52, h - 25
    draw.rounded_rectangle((x0, y0, x1, y1), radius=30, fill=teal, outline="#DBF9F8", width=2)
    label = f"第 {current} / {total} 页"
    f = serif(28, bold=True)
    tw = text_width(draw, label, f)
    draw.text((x0 + (x1 - x0 - tw) / 2, y0 + 9), label, fill="#FFFFFF", font=f)
    # Small stylized leaf/flower: abstract decoration, not a brand logo.
    cx, cy = w - 375, h - 83
    for ang in (0, 72, 144, 216, 288):
        theta = math.radians(ang)
        dx, dy = math.cos(theta) * 19, math.sin(theta) * 19
        draw.ellipse((cx + dx - 11, cy + dy - 7, cx + dx + 11, cy + dy + 7), fill="#FFFFFF", outline="#BBD4B9", width=1)
    draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=gold)


def draw_header(draw, w, palette, deck_title, active):
    dark = color(palette, "teal_dark", "#045563")
    teal = color(palette, "teal", "#0C7D83")
    navy = color(palette, "navy", "#122A4A")
    gold = color(palette, "gold", "#D7B779")
    draw.polygon([(0, 0), (720, 0), (675, 64), (0, 84)], fill=dark)
    draw.line([(0, 83), (672, 63), (718, 1)], fill=gold, width=4)
    draw.ellipse((40, 15, 88, 63), outline="#DCF4F5", width=3)
    draw.arc((50, 22, 78, 51), 210, 30, fill="#EAF9F5", width=3)
    deck_font = serif(26, bold=True)
    max_deck = 570
    title = deck_title
    while title and text_width(draw, title, deck_font) > max_deck:
        title = title[:-2] + "…"
    draw.text((108, 21), title, fill="white", font=deck_font)
    nav = ["研究背景与意义", "研究内容与方法", "理论基础", "现状分析", "策略优化", "实施保障"]
    # Compact navigation, user-active section emphasized.
    x = 807
    for item in nav:
        f = sans(22, bold=item == active)
        tw = text_width(draw, item, f)
        pad = 16
        if item == active:
            draw.rounded_rectangle((x - 9, 13, x + tw + pad, 57), radius=14, fill=teal)
        draw.text((x, 19), item, font=f, fill="white" if item == active else navy)
        x += tw + 25
        if item != nav[-1]:
            draw.line((x - 12, 20, x - 12, 48), fill="#B9C9D4", width=2)
        if x > w - 80:
            break


def card_geometry(layout: str, n: int, w: int, h: int) -> list[tuple[int, int, int, int]]:
    left, right = 68, 68
    top, bottom = 237, 142
    gap_x, gap_y = 34, 28
    if layout == "grid-1x4":
        cols = 4
    elif layout == "grid-3cols":
        cols = 3
    else:
        cols = 2
    rows = math.ceil(n / cols)
    grid_h = h - top - bottom
    cell_w = (w - left - right - (cols - 1) * gap_x) // cols
    cell_h = (grid_h - (rows - 1) * gap_y) // rows
    return [(left + (i % cols) * (cell_w + gap_x), top + (i // cols) * (cell_h + gap_y),
             left + (i % cols) * (cell_w + gap_x) + cell_w,
             top + (i // cols) * (cell_h + gap_y) + cell_h) for i in range(n)]


def render(doc: dict[str, Any], path: Path):
    w, h = doc["width"], doc["height"]
    theme = doc["visual_lock"]["palette"]
    navy = color(theme, "navy", "#122A4A")
    teal = color(theme, "teal", "#0C7D83")
    light = color(theme, "light", "#F2FBFD")
    white = color(theme, "white", "#FFFFFF")
    im = Image.new("RGB", (w, h), "white")
    fill_background(im, light)
    draw = ImageDraw.Draw(im)
    draw_header(draw, w, theme, doc["deck_title"], doc["navigation_active"])
    draw.rectangle((65, 116, 81, 189), fill=teal)
    draw_fitted(draw, doc["slide_title"], (107, 108, w - 95, 200),
                base_size=63, min_size=42, fill=navy, family="serif", bold=True)
    draw.line((110, 214, w - 80, 214), fill="#8ABFC9", width=2)
    blocks = doc["content_blocks"]
    geom = card_geometry(doc["layout"], len(blocks), w, h)
    for i, (block, (x0, y0, x1, y1)) in enumerate(zip(blocks, geom)):
        draw.rounded_rectangle((x0 + 4, y0 + 9, x1 + 4, y1 + 9), radius=29, fill="#E1EBEE")
        draw.rounded_rectangle((x0, y0, x1, y1), radius=29, fill=white, outline="#A9DDE0", width=3)
        tab_y = y0 + 2
        tab_w = min(x1 - x0 - 18, 465)
        draw.rounded_rectangle((x0 + 1, tab_y, x0 + tab_w, tab_y + 74), radius=25, fill=teal)
        draw.rectangle((x0 + 1, tab_y + 35, x0 + tab_w, tab_y + 74), fill=teal)
        draw_fitted(draw, block["heading"], (x0 + 39, tab_y + 14, x0 + tab_w - 25, tab_y + 70),
                    base_size=37, min_size=27, fill="white", family="serif", bold=True)
        avail_w = x1 - x0
        cols = 4 if doc["layout"] == "grid-1x4" else 3 if doc["layout"] == "grid-3cols" else 2
        size = 28 if cols >= 3 else 34
        step_y = 0
        bullet_y = y0 + 100
        # Each bullet occupies one portion of available text region. Both wrapped and exact.
        bullets = block["bullets"]
        usable_h = y1 - y0 - 125
        item_h = max(42, usable_h // max(1, len(bullets)))
        for j, bullet in enumerate(bullets):
            yy = bullet_y + j * item_h
            draw.ellipse((x0 + 28, yy + 13, x0 + 40, yy + 25), fill=teal)
            draw_fitted(draw, bullet, (x0 + 65, yy, x1 - 24, min(y1 - 21, yy + item_h - 5)),
                        base_size=size, min_size=19, fill=navy, family="sans", line_gap=1.25)
    draw_footer(draw, w, h, theme, doc["page_number"], doc["total_pages"])
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, format="PNG", optimize=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("brief", type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    doc = json.loads(args.brief.read_text(encoding="utf-8"))
    errors, warnings = inspect(doc)
    if errors:
        p.error("Invalid slide brief: " + "; ".join(errors))
    for warning in warnings:
        print("WARN:", warning)
    if doc.get("output_mode") != "single-inline":
        p.error("render_exact_slide renders exactly one slide; use single-inline mode.")
    render(doc, args.output)
    print(f"Rendered exactly one image at {args.output} ({doc['width']}×{doc['height']})")
    print("Human visual inspection against the approved reference is still required.")


if __name__ == "__main__":
    main()
