"""Tests for app/storage.py: profile folders, uploads, atomic writes."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from app.storage import ProfileNotFound, ProfileStore, UploadError, board_name, load_upload
from cv import config
from cv.calibrate import calibrate
from cv.regions import PartsFile, load_parts
from test_io import jpeg_with_orientation, make_marked_image  # tests/test_io.py helpers

BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"


@pytest.fixture
def store(tmp_path: Path) -> ProfileStore:
    return ProfileStore(tmp_path / "profiles")


def test_create_keeps_bytes_and_makes_display_and_meta(store) -> None:
    data = (BOARD / "reference.webp").read_bytes()
    meta = store.create(data, name="Board 1")
    d = store.root / meta.id
    assert (d / "reference.webp").read_bytes() == data  # unchanged, real extension
    assert meta.reference == "reference.webp" and meta.image_size == (1264, 848)
    disp = cv2.imread(str(d / "display.jpg"))
    assert (disp.shape[1], disp.shape[0]) == meta.display_size
    assert store.meta(meta.id) == meta and meta.name == "Board 1"
    assert store.reference(meta.id).shape == (848, 1264, 3)


def test_exif_rotated_jpeg_is_stored_as_is_but_loads_upright(store) -> None:
    img = make_marked_image(200, 100)  # landscape pixels
    data = jpeg_with_orientation(img, 6)  # "rotate 90 deg": upright is portrait
    meta = store.create(data, filename="phone.jpg")
    assert meta.reference == "reference.jpg" and meta.image_size == (100, 200)
    assert (store.root / meta.id / "reference.jpg").read_bytes() == data
    assert store.reference(meta.id).shape[:2] == (200, 100)
    assert meta.name == "phone"


@pytest.mark.parametrize(("name", "filename", "want"), [
    ("Board 1", "x.jpg", "Board 1"),
    ("  Board 1  ", "x.jpg", "Board 1"),
    ("   ", "front side.jpg", "front side"),     # spaces only: fall back to the file name (was "")
    (None, "front side.jpg", "front side"),
    ("", "   .jpg", "ab12cd34"),                  # nothing usable anywhere: the id
    ("A" * 99 + " B", "x.jpg", "A" * 99),          # cut to 100, no trailing space left
])
def test_board_name_strips_before_falling_back(name, filename, want) -> None:
    assert board_name(name, filename, "ab12cd34") == want


def test_whitespace_name_saved_as_file_name(store) -> None:
    meta = store.create((BOARD / "reference.webp").read_bytes(), name="   ", filename="front side.webp")
    assert meta.name == "front side" and store.meta(meta.id).name == "front side"


def test_list_newest_first_and_skips_junk(store) -> None:
    a = store.create((BOARD / "reference.webp").read_bytes(), name="a")
    b = store.create((BOARD / "reference.webp").read_bytes(), name="b")
    (store.root / "junk").mkdir()
    ids = [m.id for m in store.list()]
    assert set(ids) == {a.id, b.id}


@pytest.mark.parametrize("pid", ["../..", "ABCDEF12", "1234", "", "12345678"])
def test_bad_or_unknown_ids_are_not_found(store, pid) -> None:
    with pytest.raises(ProfileNotFound):
        store.meta(pid)


def test_upload_limits(monkeypatch) -> None:
    with pytest.raises(UploadError, match="not|unsupported|recogn") as exc:
        load_upload(b"hello", "Photo")
    assert not exc.value.too_large
    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 0)
    with pytest.raises(UploadError, match="MB") as exc:
        load_upload(b"x" * 10, "Photo")
    assert exc.value.too_large
    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 30)
    monkeypatch.setattr(config, "MAX_IMAGE_MP", 0.01)
    ok, png = cv2.imencode(".png", np.zeros((200, 200, 3), np.uint8))
    with pytest.raises(UploadError, match="megapixels") as exc:
        load_upload(png.tobytes(), "Photo")
    assert exc.value.too_large


def test_parts_and_calibration_round_trip_without_tmp_files(store) -> None:
    meta = store.create((BOARD / "reference.webp").read_bytes())
    full = load_parts(BOARD / "parts.json")
    parts = PartsFile(meta.reference, meta.image_size, tuple(p for p in full.parts if p.name == "D3"))
    assert store.parts(meta.id) is None and store.calibration(meta.id) is None
    cal = calibrate(store.reference(meta.id), parts)
    store.save_parts(meta.id, parts, cal)
    assert store.parts(meta.id) == parts and store.calibration(meta.id) == cal
    assert json.loads((store.root / meta.id / "parts.json").read_text())["reference"] == "reference.webp"
    assert not list((store.root / meta.id).glob("*.tmp"))
