"""Tests for cv/score.py: ZNCC search, HSV histogram, colour_distinct."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from cv.io import load_image
from cv.regions import Part, load_parts, make_region, make_regions
from cv.score import (
    bhattacharyya,
    colour_distance_to_ring,
    hsv_histogram,
    prepare_part,
    prepare_parts,
    score_image,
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
def models(parts, reference):
    return prepare_parts(reference, make_regions(parts))


def shift_image(img: np.ndarray, dx: float, dy: float) -> np.ndarray:
    h, w = img.shape[:2]
    return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h), borderMode=cv2.BORDER_REPLICATE)


# --- Synthetic board: green, a little noise, one black chip with grey pins ----------

GREEN = (40, 120, 40)  # BGR
CHIP = (300, 250, 120, 80)  # x, y, w, h


def board(seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = np.full((SIZE[1], SIZE[0], 3), GREEN, np.uint8)
    noise = rng.normal(0, 6, img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def with_chip(img: np.ndarray, colour=(25, 25, 25)) -> np.ndarray:
    out = img.copy()
    x, y, w, h = CHIP
    cv2.rectangle(out, (x + 10, y + 12), (x + w - 10, y + h - 12), colour, -1)
    for px in range(x + 14, x + w - 12, 10):  # pins top and bottom
        cv2.rectangle(out, (px, y), (px + 4, y + 11), (190, 190, 190), -1)
        cv2.rectangle(out, (px, y + h - 11), (px + 4, y + h - 1), (190, 190, 190), -1)
    return out


# --- Histogram ----------------------------------------------------------------------

def test_histogram_sums_to_one(reference) -> None:
    vec = hsv_histogram(reference[100:300, 100:300])
    assert vec.sum() == pytest.approx(1.0, abs=1e-5)
    assert (vec >= 0).all()


def test_empty_selection_gives_zeros_and_max_distance(reference) -> None:
    vec = hsv_histogram(reference[:10, :10], np.zeros((10, 10), np.uint8))
    assert vec.sum() == 0
    assert bhattacharyya(vec, hsv_histogram(reference[:10, :10])) == 1.0


@pytest.mark.parametrize("gain", [0.8, 1.2, 1.4])
def test_exposure_change_keeps_present_part_histogram(models, reference, gain) -> None:
    """A darker/brighter photo of the same board: the histogram must stay close.

    Regression for CP2: with absolute brightness bins, an exposure change slid
    UP's dark pixels across a bin edge (present UP 0.43). Brightness relative to
    the median cancels it. Y1 reaches ~0.22 at x1.2 because its bright pixels
    clip at 255. NOT covered: colour tints (white balance), see CP2 notes.
    """
    lit = np.clip(reference.astype(np.float32) * gain, 0, 255).astype(np.uint8)
    for sc in score_image(models, lit):
        assert sc.hist < 0.25, (sc.name, sc.hist)


@pytest.mark.parametrize("bgr_gain", [(0.9, 1.0, 1.1), (1.1, 1.0, 0.9), (1.0, 1.1, 1.0)])
def test_colour_tint_is_corrected(models, reference, bgr_gain) -> None:
    """White-balance tints (+-10%): without the ring colour correction present
    parts scored up to 0.75; with it they stay near 0."""
    tinted = np.clip(reference.astype(np.float32) * np.array(bgr_gain), 0, 255).astype(np.uint8)
    for sc in score_image(models, tinted):
        assert sc.hist < 0.1, (sc.name, sc.hist, sc.gains)
        assert sc.gains == pytest.approx([1 / g for g in bgr_gain], abs=0.03), sc.name


def test_colour_gains_are_clamped() -> None:
    from cv import config
    from cv.score import colour_gains
    g = colour_gains(np.array([200.0, 100.0, 100.0]), np.array([10.0, 100.0, 1000.0]))
    assert g[0] == config.WB_GAIN_MAX and g[1] == pytest.approx(1.0) and g[2] == config.WB_GAIN_MIN


def test_bhattacharyya_matches_opencv(reference) -> None:
    p = hsv_histogram(reference[0:200, 0:200])
    q = hsv_histogram(reference[400:600, 600:800])
    expected = cv2.compareHist(p, q, cv2.HISTCMP_BHATTACHARYYA)
    assert bhattacharyya(p, q) == pytest.approx(expected, abs=1e-4)
    assert bhattacharyya(p, p) == pytest.approx(0.0, abs=1e-3)


# --- ZNCC on the real board ----------------------------------------------------------

def test_reference_scores_perfectly_against_itself(models, reference) -> None:
    for sc in score_image(models, reference):
        assert sc.zncc == pytest.approx(1.0, abs=1e-4), sc.name
        assert sc.hist == pytest.approx(0.0, abs=1e-3), sc.name
        assert sc.shift == (0.0, 0.0) and not sc.at_edge, sc.name


def test_shifted_reference_is_found(models, reference) -> None:
    dx, dy = 8, -6
    for model, sc in zip(models, score_image(models, shift_image(reference, dx, dy))):
        r = model.region
        assert sc.zncc > 0.85, (sc.name, sc.zncc)
        assert abs(sc.shift[0] - dx) <= 1.5 / r.sx and abs(sc.shift[1] - dy) <= 1.5 / r.sy, (sc.name, sc.shift)
        assert not sc.at_edge, sc.name


# --- Missing part, colour_distinct, at_edge (synthetic) ------------------------------

def test_painted_out_part_scores_low() -> None:
    empty = board(1)
    ref = with_chip(board(0))
    model = prepare_part(ref, make_region(Part("chip", CHIP), SIZE))
    present = score_part(model, with_chip(board(2)))
    missing = score_part(model, empty)
    assert present.zncc > 0.9 and present.hist < 0.3
    assert missing.zncc < 0.4, missing.zncc
    assert missing.hist > 0.5, missing.hist


def test_colour_distinct_red_on_green_but_not_green_on_green() -> None:
    red = with_chip(board(0), colour=(30, 30, 200))
    green = board(0)
    x, y, w, h = CHIP
    cv2.rectangle(green, (x + 10, y + 12), (x + w - 10, y + h - 12), (30, 100, 30), -1)  # darker green block
    region = make_region(Part("chip", CHIP), SIZE)
    assert prepare_part(red, region).colour_distinct
    assert not prepare_part(green, region).colour_distinct
    assert colour_distance_to_ring(red, CHIP) > colour_distance_to_ring(green, CHIP)


def blob_scene() -> np.ndarray:
    """Non-periodic texture (blurred random blobs). The pin-row chip above is
    periodic, so a drift of a whole number of pin pitches matches the
    neighbouring pins *inside* the window instead of running to its edge."""
    rng = np.random.default_rng(3)
    noise = rng.integers(0, 256, (SIZE[1] // 30 + 2, SIZE[0] // 30 + 2, 3), dtype=np.uint8)
    return cv2.GaussianBlur(cv2.resize(noise, SIZE, interpolation=cv2.INTER_CUBIC), (0, 0), 4)


@pytest.mark.parametrize("shift, edge", [((5, 3), False), ((40, 0), True), ((0, -40), True)])
def test_at_edge_flags_drift_beyond_tolerance(shift, edge) -> None:
    ref = blob_scene()
    model = prepare_part(ref, make_region(Part("chip", CHIP), SIZE))  # tolerance 19 px
    sc = score_part(model, shift_image(ref, *shift))
    assert sc.at_edge is edge, (shift, sc)
