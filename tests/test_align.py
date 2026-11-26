"""Tests for cv/align.py (resize-only alignment)."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from cv.align import STATUS_OK, STATUS_WARNING, align, map_points
from cv.io import load_image

DEV_DIR = Path(__file__).resolve().parent.parent / "data" / "dev"


def board(w: int, h: int) -> np.ndarray:
    """Synthetic 'board': gradient plus a white marker block at 25%/25% of the size."""
    img = np.zeros((h, w, 3), np.uint8)
    img[:, :, 1] = np.linspace(40, 200, w, dtype=np.uint8)[None, :]
    img[h // 4:h // 4 + max(2, h // 10), w // 4:w // 4 + max(2, w // 10)] = 255
    return img


def test_same_size_is_identity_copy() -> None:
    ref = board(400, 300)
    test = board(400, 300)
    out, info = align(ref, test)
    assert info.status == STATUS_OK and info.method == "resize" and info.message == ""
    np.testing.assert_array_equal(out, test)
    assert out is not test
    np.testing.assert_allclose(info.matrix, np.eye(3))


@pytest.mark.parametrize("factor", [2.0, 0.5, 3.0])
def test_scaled_photo_is_resized_to_reference(factor: float) -> None:
    ref = board(400, 300)
    test = board(int(400 * factor), int(300 * factor))
    out, info = align(ref, test)
    assert info.status == STATUS_OK
    assert out.shape == ref.shape
    np.testing.assert_allclose(np.diag(info.matrix), [1 / factor, 1 / factor, 1.0])


def test_matrix_maps_test_pixels_to_reference_pixels() -> None:
    ref, test = board(400, 300), board(1600, 1200)
    _, info = align(ref, test)
    np.testing.assert_allclose(map_points(info.matrix, [[400, 300], [1600, 1200]]), [[100, 75], [400, 300]])


def test_marker_lands_in_the_same_place_after_resize() -> None:
    ref, test = board(400, 300), board(1600, 1200)
    out, _ = align(ref, test)
    white_ref = np.argwhere(ref.min(axis=2) > 250).mean(axis=0)
    white_out = np.argwhere(out.min(axis=2) > 250).mean(axis=0)
    np.testing.assert_allclose(white_out, white_ref, atol=1.5)


def test_small_aspect_difference_is_silent() -> None:
    _, info = align(board(400, 300), board(804, 600))  # 0.5% wider
    assert info.status == STATUS_OK


def test_large_aspect_difference_warns_but_still_aligns() -> None:
    ref = board(400, 300)
    out, info = align(ref, board(840, 600))  # 5% wider
    assert info.status == STATUS_WARNING
    assert "different shape" in info.message
    assert out is not None and out.shape == ref.shape


def test_portrait_vs_landscape_is_caught_by_the_aspect_warning() -> None:
    ref = board(400, 300)
    out, info = align(ref, board(300, 400))
    assert info.status == STATUS_WARNING
    assert out is not None and out.shape == ref.shape


def test_all_dev_images_align_ok_with_identity() -> None:
    for parts_path in DEV_DIR.glob("*/parts.json"):
        folder = parts_path.parent
        parts = json.loads(parts_path.read_text(encoding="utf-8"))
        ref = load_image(folder / parts["reference"]).image
        for name in json.loads((folder / "labels.json").read_text(encoding="utf-8")):
            out, info = align(ref, load_image(folder / name).image)
            assert info.status == STATUS_OK, name
            np.testing.assert_allclose(info.matrix, np.eye(3))
