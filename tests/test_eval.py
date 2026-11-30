"""Tests for tools/eval.py: the metric functions, plus a small smoke run."""

from __future__ import annotations

import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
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


def drow(part: str, label: str, max_drop: float) -> dict:
    return {"part": part, "label": label, "max_drop": max_drop}


def test_zero_error_range_and_errors_at() -> None:
    rows = [drow("a", P, 1.0), drow("a", P, 2.5), drow("a", M, 9.0), drow("b", M, 6.0)]
    assert ev.zero_error_range(rows) == (2.5, 6.0)
    assert ev.errors_at(rows, 2.5) == 0  # drop == k stays PRESENT
    assert ev.errors_at(rows, 6.0) == 1  # missing drop must be > k
    assert ev.errors_at(rows, 2.0) == 1
    lo, hi = ev.zero_error_range([drow("a", P, 1.0)])
    assert lo == 1.0 and hi == math.inf


def test_leave_one_part_out() -> None:
    rows = [drow("a", P, 1.0), drow("a", M, 9.0), drow("b", P, 3.0), drow("b", M, 5.0),
            drow("c", P, 4.5), drow("c", M, 12.0)]
    by = {x["part"]: x for x in ev.leave_one_part_out(rows)}
    assert by["a"]["k"] == pytest.approx((4.5 + 5.0) / 2) and by["a"]["errors"] == 0
    assert by["c"]["k"] == pytest.approx((3.0 + 5.0) / 2) and by["c"]["errors"] == 1  # c's present 4.5 > 4.0
    assert (by["c"]["part_lo"], by["c"]["part_hi"]) == (4.5, 12.0)


def test_leave_one_part_out_with_no_range_left() -> None:
    rows = [drow("a", P, 1.0), drow("b", P, 3.0)]  # no missing cases at all -> no finite k
    assert all(x["k"] is None and x["errors"] is None for x in ev.leave_one_part_out(rows))


def test_redrop_recomputes_with_the_floor() -> None:
    stats = lambda med, spread: SimpleNamespace(median=med, spread=spread)  # noqa: E731
    cal = SimpleNamespace(parts={"a": SimpleNamespace(zncc=stats(0.9, 0.002), core=stats(0.8, 0.05))})
    rows = [{"part": "a", "zncc": 0.86, "core": 0.7, "max_drop": 0.0}]
    assert ev.redrop(rows, cal, 0.001)[0]["max_drop"] == pytest.approx(20.0)  # zncc: 0.04 / 0.002
    assert ev.redrop(rows, cal, 0.01)[0]["max_drop"] == pytest.approx(4.0)  # zncc held up: 0.04 / 0.01
    assert ev.redrop(rows, cal, 0.1)[0]["max_drop"] == pytest.approx(1.0)  # core: 0.1 / 0.1
    assert rows[0]["max_drop"] == 0.0  # input untouched


def test_camera_move_identity_and_shift() -> None:
    img = np.random.default_rng(0).integers(0, 256, (60, 80, 3), np.uint8)
    np.testing.assert_array_equal(ev.camera_move(img), img)
    moved = ev.camera_move(img, dx=5)
    np.testing.assert_array_equal(moved[:, 5:], img[:, :-5])


def test_moved_photos_only_from_dev() -> None:
    photos = [("a.webp", Path("a"), {}, ev.DEV, ""), ("b.webp", Path("b"), {}, ev.CM, "")]
    out = ev.moved_photos(photos)
    assert len(out) == len(ev.CAMERA_MOVES) and all(p[3] == ev.MOVED and p[0].startswith("a.webp @ ") for p in out)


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
