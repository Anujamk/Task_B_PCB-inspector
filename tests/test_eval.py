"""Tests for tools/eval.py: the metric functions, plus a small smoke run."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import eval as ev  # noqa: E402  (tools/eval.py)
from cv.calibrate import calibrate  # noqa: E402
from cv.inspect import Inspector  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import PartsFile, load_parts  # noqa: E402

M, P = "MISSING", "PRESENT"


def row(photo: str, label: str, verdict: str) -> dict:
    return {"photo": photo, "label": label, "verdict": verdict}


def test_metrics_counts_precision_recall() -> None:
    rows = [row("a", M, M), row("a", P, P), row("b", M, P), row("b", P, M), row("c", P, P), row("c", M, M)]
    m = ev.metrics(rows)
    assert (m["tp"], m["fp"], m["fn"], m["tn"], m["n"]) == (2, 1, 1, 2, 6)
    assert m["precision"] == pytest.approx(2 / 3) and m["recall"] == pytest.approx(2 / 3)


def test_metrics_undefined_cases() -> None:
    m = ev.metrics([row("a", P, P)])
    assert m["precision"] is None and m["recall"] is None


def test_photos_fully_correct() -> None:
    rows = [row("a", M, M), row("a", P, P), row("b", M, P), row("b", P, P)]
    assert ev.photos_fully_correct(rows) == (1, 2)


def test_smoke_run_on_three_photos() -> None:
    board = ROOT / "data" / "dev" / "test_board_1"
    full = load_parts(board / "parts.json")
    parts = PartsFile(full.reference, full.image_size, tuple(p for p in full.parts if p.name in ("UP", "D3")))
    ref = load_image(board / parts.reference).image
    photos = [p for p in ev.labelled_photos(board, None) if p[0] in ("complete_01.webp", "tp_01_UP.webp", "tp_05_D3.webp")]
    rows, results = ev.run_photos(Inspector(ref, parts, calibrate(ref, parts)), parts, photos)
    assert len(rows) == 6 and len(results) == 3
    assert all(r["correct"] for r in rows)
    assert ev.photos_fully_correct(rows) == (3, 3)
