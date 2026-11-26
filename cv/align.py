"""Bring a test photo into the reference image's pixel grid.

Current method: **resize-only alignment**. The test photo is resized to the
reference size; nothing is warped. This works because the task assumes the
same board shot from the same camera position: what remains is small drift
(a few pixels of shift or a fraction of a degree of rotation), and that is
absorbed later by searching a small window around each part (cv/score.py)
instead of by a global transform.

Why not a global warp right away: feature-based alignment (keypoints ->
homography -> ECC) can fail badly on repetitive PCB patterns and costs time.
It is planned for Phase 5 behind this same interface; it will return a full
homography in ``AlignInfo.matrix`` and nothing downstream has to change.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from cv import config

STATUS_OK = "ok"
STATUS_WARNING = "warning"
STATUS_FAILED = "failed"  # not produced by resize-only; reserved for feature-based alignment


@dataclass(frozen=True)
class AlignInfo:
    """What alignment did, in a form the API/UI can show directly."""

    method: str  # "resize" now; "homography" once feature-based alignment exists
    status: str  # "ok" | "warning" | "failed"
    message: str  # human-readable, empty when status is "ok"
    test_size: tuple[int, int]  # (width, height) of the photo as loaded
    ref_size: tuple[int, int]  # (width, height) of the reference
    # 3x3 matrix mapping test pixel (x, y, 1) -> reference pixel. For resize-only
    # it is diag(sx, sy, 1); a homography later uses the same field.
    matrix: np.ndarray = field(repr=False, compare=False)


def _size(img: np.ndarray) -> tuple[int, int]:
    return int(img.shape[1]), int(img.shape[0])


def align(ref: np.ndarray, test: np.ndarray) -> tuple[np.ndarray | None, AlignInfo]:
    """Resize ``test`` onto the reference grid; return ``(aligned, info)``.

    Resize-only alignment never fails: a photo of the wrong shape (including
    portrait vs landscape) is stretched and flagged with a ``"warning"``.
    ``aligned`` is typed ``| None`` because feature-based alignment (Phase 5)
    will return ``None`` with ``status == "failed"`` when its fit is rejected;
    callers then report the photo as "could not inspect" instead of scoring it.
    """
    ref_size, test_size = _size(ref), _size(test)
    (rw, rh), (tw, th) = ref_size, test_size
    sx, sy = rw / tw, rh / th
    matrix = np.diag([sx, sy, 1.0])

    def info(status: str, message: str = "") -> AlignInfo:
        return AlignInfo("resize", status, message, test_size, ref_size, matrix)

    if test_size == ref_size:
        return test.copy(), info(STATUS_OK)

    # INTER_AREA averages source pixels when shrinking (no aliasing on fine
    # traces); it is not meant for enlarging, where INTER_LINEAR is used.
    interp = cv2.INTER_AREA if tw * th > rw * rh else cv2.INTER_LINEAR
    aligned = cv2.resize(test, ref_size, interpolation=interp)

    aspect_diff = abs((tw / th) / (rw / rh) - 1.0)
    if aspect_diff > config.ASPECT_TOLERANCE:
        return aligned, info(
            STATUS_WARNING,
            f"Photo has a different shape than the reference ({tw}x{th} vs {rw}x{rh}, "
            f"{aspect_diff:.0%} aspect difference); it was stretched to fit, so results may be off.",
        )
    return aligned, info(STATUS_OK)


def map_points(matrix: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Apply a 3x3 alignment matrix to N x 2 points (test px -> reference px)."""
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
    homog = np.hstack([pts, np.ones((len(pts), 1))]) @ matrix.T
    return homog[:, :2] / homog[:, 2:3]
