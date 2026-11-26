"""Tests for cv/regions.py: scale, windows, coordinate round-trips, parts.json rules."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from cv import config
from cv.io import load_image
from cv.regions import (
    Part,
    PartsError,
    crop_template,
    crop_window,
    load_parts,
    make_region,
    make_regions,
    match_to_box,
    part_scale,
    search_tolerance_px,
    to_full,
    to_scaled,
    validate_parts,
)

BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"
SIZE = (1264, 848)


@pytest.fixture(scope="module")
def parts():
    return load_parts(BOARD / "parts.json")


@pytest.fixture(scope="module")
def reference(parts):
    return load_image(BOARD / parts.reference).image


# --- Scale and tolerance ----------------------------------------------------------

T = config.TARGET_SHORT_SIDE


@pytest.mark.parametrize("box, expected", [
    ((0, 0, 342, 348), T / 342),  # big part shrinks, short side -> target
    ((0, 0, 226, 120), T / 120),
    ((0, 0, 40, 30), 1.0),  # small part: never enlarged
    ((0, 0, T, 200), 1.0),
])
def test_part_scale(box, expected) -> None:
    assert part_scale(box) == pytest.approx(expected)


def test_tolerance_scales_with_resolution() -> None:
    assert search_tolerance_px((1264, 848)) == 19
    assert search_tolerance_px((4000, 3000)) == 60


def test_scaled_template_short_side_is_target(parts) -> None:
    """Short side becomes the target, or stays as is when already smaller (never enlarged)."""
    for region in make_regions(parts):
        _, _, tw, th = region.template_rect
        expected = min(T, min(region.part.box[2:]))
        assert abs(min(tw, th) - expected) <= 1, region.name


# --- Coordinate round-trips (roadmap check) ---------------------------------------

def test_round_trip_is_exact_in_float(parts) -> None:
    rng = np.random.default_rng(0)
    for region in make_regions(parts):
        x0, y0, x1, y1 = region.window
        pts = np.column_stack([rng.uniform(x0, x1, 200), rng.uniform(y0, y1, 200)])
        np.testing.assert_allclose(to_full(region, to_scaled(region, pts)), pts, atol=1e-9)


def test_round_trip_through_integer_scaled_pixels(parts) -> None:
    """Rounding to a scaled pixel loses at most half a scaled pixel in full-res px."""
    for region in make_regions(parts):
        x, y, w, h = region.part.box
        corners = np.array([[x, y], [x + w, y + h], [x + w // 2, y + h // 3]], float)
        back = to_full(region, np.round(to_scaled(region, corners)))
        err = np.abs(back - corners)
        assert (err[:, 0] <= 0.5 / region.sx + 1e-9).all() and (err[:, 1] <= 0.5 / region.sy + 1e-9).all()


def test_template_rect_maps_back_onto_the_box(parts) -> None:
    for region in make_regions(parts):
        tx, ty, tw, th = region.template_rect
        (fx0, fy0), (fx1, fy1) = to_full(region, [[tx, ty], [tx + tw, ty + th]])
        x, y, w, h = region.part.box
        tol_x, tol_y = 0.5 / region.sx + 1e-9, 0.5 / region.sy + 1e-9
        assert abs(fx0 - x) <= tol_x and abs(fx1 - (x + w)) <= tol_x + 0.5 / region.sx
        assert abs(fy0 - y) <= tol_y and abs(fy1 - (y + h)) <= tol_y + 0.5 / region.sy


# --- Windows and crops ------------------------------------------------------------

def test_window_is_box_plus_tolerance(parts) -> None:
    region = make_region(Part("mid", (500, 400, 100, 60)), SIZE)
    assert region.window == (481, 381, 619, 479)  # 19 px on every side


def test_window_clips_at_image_edges() -> None:
    region = make_region(Part("corner", (5, 3, 40, 30)), SIZE)  # short side 30 <= target -> s = 1
    x0, y0, x1, y1 = region.window
    assert region.s == 1.0
    assert (x0, y0) == (0, 0)
    assert region.template_rect[:2] == (5, 3)  # offset = distance from the edge
    np.testing.assert_allclose(to_full(region, [[5, 3]]), [[5, 3]])


def test_clipped_window_round_trips_when_scaled() -> None:
    region = make_region(Part("big_corner", (2, 1, 300, 200)), SIZE)
    assert region.window[:2] == (0, 0) and region.s < 1
    pts = np.array([[2, 1], [302, 201], [50, 60]], float)
    np.testing.assert_allclose(to_full(region, to_scaled(region, pts)), pts, atol=1e-9)


def test_crops_have_the_promised_sizes(parts, reference) -> None:
    for region in make_regions(parts):
        win = crop_window(reference, region)
        tpl = crop_template(reference, region)
        assert win.shape[:2] == (region.scaled_size[1], region.scaled_size[0])
        assert tpl.shape[:2] == (region.template_rect[3], region.template_rect[2])
        assert tpl.shape[0] <= win.shape[0] and tpl.shape[1] <= win.shape[1]


def test_too_small_flag() -> None:
    assert make_region(Part("tiny", (100, 100, 12, 40)), SIZE).too_small
    assert not make_region(Part("ok", (100, 100, 16, 40)), SIZE).too_small


# --- Shift recovery: crops + match_to_box work end to end ---------------------------
# Uses a smooth synthetic image so this tests *geometry* only. How well real PCB
# texture survives scaling + sub-pixel drift is a scoring question for CP2
# (fine-pitch pins alias at small scales; see ROADMAP CP2 notes).

def smooth_scene(w: int = SIZE[0], h: int = SIZE[1]) -> np.ndarray:
    """Large blurred random blobs: plenty of structure, no detail finer than ~40 px."""
    rng = np.random.default_rng(1)
    noise = rng.integers(0, 256, (h // 40 + 2, w // 40 + 2, 3), dtype=np.uint8)
    return cv2.GaussianBlur(cv2.resize(noise, (w, h), interpolation=cv2.INTER_CUBIC), (0, 0), 6)


@pytest.mark.parametrize("shift", [(0, 0), (10, -8), (-15, 12), (18, 18)])
def test_known_shift_is_recovered(parts, shift) -> None:
    scene = smooth_scene()
    dx, dy = shift
    moved = cv2.warpAffine(scene, np.float32([[1, 0, dx], [0, 1, dy]]), SIZE, borderMode=cv2.BORDER_REPLICATE)
    for region in make_regions(parts):
        scores = cv2.matchTemplate(crop_window(moved, region), crop_template(scene, region), cv2.TM_CCOEFF_NORMED)
        _, best, _, loc = cv2.minMaxLoc(scores)
        _, (fdx, fdy) = match_to_box(region, loc)
        # resolution of the search is one scaled pixel = 1/s full-res px
        assert abs(fdx - dx) <= 1 / region.sx + 1e-6, (region.name, fdx, dx)
        assert abs(fdy - dy) <= 1 / region.sy + 1e-6, (region.name, fdy, dy)
        assert best > 0.95, (region.name, best)


def test_reference_matches_itself_with_zero_shift(parts, reference) -> None:
    for region in make_regions(parts):
        scores = cv2.matchTemplate(crop_window(reference, region), crop_template(reference, region), cv2.TM_CCOEFF_NORMED)
        _, best, _, loc = cv2.minMaxLoc(scores)
        assert best == pytest.approx(1.0, abs=1e-4)
        assert match_to_box(region, loc)[1] == (0.0, 0.0)


# --- parts.json rules (ARCHITECTURE.md "Data formats") ----------------------------

def good() -> dict:
    return {"reference": "r.webp", "image_size": [100, 80], "parts": [{"name": "A", "box": [10, 10, 20, 20]}]}


@pytest.mark.parametrize("mutate, msg", [
    (lambda d: d["parts"].append({"name": "A", "box": [0, 0, 5, 5]}), "duplicate"),
    (lambda d: d["parts"][0].update(name=" A"), "surrounding spaces"),
    (lambda d: d["parts"][0].update(name=""), "non-empty"),
    (lambda d: d["parts"][0].update(box=[10, 10, 0, 5]), "> 0"),
    (lambda d: d["parts"][0].update(box=[90, 10, 20, 20]), "not fully inside"),
    (lambda d: d["parts"][0].update(box=[-1, 10, 20, 20]), "not fully inside"),
    (lambda d: d["parts"][0].update(box=[10.5, 10, 20, 20]), "whole numbers"),
    (lambda d: d["parts"][0].update(box=[10, 10, 20]), "whole numbers"),
    (lambda d: d.pop("image_size"), "image_size"),
    (lambda d: d.update(parts=[]), "no parts"),
])
def test_invalid_parts_are_rejected(mutate, msg) -> None:
    data = good()
    mutate(data)
    with pytest.raises(PartsError, match=msg):
        validate_parts(data)


def test_dev_parts_file_is_valid(parts) -> None:
    assert parts.image_size == SIZE
    assert [p.name for p in parts.parts] == ["UP", "U4", "U2", "L1", "Y1", "D3"]


def test_bad_json_is_reported(tmp_path: Path) -> None:
    p = tmp_path / "parts.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(PartsError, match="not valid JSON"):
        load_parts(p)
