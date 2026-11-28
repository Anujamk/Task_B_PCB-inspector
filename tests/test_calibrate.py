"""Tests for cv/calibrate.py and the core-vs-ring check in cv/score.py."""

from __future__ import annotations

import dataclasses
from pathlib import Path

import cv2
import numpy as np
import pytest

from cv import config
from cv.calibrate import (
    CalibrationError,
    CheckStats,
    calibrate,
    drop,
    is_current,
    load_calibration,
    part_seed,
    save_calibration,
)
from cv.io import load_image
from cv.regions import Part, PartsFile, crop_scaled, load_parts, make_region, make_regions
from cv.score import (
    core_rect,
    core_vs_ring,
    model_ring_kept,
    prepare_part,
    prepare_parts,
    ring_keep_fraction,
    ring_mask,
    ring_with_exclusion,
    score_crop,
    score_part,
)

BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"
SIZE = (1264, 848)


@pytest.fixture(scope="module")
def parts():
    return load_parts(BOARD / "parts.json")


@pytest.fixture(scope="module")
def reference(parts):
    return load_image(BOARD / parts.reference).image


@pytest.fixture(scope="module")
def cal(parts, reference):
    return calibrate(reference, parts)


def only(parts: PartsFile, *names: str) -> PartsFile:
    return PartsFile(parts.reference, parts.image_size, tuple(p for p in parts.parts if p.name in names))


# --- Core-vs-ring -------------------------------------------------------------------------

def test_core_is_the_middle_of_the_box() -> None:
    assert core_rect((100, 50, 100, 40)) == (120, 58, 60, 24)


def test_other_boxes_are_cut_out_of_the_ring() -> None:
    box = (500, 400, 100, 60)  # ring 15 px
    other = (590, 380, 40, 40)  # overlaps the ring's top-right corner
    (x0, y0, _, _), full = ring_mask((848, 1264, 3), box)
    _, cut = ring_with_exclusion((848, 1264, 3), box, ((590, 380, 630, 420),))
    assert cut.sum() < full.sum()
    assert cut[380 - y0:420 - y0, 590 - x0:630 - x0].sum() == 0
    assert 0 < ring_keep_fraction((848, 1264, 3), box, ((590, 380, 630, 420),)) < 1


def test_core_vs_ring_high_on_dev_parts(parts, reference) -> None:
    for p in parts.parts:
        assert core_vs_ring(reference, p.box) > 0.8, p.name


def test_core_vs_ring_collapses_when_footprint_is_board() -> None:
    """Noisy green board: with a dark chip the core differs from the ring; without it, not.

    (A uniform single-colour fill would NOT collapse: it lands in one histogram
    bin while a real ring has texture. Real empty footprints show board texture.)
    """
    box = (500, 400, 120, 80)
    empty = green_board()
    present = empty.copy()
    cv2.rectangle(present, (510, 410), (609, 469), (25, 25, 25), -1)
    assert core_vs_ring(present, box) > 0.8
    assert core_vs_ring(empty, box) < 0.2


# --- Drop -----------------------------------------------------------------------------------

def test_drop_formula_and_floor() -> None:
    s = CheckStats(median=0.9, min=0.8, spread=0.1)
    assert drop(0.9, s) == pytest.approx(0.0)
    assert drop(0.6, s) == pytest.approx(3.0)
    assert drop(0.95, s) == pytest.approx(-0.5)  # better than typical: negative drop
    flat = CheckStats(median=0.9, min=0.9, spread=0.0)
    assert drop(0.88, flat) == pytest.approx(0.02 / config.SPREAD_FLOOR)


# --- Calibration on board #1 ---------------------------------------------------------------

def test_every_dev_part_is_calibrated_and_reliable(parts, cal) -> None:
    assert list(cal.parts) == [p.name for p in parts.parts]
    for name, p in cal.parts.items():
        assert p.reliable and not p.warnings, (name, p.warnings)
        for s in (p.zncc, p.core):
            assert s.min <= s.median and 0 < s.spread < s.median - s.min  # std is below the full range
        assert p.zncc.median > 0.8 and p.core.median > 0.8, name


def test_overexposed_metal_can_still_reads_present(parts, reference, cal) -> None:
    """Y1 (shiny crystal can) in a photo 40% brighter than the reference: verdict PRESENT.

    Was a 0.25 limit on a histogram distance (Y1 0.33 after the scaled-crop
    change, because its highlights clip at 255). What matters is the verdict
    under the chosen spread and k, not the raw distance.
    """
    lit = np.clip(reference.astype(np.float32) * 1.4, 0, 255).astype(np.uint8)
    model = next(m for m in prepare_parts(reference, make_regions(parts)) if m.name == "Y1")
    sc = score_part(model, lit)
    p = cal.parts["Y1"]
    worst = max(drop(sc.zncc, p.zncc), drop(sc.core, p.core))
    assert worst <= config.DROP_K, (sc.zncc, sc.core, worst)


