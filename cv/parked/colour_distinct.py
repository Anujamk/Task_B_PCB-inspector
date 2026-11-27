"""PARKED: does a part's colour stand out from the board around it?

Gated the histogram's "clear a part" path in the old ZNCC-first fusion: an
unchanged histogram only counted as evidence of presence if a missing part
*would* have changed the colours. The normalized-drop rule has no such decider.

Box histogram vs ring histogram on the full-res reference, Bhattacharyya
distance; distinct when above COLOUR_DISTINCT_MIN. Board #1: U2 0.44 (not
distinct), the other five 0.59-0.77.
"""

from __future__ import annotations

import numpy as np

from cv import config
from cv.score import bhattacharyya, hsv_histogram, ring_mask


def colour_distance_to_ring(reference: np.ndarray, box: tuple[int, int, int, int]) -> float:
    """How different the part's colours are from the board right around it."""
    x, y, w, h = box
    (x0, y0, x1, y1), mask = ring_mask(reference.shape, box)
    ring = hsv_histogram(reference[y0:y1, x0:x1], mask)
    part = hsv_histogram(reference[y:y + h, x:x + w])
    return bhattacharyya(part, ring)


def is_colour_distinct(reference: np.ndarray, box: tuple[int, int, int, int]) -> bool:
    return colour_distance_to_ring(reference, box) > config.COLOUR_DISTINCT_MIN
