#!/usr/bin/env python3
"""No-network regression tests for common failures: wrong theory, multi-image output, packaging."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from validate_slide_brief import inspect  # noqa: E402


def main() -> None:
    good = json.loads((ROOT / "examples/slide_brief.example.json").read_text(encoding="utf-8"))
    errs, _ = inspect(good)
    assert not errs, errs

    bad = copy.deepcopy(good)
    bad["requested_image_count"] = 2
    errs, _ = inspect(bad)
    assert any("exactly 1 image" in e for e in errs), errs

    bad = copy.deepcopy(good)
    bad["content_blocks"][0]["heading"] = "7Ps 产品策略"
    errs, _ = inspect(bad)
    assert any("7Ps" in e for e in errs), errs

    bad = copy.deepcopy(good)
    bad["page_number"] = 17
    errs, _ = inspect(bad)
    assert any("exceeds" in e for e in errs), errs

    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        imgdir = td / "images"
        imgdir.mkdir()
        out = imgdir / "12_slide.png"
        subprocess.run([sys.executable, str(ROOT / "scripts/render_exact_slide.py"),
                        str(ROOT / "examples/slide_brief.example.json"), "--output", str(out)],
                       check=True, capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "scripts/validate_slide_image.py"),
                        str(imgdir), "--single"], check=True, capture_output=True)

        # Valid one-image assembly.
        dest = td / "presentation.pptx"
        subprocess.run([sys.executable, str(ROOT / "scripts/images_to_pptx.py"),
                        str(imgdir), "--output", str(dest), "--expected-count", "1", "--no-contact-sheet"],
                       check=True, capture_output=True)
        assert dest.exists() and dest.stat().st_size > 1000

        # Invalid slide count must fail rather than silently package the wrong number.
        badcount = subprocess.run([sys.executable, str(ROOT / "scripts/images_to_pptx.py"),
                                  str(imgdir), "--output", str(td / "bad.pptx"),
                                  "--expected-count", "2", "--no-contact-sheet"],
                                 capture_output=True, text=True)
        assert badcount.returncode != 0
        assert "Expected 2" in badcount.stderr

    print("ALL TESTS PASSED (preflight, one-image rendering, image QC, PPTX count gate).")


if __name__ == "__main__":
    main()