def test_ring_map_cuts_out_other_parts(parts, reference) -> None:
    models = prepare_parts(reference, make_regions(parts))
    for m in models:
        assert m.ring_map.shape == (m.region.crop_size[1], m.region.crop_size[0])
    # Synthetic neighbour covering everything right of x = 590 in the part's crop.
    region = make_region(Part("mid", (500, 400, 100, 60)), SIZE)
    model = prepare_part(green_board(), region, ((590, 300, 700, 600),))
    x0, y0 = region.crop[:2]
    u0 = int(np.floor((590 - x0) * region.sx))
    assert model.ring_map[:, u0:].sum() == 0 and model.ring_map[:, :u0].all()
    assert 0 < model_ring_kept(model) < 1


def test_score_part_is_score_crop_on_the_scaled_crop(parts, reference) -> None:
    """Inspection and calibration share one scoring path."""
    test = np.clip(reference.astype(np.float32) * 0.9, 0, 255).astype(np.uint8)
    for m in prepare_parts(reference, make_regions(parts)):
        sc = score_part(m, test)
        z, _, _, c = score_crop(m, crop_scaled(test, m.region))
        assert (sc.zncc, sc.core) == (z, c), m.name


def test_production_seed_is_deterministic_per_part() -> None:
    assert part_seed("UP", 0) == part_seed("UP", 0) != part_seed("U4", 0)


def test_same_seed_same_result(parts, reference, cal) -> None:
    again = calibrate(reference, only(parts, "D3"))
    assert again.parts["D3"] == cal.parts["D3"]


def test_adding_a_part_does_not_change_another(parts, reference) -> None:
    alone = calibrate(reference, only(parts, "D3"))
    with_other = calibrate(reference, only(parts, "D3", "L1"))  # L1 is far from D3's ring
    assert alone.parts["D3"] == with_other.parts["D3"]


def test_round_trip_and_settings(tmp_path: Path, cal) -> None:
    path = tmp_path / "calibration.json"
    save_calibration(path, cal)
    back = load_calibration(path)
    assert back == cal
    assert is_current(back)
    stale = dataclasses.replace(back, settings={**back.settings, "n_jitter": 7})
    assert not is_current(stale)


def test_malformed_calibration_is_reported(tmp_path: Path) -> None:
    p = tmp_path / "calibration.json"
    p.write_text('{"settings": {}, "parts": {"A": {"zncc": {}}}}', encoding="utf-8")
    with pytest.raises(CalibrationError, match="malformed"):
        load_calibration(p)
    p.write_text("{nope", encoding="utf-8")
    with pytest.raises(CalibrationError, match="not valid JSON"):
        load_calibration(p)


# --- Flags (synthetic) ------------------------------------------------------------------------

def green_board() -> np.ndarray:
    rng = np.random.default_rng(0)
    img = np.full((SIZE[1], SIZE[0], 3), (40, 120, 40), np.uint8)
    return np.clip(img + rng.normal(0, 3, img.shape), 0, 255).astype(np.uint8)


def test_featureless_part_is_unreliable() -> None:
    img = green_board()  # nothing in the box but board
    pf = PartsFile("r.png", SIZE, (Part("blank", (500, 400, 100, 60)),))
    p = calibrate(img, pf).parts["blank"]
    assert not p.reliable
    assert any("looks like the board" in w for w in p.warnings)


def test_too_small_part_is_flagged() -> None:
    img = green_board()
    cv2.rectangle(img, (600, 300), (611, 339), (20, 20, 20), -1)  # 12 x 40 dark part
    pf = PartsFile("r.png", SIZE, (Part("tiny", (600, 300, 12, 40)),))
    p = calibrate(img, pf).parts["tiny"]
    assert p.too_small and not p.reliable
    assert any("too small" in w for w in p.warnings)


def test_part_boxed_in_by_neighbours_is_flagged() -> None:
    img = green_board()
    centre = (500, 400, 60, 60)  # ring 15 px
    neighbours = [(470, 370, 120, 28), (470, 462, 120, 28), (470, 398, 28, 64), (562, 398, 28, 64)]
    for x, y, w, h in [centre, *neighbours]:
        cv2.rectangle(img, (x, y), (x + w - 1, y + h - 1), (20, 20, 20), -1)
    pf = PartsFile("r.png", SIZE, tuple(Part(f"P{i}", b) for i, b in enumerate([centre, *neighbours])))
    p = calibrate(img, pf).parts["P0"]
    assert p.ring_kept < config.RING_MIN_KEEP
    assert any("too close to other parts" in w for w in p.warnings)
