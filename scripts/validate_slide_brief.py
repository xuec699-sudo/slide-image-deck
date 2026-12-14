#!/usr/bin/env python3
"""Preflight a single-slide/full-deck page brief before generating imagery.

This is a structural validator, not an independent fact-checker for source PDFs.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ALLOWED_MODES = {"single-inline", "variants", "full-deck", "files"}
ALLOWED_LAYOUTS = {"grid-2x2", "grid-1x4", "grid-2cols", "grid-3cols"}
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
SECTION = re.compile(r"^\d+(?:\.\d+)*$")


def inspect(doc: dict) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    if not isinstance(doc, dict):
        return ["Top-level JSON must be an object."], []

    def required_string(key: str) -> str:
        val = doc.get(key)
        if not isinstance(val, str) or not val.strip():
            errors.append(f"{key} is required and must be a nonempty string.")
            return ""
        return val.strip()

    required_string("deck_title")
    title = required_string("slide_title")
    source_file = required_string("source_file")
    section = required_string("document_section")
    framework = required_string("framework")
    required_string("navigation_active")
    mode = required_string("output_mode")

    if mode and mode not in ALLOWED_MODES:
        errors.append(f"output_mode={mode!r}: must be one of {sorted(ALLOWED_MODES)}")
    number, total = doc.get("page_number"), doc.get("total_pages")
    if type(number) is not int or number <= 0:
        errors.append("page_number must be a positive integer.")
    if type(total) is not int or total <= 0:
        errors.append("total_pages must be a positive integer.")
    if type(number) is int and type(total) is int and number > total:
        errors.append(f"Requested page {number} exceeds total_pages {total}.")
    count = doc.get("requested_image_count")
    if type(count) is not int or count < 1:
        errors.append("requested_image_count must be a positive integer.")
    if mode == "single-inline" and count != 1:
        errors.append(f"single-inline MUST request exactly 1 image; got {count!r}.")

    if doc.get("aspect_ratio") != "16:9":
        errors.append('aspect_ratio must be exactly "16:9".')
    width, height = doc.get("width"), doc.get("height")
    if type(width) is not int or type(height) is not int or width < 1600 or height < 900:
        errors.append("width/height must be integers at least 1600×900.")
    elif abs(width / height - 16 / 9) > 0.02:
        errors.append(f"Image dimensions {width}×{height} are not 16:9.")
    if doc.get("layout") not in ALLOWED_LAYOUTS:
        errors.append(f"layout must be one of {sorted(ALLOWED_LAYOUTS)}")

    sections = doc.get("source_sections")
    if not isinstance(sections, list) or not sections or any(not isinstance(s, str) or not s.strip() for s in sections):
        errors.append("source_sections must contain one or more nonempty section references.")
        sections = []
    if section and not SECTION.fullmatch(section):
        warnings.append("document_section looks unusual; manually verify it against the source.")
    if section and title and not title.startswith(section):
        warnings.append(f"slide_title does not start with document_section {section!r}; verify the heading.")
    if source_file and ("替换" in source_file or "示例" in source_file):
        warnings.append("source_file is a placeholder. For production, point to the active uploaded document.")

    blocks = doc.get("content_blocks")
    if not isinstance(blocks, list) or not 1 <= len(blocks) <= 8:
        errors.append("content_blocks must contain 1–8 blocks.")
        blocks = []
    combined: list[str] = [title, framework]
    for index, block in enumerate(blocks, start=1):
        if not isinstance(block, dict):
            errors.append(f"content_blocks[{index}] must be an object.")
            continue
        heading = block.get("heading")
        if not isinstance(heading, str) or not heading.strip():
            errors.append(f"content_blocks[{index}].heading missing.")
        else:
            combined.append(heading)
        bs = block.get("bullets")
        if not isinstance(bs, list) or not 1 <= len(bs) <= 4:
            errors.append(f"content_blocks[{index}].bullets must have 1–4 nonempty items.")
            bs = []
        for j, bullet in enumerate(bs, 1):
            if not isinstance(bullet, str) or not bullet.strip():
                errors.append(f"content_blocks[{index}].bullets[{j}] is empty or non-text.")
            else:
                combined.append(bullet)
                if len(bullet) > 60:
                    warnings.append(f"Block {index}, bullet {j} is long ({len(bullet)} chars); may crowd one slide.")
        ref = block.get("source_section")
        if ref not in sections:
            errors.append(f"Block {index} uses source_section={ref!r} not present in source_sections.")

    f = framework.lower().replace(" ", "")
    slide_content = "\n".join(combined)
    if f in {"4ps", "4p", "4ps营销组合理论"}:
        for banned in ["7Ps", "7P", "STP", "7ps", "7p"]:
            if banned in slide_content:
                errors.append(f"Framework drift: {banned} appears in visible content but framework is 4Ps.")
    forbidden = doc.get("forbidden_terms")
    if not isinstance(forbidden, list):
        errors.append("forbidden_terms must be a list (it may be empty).")
    else:
        for term in forbidden:
            if not isinstance(term, str) or not term.strip():
                errors.append("forbidden_terms contains an empty/non-text entry.")
            elif term.casefold() in slide_content.casefold():
                errors.append(f"A forbidden term appears in visible slide copy: {term!r}")

    lock = doc.get("visual_lock")
    if not isinstance(lock, dict):
        errors.append("visual_lock object is required to retain a consistent deck style.")
    else:
        for key in ["reference_image", "chinese_font_style", "header_style", "footer_style", "page_number_style"]:
            if not isinstance(lock.get(key), str) or not lock[key].strip():
                errors.append(f"visual_lock.{key} is required.")
        palette = lock.get("palette")
        if not isinstance(palette, dict) or any(not isinstance(x, str) or not HEX.fullmatch(x) for x in palette.values()):
            errors.append("visual_lock.palette must be a nonempty mapping of #RRGGBB colors.")
        elif not palette:
            errors.append("visual_lock.palette must not be empty.")
        pn_style = lock.get("page_number_style", "")
        if type(number) is int and type(total) is int and (str(number) not in pn_style or str(total) not in pn_style):
            errors.append("visual_lock.page_number_style must show both current page and total.")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("brief", type=Path)
    args = parser.parse_args()
    try:
        doc = json.loads(args.brief.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as e:
        print(f"Cannot load brief: {e}", file=sys.stderr)
        return 2
    errors, warnings = inspect(doc)
    for warning in warnings:
        print(f"WARN: {warning}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"PRE-FLIGHT FAILED: {len(errors)} error(s)", file=sys.stderr)
        return 2
    print(f"PASS: page {doc['page_number']}/{doc['total_pages']} – {doc['slide_title']!r}; "
          f"mode={doc['output_mode']}; requested_images={doc['requested_image_count']}")
    print("NOTE: verify the source facts and final image visually; this is not a fact/OCR validator.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
