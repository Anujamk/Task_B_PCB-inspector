"""PARKED: per-part colour correction from the ring of board around a part.

Was applied to the test box before the HSV histogram score (CP2, DECISIONS #6)
so a white-balance tint between photos did not look like a change: a +-10%
tint moved present parts to 0.60-0.75 without it, <= 0.04 with it.

Why the ring: it is board right next to the part, so it sees the same light as
the part (handles uneven light, unlike one gain per photo), and it excludes the
box, so a missing part does not bend its own correction.

Usage (reference once, then per test photo):

    ref_rect, ref_sel = ring_geometry(reference.shape, box)
    ref_mean = ring_mean(reference, ref_rect, ref_sel)
    gains = colour_gains(ref_mean, ring_mean(test, ref_rect, ref_sel))
    corrected_box = apply_gains(test_box, gains)
"""

from __future__ import annotations

import numpy as np

from cv import config
from cv.score import ring_mask


def ring_geometry(image_shape: tuple[int, ...], box: tuple[int, int, int, int]) -> tuple[tuple[int, int, int, int], np.ndarray]:
    """Ring rect (x0, y0, x1, y1) and boolean mask of ring pixels inside it."""
    rect, mask = ring_mask(image_shape, box)
    return rect, mask.astype(bool)


def ring_mean(image: np.ndarray, rect: tuple[int, int, int, int], sel: np.ndarray) -> np.ndarray:
    """Mean B, G, R over the ring pixels."""
    x0, y0, x1, y1 = rect
    return image[y0:y1, x0:x1][sel].astype(np.float64).mean(axis=0)


def colour_gains(ref_mean: np.ndarray, test_mean: np.ndarray) -> np.ndarray:
    """Per-channel gains mapping the test ring's colour onto the reference ring's, clamped."""
    gains = ref_mean / np.maximum(test_mean, 1.0)
    return np.clip(gains, config.WB_GAIN_MIN, config.WB_GAIN_MAX)


def apply_gains(bgr: np.ndarray, gains: np.ndarray) -> np.ndarray:
    return np.clip(bgr.astype(np.float32) * gains.astype(np.float32), 0, 255).astype(np.uint8)
