"""Tests for cv/io.py: decoding, EXIF rotation, display copy, error handling."""

from __future__ import annotations

import json
import struct
from pathlib import Path

import cv2
import numpy as np
import pytest

from cv.io import (
    ImageLoadError,
    detect_format,
    encode_jpeg,
    load_image,
    make_display_copy,
    read_jpeg_orientation,
)

DEV_DIR = Path(__file__).resolve().parent.parent / "data" / "dev"
RED = (0, 0, 255)


def make_marked_image(w: int = 200, h: int = 100) -> np.ndarray:
    """White image with a red block in the top-left corner, as stored by the 'camera'."""
    img = np.full((h, w, 3), 255, np.uint8)
    img[0:30, 0:60] = RED
    return img


def exif_app1(orientation: int, endian: str = "<") -> bytes:
    """Minimal EXIF APP1 segment holding only the Orientation tag."""
    order = b"II" if endian == "<" else b"MM"
    tiff = order + struct.pack(endian + "H", 42) + struct.pack(endian + "I", 8)
    entry = struct.pack(endian + "HHI", 0x0112, 3, 1) + struct.pack(endian + "HH", orientation, 0)
    ifd = struct.pack(endian + "H", 1) + entry + struct.pack(endian + "I", 0)
    payload = b"Exif\x00\x00" + tiff + ifd
    return b"\xff\xe1" + struct.pack(">H", len(payload) + 2) + payload


def jpeg_with_orientation(img: np.ndarray, orientation: int, endian: str = "<") -> bytes:
    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])
    assert ok
    jpg = buf.tobytes()
    return jpg[:2] + exif_app1(orientation, endian) + jpg[2:]  # right after SOI


def red_centre(img: np.ndarray) -> tuple[float, float]:
    red = (img[:, :, 2] > 200) & (img[:, :, 1] < 80) & (img[:, :, 0] < 80)
    ys, xs = np.nonzero(red)
    return xs.mean() / img.shape[1], ys.mean() / img.shape[0]


# --- EXIF rotation (roadmap check: "rotated phone photo loads upright") -------

# orientation -> (expected w, h) and which corner the top-left red block ends up in
ROTATIONS = {
    1: ((200, 100), "top-left"),
    3: ((200, 100), "bottom-right"),  # rotate 180
    6: ((100, 200), "top-right"),  # rotate 90 CW
    8: ((100, 200), "bottom-left"),  # rotate 90 CCW
}


@pytest.mark.parametrize("orientation", sorted(ROTATIONS))
@pytest.mark.parametrize("endian", ["<", ">"])
def test_exif_rotation_is_applied(orientation: int, endian: str) -> None:
    (w, h), corner = ROTATIONS[orientation]
    loaded = load_image(jpeg_with_orientation(make_marked_image(), orientation, endian))

    assert (loaded.width, loaded.height) == (w, h)
    assert loaded.orientation == orientation
    assert loaded.was_rotated == (orientation != 1)
    cx, cy = red_centre(loaded.image)
    vertical, horizontal = corner.split("-")
    assert (cx < 0.5) == (horizontal == "left"), (cx, corner)
    assert (cy < 0.5) == (vertical == "top"), (cy, corner)


def test_jpeg_without_exif_reports_orientation_1() -> None:
    loaded = load_image(encode_jpeg(make_marked_image()))
    assert loaded.orientation == 1 and not loaded.was_rotated


def test_broken_exif_does_not_block_loading() -> None:
    jpg = encode_jpeg(make_marked_image())
    broken = jpg[:2] + b"\xff\xe1\x00\x10Exif\x00\x00XXXXXXXX" + jpg[2:]
    assert read_jpeg_orientation(broken) == 1


# --- Formats -------------------------------------------------------------------

@pytest.mark.parametrize("ext, fmt", [(".png", "png"), (".webp", "webp"), (".jpg", "jpeg")])
def test_formats_load_as_bgr(ext: str, fmt: str) -> None:
    ok, buf = cv2.imencode(ext, make_marked_image())
    assert ok
    loaded = load_image(buf.tobytes())
    assert loaded.format == fmt
    assert loaded.image.shape == (100, 200, 3) and loaded.image.dtype == np.uint8


def test_grayscale_and_alpha_become_3_channel() -> None:
    gray = cv2.imencode(".png", np.full((10, 20), 128, np.uint8))[1].tobytes()
    rgba = cv2.imencode(".png", np.full((10, 20, 4), 200, np.uint8))[1].tobytes()
    assert load_image(gray).image.shape == (10, 20, 3)
    assert load_image(rgba).image.shape == (10, 20, 3)


def test_load_from_path(tmp_path: Path) -> None:
    p = tmp_path / "bild_ä.png"  # non-ASCII path: cv2.imread would fail on Windows
    p.write_bytes(cv2.imencode(".png", make_marked_image())[1].tobytes())
    assert load_image(p).width == 200


@pytest.mark.parametrize("data, msg", [
    (b"", "empty"),
    (b"hello, not an image", "unsupported"),
    (b"\xff\xd8\xff\xe0" + b"\x00" * 50, "could not decode"),
])
def test_bad_input_raises(data: bytes, msg: str) -> None:
    with pytest.raises(ImageLoadError, match=msg):
        load_image(data)


def test_detect_format_ignores_name() -> None:
    assert detect_format(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "webp"
    assert detect_format(b"GIF89a") is None


# --- Display copy --------------------------------------------------------------

def test_display_copy_shrinks_long_side() -> None:
    big = np.zeros((3000, 4000, 3), np.uint8)
    disp, scale = make_display_copy(big, max_side=1600)
    assert disp.shape[:2] == (1200, 1600)
    assert scale == pytest.approx(0.4)


def test_display_copy_never_enlarges() -> None:
    small = make_marked_image()
    disp, scale = make_display_copy(small, max_side=1600)
    assert scale == 1.0 and disp.shape == small.shape
    assert disp is not small  # a copy, safe to modify


# --- Dev data --------------------------------------------------------------------

def test_all_dev_images_load_at_reference_size() -> None:
    boards = [p.parent for p in DEV_DIR.glob("*/parts.json")]
    assert boards, "no dev boards found"
    for board in boards:
        parts = json.loads((board / "parts.json").read_text(encoding="utf-8"))
        names = [parts["reference"], *json.loads((board / "labels.json").read_text(encoding="utf-8"))]
        for name in names:
            loaded = load_image(board / name)
            assert [loaded.width, loaded.height] == parts["image_size"], name
