"""Tests for cv/align.py: resize-only alignment, feature-based alignment (homography), fallback."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from cv import config
from cv.align import (
    METHOD_HOMOGRAPHY,
    METHOD_RESIZE,
    STATUS_OK,
    STATUS_WARNING,
    AlignInfo,
    Aligner,
    align,
    align_resize,
    check_homography,
    map_points,
    part_in_view,
    valid_mask,
)
from cv.io import load_image

DEV_DIR = Path(__file__).resolve().parent.parent / "data" / "dev"
BOARD = DEV_DIR / "test_board_1"


def board(w: int, h: int) -> np.ndarray:
    """Synthetic 'board': gradient plus a white marker block at 25%/25% of the size."""
    img = np.zeros((h, w, 3), np.uint8)
    img[:, :, 1] = np.linspace(40, 200, w, dtype=np.uint8)[None, :]
    img[h // 4:h // 4 + max(2, h // 10), w // 4:w // 4 + max(2, w // 10)] = 255
    return img


@pytest.fixture(scope="module")
def reference() -> np.ndarray:
    return load_image(BOARD / "reference.webp").image


@pytest.fixture(scope="module", params=["sift", "orb"])
def aligner(request, reference) -> Aligner:
    return Aligner(reference, method=METHOD_HOMOGRAPHY, detector=request.param)


def camera_move(img: np.ndarray, ang: float = 0, zoom: float = 1.0, dx: float = 0, dy: float = 0,
                tilt: float = 0.0, out: tuple[int, int] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """A synthetic 'camera moved' photo and its known homography G (reference px -> photo px)."""
    h, w = img.shape[:2]
    G = np.vstack([cv2.getRotationMatrix2D((w / 2, h / 2), ang, zoom), [0, 0, 1]])
    G[0, 2] += dx
    G[1, 2] += dy
    if tilt:
        T = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]])
        P = np.eye(3)
        P[2, 0] = tilt / w
        G = G @ np.linalg.inv(T) @ P @ T
    ow, oh = out or (w, h)
    return cv2.warpPerspective(img, G, (ow, oh), borderMode=cv2.BORDER_REPLICATE), G


def corners(w: int, h: int) -> np.ndarray:
    return np.array([[0, 0], [w, 0], [w, h], [0, h]], float)


# --- Resize-only ---------------------------------------------------------------------------

def test_same_size_is_identity_copy() -> None:
    ref, test = board(400, 300), board(400, 300)
    out, info = align_resize((400, 300), test)
    assert info.status == STATUS_OK and info.method == METHOD_RESIZE and info.message == ""
    np.testing.assert_array_equal(out, test)
    assert out is not test
    np.testing.assert_allclose(info.matrix, np.eye(3))


@pytest.mark.parametrize("factor", [2.0, 0.5, 3.0])
def test_scaled_photo_is_resized_to_reference(factor: float) -> None:
    ref = board(400, 300)
    out, info = align_resize((400, 300), board(int(400 * factor), int(300 * factor)))
    assert info.status == STATUS_OK and out.shape == ref.shape
    np.testing.assert_allclose(np.diag(info.matrix), [1 / factor, 1 / factor, 1.0])


def test_matrix_maps_test_pixels_to_reference_pixels() -> None:
    _, info = align_resize((400, 300), board(1600, 1200))
    np.testing.assert_allclose(map_points(info.matrix, [[400, 300], [1600, 1200]]), [[100, 75], [400, 300]])


def test_marker_lands_in_the_same_place_after_resize() -> None:
    ref = board(400, 300)
    out, _ = align_resize((400, 300), board(1600, 1200))
    white_ref = np.argwhere(ref.min(axis=2) > 250).mean(axis=0)
    white_out = np.argwhere(out.min(axis=2) > 250).mean(axis=0)
    np.testing.assert_allclose(white_out, white_ref, atol=1.5)


def test_small_aspect_difference_is_silent() -> None:
    _, info = align_resize((400, 300), board(804, 600))  # 0.5% wider
    assert info.status == STATUS_OK and not info.stretched


@pytest.mark.parametrize("size", [(840, 600), (300, 400)])  # 5% wider; portrait vs landscape
def test_other_shape_warns_but_still_aligns(size) -> None:
    out, info = align_resize((400, 300), board(*size))
    assert info.status == STATUS_WARNING and "different shape" in info.stretched
    assert out.shape == (300, 400, 3)


def test_resize_method_never_looks_for_features(reference) -> None:
    out, info = Aligner(reference, method=METHOD_RESIZE).align(camera_move(reference, dx=60)[0])
    assert info.method == METHOD_RESIZE and info.status == STATUS_OK and info.inliers == 0


# --- Feature-based: known camera moves are undone -----------------------------------------

@pytest.mark.parametrize("move", [
    dict(dx=60, dy=-40), dict(ang=5), dict(ang=10), dict(zoom=1.2), dict(zoom=0.8),
    dict(tilt=0.15), dict(ang=-4, zoom=1.1, dx=-30, dy=25, tilt=0.08),
], ids=["shift", "rot5", "rot10", "closer", "further", "tilt", "mixed"])
def test_known_camera_move_is_recovered(aligner, reference, move) -> None:
    photo, G = camera_move(reference, **move)
    out, info = aligner.align(photo)
    assert info.method == METHOD_HOMOGRAPHY and info.status == STATUS_OK and not info.fallback_reason
    h, w = reference.shape[:2]
    truth = map_points(np.linalg.inv(G), corners(w, h))  # photo corners -> reference px
    assert np.abs(map_points(info.matrix, corners(w, h)) - truth).max() < 1.0
    assert out.shape == reference.shape


def test_photo_with_more_pixels_and_another_shape_is_not_stretched(aligner, reference) -> None:
    """A 4:3 '12 MP' photo of a 3:2 reference: a homography maps it without stretching."""
    h, w = reference.shape[:2]
    photo, G = camera_move(reference, zoom=0.9, out=(int(h * 4 / 3), h))  # crop to 4:3
    photo = cv2.resize(photo, (4000, 3000), interpolation=cv2.INTER_CUBIC)
    out, info = aligner.align(photo)
    assert info.method == METHOD_HOMOGRAPHY and not info.stretched
    S = np.diag([photo.shape[1] / (h * 4 / 3), 3000 / h, 1.0])  # 4:3 crop px -> 12 MP px
    truth = map_points(np.linalg.inv(S @ G), [[1000, 1000], [3000, 2000]])
    assert np.abs(map_points(info.matrix, [[1000, 1000], [3000, 2000]]) - truth).max() < 1.5


def test_warp_puts_the_board_back_in_place(reference) -> None:
    photo, _ = camera_move(reference, ang=6, dx=40)
    out, _ = Aligner(reference, method=METHOD_HOMOGRAPHY).align(photo)
    inner = (slice(100, -100), slice(100, -100))  # away from the black fill
    diff = np.abs(out[inner].astype(int) - reference[inner].astype(int)).mean()
    assert diff < 6, diff


# --- Feature-based: unmoved photos are not resampled (snap) -----------------------------

def test_all_dev_photos_snap_to_resize_only() -> None:
    """Dev photos drift <= ~9 px: the fit is found, but no warp (it would only blur)."""
    for parts_path in DEV_DIR.glob("*/parts.json"):
        folder = parts_path.parent
        ref = load_image(folder / json.loads(parts_path.read_text(encoding="utf-8"))["reference"]).image
        al = Aligner(ref, method=METHOD_HOMOGRAPHY)
        for name in json.loads((folder / "labels.json").read_text(encoding="utf-8")):
            out, info = al.align(load_image(folder / name).image)
            assert info.method == METHOD_RESIZE and info.status == STATUS_OK, (name, info.fallback_reason)
            assert info.inliers >= config.ALIGN_MIN_INLIERS, name
            np.testing.assert_allclose(info.matrix, np.eye(3))


def test_reference_itself_snaps_exactly(reference) -> None:
    out, info = Aligner(reference, method=METHOD_HOMOGRAPHY).align(reference)
    assert info.method == METHOD_RESIZE and info.inliers > 0
    np.testing.assert_array_equal(out, reference)


# --- Feature-based: wrong fits fall back to resize-only -----------------------------------

@pytest.mark.parametrize("make", [
    lambda r: np.random.default_rng(0).integers(0, 256, r.shape, np.uint8),  # noise
    lambda r: np.full_like(r, 128),  # blank
    lambda r: cv2.flip(r, 1),  # mirrored
    lambda r: camera_move(r, zoom=3.0)[0],  # far too close
], ids=["noise", "blank", "mirrored", "zoom3"])
def test_unbelievable_fit_falls_back_with_a_reason(aligner, reference, make) -> None:
    out, info = aligner.align(make(reference))
    assert info.method == METHOD_RESIZE and info.status == STATUS_WARNING and info.fallback_reason
    assert "Couldn't line the photo up" in info.message and out.shape == reference.shape


@pytest.mark.parametrize("H, reason", [
    (np.diag([-1.0, 1.0, 1.0]) + [[0, 0, 1000], [0, 0, 0], [0, 0, 0]], "mirror"),
    (np.diag([1.0, 1.5, 1.0]), "squashes"),
    (np.diag([3.0, 3.0, 1.0]), "zoom"),
    (np.array([[1.0, 0, 0], [0, 1.0, 0], [0.001, 0, 1.0]]), "tilt"),
    (np.array([[1.0, 0, 900], [0, 1.0, 0], [0, 0, 1.0]]), "covers too little"),
], ids=["mirror", "squash", "zoom", "tilt", "coverage"])
def test_each_sanity_check_rejects_its_case(H, reason) -> None:
    spread = np.array([[0, 0], [1000, 0], [1000, 800], [0, 800]], float)
    assert reason in check_homography(H, (1264, 848), (1264, 848), spread)


def test_bunched_inliers_are_rejected() -> None:
    clump = np.array([[10, 10], [60, 10], [60, 60], [10, 60]], float)
    assert "bunched" in check_homography(np.eye(3), (1264, 848), (1264, 848), clump)
    spread = np.array([[0, 0], [1000, 0], [1000, 800], [0, 800]], float)
    assert check_homography(np.eye(3), (1264, 848), (1264, 848), spread) == ""


def test_alignment_is_deterministic(reference) -> None:
    photo, _ = camera_move(reference, ang=3, dx=30)
    a = [Aligner(reference, method=METHOD_HOMOGRAPHY).align(photo)[1].matrix for _ in range(2)]
    np.testing.assert_array_equal(a[0], a[1])


def test_unknown_detector_is_an_error(reference) -> None:
    with pytest.raises(ValueError, match="ALIGN_DETECTOR"):
        Aligner(reference, method=METHOD_HOMOGRAPHY, detector="akaze").align(reference)


# --- Helpers for inspect: what the photo covers ------------------------------------------

def homography_info(H: np.ndarray, test_size=(1264, 848), ref_size=(1264, 848)) -> AlignInfo:
    return AlignInfo(METHOD_HOMOGRAPHY, STATUS_OK, "", test_size, ref_size, H)


def test_valid_mask_marks_where_the_photo_reaches() -> None:
    shift = np.array([[1.0, 0, 200], [0, 1.0, 0], [0, 0, 1.0]])  # photo x 0 -> ref x 200
    m = valid_mask(homography_info(shift), (632, 424))  # half-size grid
    assert not m[:, :95].any() and m[:, 105:].all()
    resize = AlignInfo(METHOD_RESIZE, STATUS_OK, "", (1264, 848), (1264, 848), np.eye(3))
    assert valid_mask(resize, (100, 50)).all()


def test_part_in_view_share() -> None:
    shift = np.array([[1.0, 0, 200], [0, 1.0, 0], [0, 0, 1.0]])
    info = homography_info(shift)
    assert part_in_view(info, (300, 100, 100, 100)) == pytest.approx(1.0)
    assert part_in_view(info, (150, 100, 100, 100)) == pytest.approx(0.5)
    assert part_in_view(info, (0, 100, 100, 100)) == pytest.approx(0.0)


def test_one_off_align_function_uses_the_configured_method(reference) -> None:
    _, info = align(reference, camera_move(reference, ang=5)[0])
    assert info.method == config.ALIGN_METHOD
