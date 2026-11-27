"""Tests for cv/parked/ (colour gains, colour_distinct). Delete with the folder."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pytest

from cv import config
from cv.io import load_image
from cv.parked.colour_distinct import colour_distance_to_ring, is_colour_distinct
from cv.parked.colour_gains import apply_gains, colour_gains, ring_geometry, ring_mean
from cv.regions import load_parts
from cv.score import bhattacharyya, hsv_histogram

BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"
SIZE = (1264, 848)
CHIP = (300, 250, 120, 80)


@pytest.fixture(scope="module")
def parts():
    return load_parts(BOARD / "parts.json")


@pytest.fixture(scope="module")
def reference(parts):
    return load_image(BOARD / parts.reference).image


def board(seed: int = 0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    img = np.full((SIZE[1], SIZE[0], 3), (40, 120, 40), np.uint8)
    return np.clip(img + rng.normal(0, 6, img.shape), 0, 255).astype(np.uint8)


def with_block(img: np.ndarray, colour) -> np.ndarray:
    out = img.copy()
    x, y, w, h = CHIP
    cv2.rectangle(out, (x + 10, y + 12), (x + w - 10, y + h - 12), colour, -1)
    return out


@pytest.mark.parametrize("bgr_gain", [(0.9, 1.0, 1.1), (1.1, 1.0, 0.9), (1.0, 1.1, 1.0)])
def test_tint_is_undone_by_ring_gains(parts, reference, bgr_gain) -> None:
    """+-10% white-balance tint: the ring gains invert it and the box histogram comes back."""
    tinted = np.clip(reference.astype(np.float32) * np.array(bgr_gain), 0, 255).astype(np.uint8)
    for p in parts.parts:
        x, y, w, h = p.box
        rect, sel = ring_geometry(reference.shape, p.box)
        gains = colour_gains(ring_mean(reference, rect, sel), ring_mean(tinted, rect, sel))
        assert gains == pytest.approx([1 / g for g in bgr_gain], abs=0.03), p.name
        fixed = apply_gains(tinted[y:y + h, x:x + w], gains)
        d = bhattacharyya(hsv_histogram(reference[y:y + h, x:x + w]), hsv_histogram(fixed))
        assert d < 0.1, (p.name, d)


def test_colour_gains_are_clamped() -> None:
    g = colour_gains(np.array([200.0, 100.0, 100.0]), np.array([10.0, 100.0, 1000.0]))
    assert g[0] == config.WB_GAIN_MAX and g[1] == pytest.approx(1.0) and g[2] == config.WB_GAIN_MIN


def test_colour_distinct_red_on_green_but_not_green_on_green() -> None:
    red = with_block(board(0), (30, 30, 200))
    green = with_block(board(0), (30, 100, 30))
    assert is_colour_distinct(red, CHIP)
    assert not is_colour_distinct(green, CHIP)
    assert colour_distance_to_ring(red, CHIP) > colour_distance_to_ring(green, CHIP)


def test_dev_board_colour_distinct_values(parts, reference) -> None:
    """CP2 numbers: U2 is the only part on board #1 that is not colour-distinct."""
    flags = {p.name: is_colour_distinct(reference, p.box) for p in parts.parts}
    assert flags == {"UP": True, "U4": True, "U2": False, "L1": True, "Y1": True, "D3": True}
