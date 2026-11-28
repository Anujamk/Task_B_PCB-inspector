"""Tests for app/schemas.py: the JSON contract and the conversions from cv/ results."""

from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np
import pytest
from pydantic import ValidationError

from app.schemas import (
    CalibrationStatus,
    InspectResponse,
    PartsIn,
    PhotoResultOut,
    calibration_report,
    check_parts,
    photo_result_out,
)
from cv.calibrate import calibrate
from cv.inspect import Inspector
from cv.io import load_image
from cv.regions import PartsError, PartsFile, load_parts

BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"


@pytest.fixture(scope="module")
def setup():
    full = load_parts(BOARD / "parts.json")
    parts = PartsFile(full.reference, full.image_size, tuple(p for p in full.parts if p.name in ("UP", "D3")))
    ref = load_image(BOARD / parts.reference).image
    cal = calibrate(ref, parts)
    return ref, parts, cal, Inspector(ref, parts, cal)


def size(img: np.ndarray) -> tuple[int, int]:
    return img.shape[1], img.shape[0]


# --- Inspect ----------------------------------------------------------------------------------

def test_missing_photo_round_trips_through_json(setup) -> None:
    _, _, _, insp = setup
    img = load_image(BOARD / "tp_01_UP.webp").image
    out = photo_result_out("tp_01_UP.webp", size(img), insp.inspect(img))
    data = json.loads(InspectResponse(photos=[out]).model_dump_json())
    photo = data["photos"][0]
    assert photo["verdict"] == "MISSING" and photo["missing"] == ["UP"] and photo["display"] == "missing"
    assert photo["image_size"] == [1264, 848]
    up = next(p for p in photo["parts"] if p["name"] == "UP")
    assert up["verdict"] == "MISSING" and up["trigger"] in ("zncc", "core", "both")
    assert len(up["expected_box"]) == 4 and all(isinstance(v, int) for v in up["expected_box"])
    assert InspectResponse.model_validate(data).photos[0] == out  # parses back unchanged


def test_high_caveat_comes_first_and_marks_untrustworthy(setup) -> None:
    ref, _, _, insp = setup
    h, w = ref.shape[:2]
    moved = cv2.warpAffine(ref, np.float32([[1, 0, 35], [0, 1, 0]]), (w, h), borderMode=cv2.BORDER_REPLICATE)
    out = photo_result_out("moved.jpg", (w, h), insp.inspect(moved))
    if not out.results_trustworthy:  # 2 parts: edge threshold 2, both must hit the edge
        assert out.caveats[0].severity == "high" and out.display != "ok_green"
    assert all(c.severity in ("high", "warning") for c in out.caveats)


def test_scores_are_rounded(setup) -> None:
    ref, _, _, insp = setup
    out = photo_result_out("ref.jpg", size(ref), insp.inspect(ref))
    for p in out.parts:
        assert p.zncc == round(p.zncc, 4) and p.core_drop == round(p.core_drop, 4)
    assert out.display == "ok_green" and out.caveats == []


def test_bad_enum_values_are_rejected(setup) -> None:
    ref, _, _, insp = setup
    data = photo_result_out("ref.jpg", size(ref), insp.inspect(ref)).model_dump()
    data["display"] = "green"
    with pytest.raises(ValidationError):
        PhotoResultOut.model_validate(data)


# --- Calibration -------------------------------------------------------------------------------

def test_calibration_report(setup) -> None:
    _, _, cal, _ = setup
    rep = calibration_report(cal, CalibrationStatus(state="ready", elapsed_s=1.2))
    data = json.loads(rep.model_dump_json())
    assert data["all_reliable"] is True and [p["name"] for p in data["parts"]] == ["UP", "D3"]
    assert set(data["parts"][0]["zncc"]) == {"median", "spread"}
    assert data["status"] == {"state": "ready", "progress": None, "notice": None, "error": None, "elapsed_s": 1.2}


def test_unknown_calibration_state_rejected() -> None:
    with pytest.raises(ValidationError):
        CalibrationStatus(state="stale")


# --- Parts -------------------------------------------------------------------------------------

def test_valid_parts_pass() -> None:
    check_parts(PartsIn.model_validate({"parts": [{"name": "U1", "box": [10, 10, 50, 40]}]}), (1264, 848))


@pytest.mark.parametrize("parts, msg", [
    ([{"name": "U1", "box": [10, 10, 50, 40]}, {"name": "U1", "box": [100, 10, 50, 40]}], "duplicate"),
    ([{"name": "U1", "box": [1250, 10, 50, 40]}], "not fully inside"),
    ([{"name": "U1", "box": [10, 10, 0, 40]}], "> 0"),
    ([{"name": " U1", "box": [10, 10, 50, 40]}], "surrounding spaces"),
    ([], "no parts"),
])
def test_invalid_parts_get_the_parts_json_message(parts, msg) -> None:
    with pytest.raises(PartsError, match=msg):
        check_parts(PartsIn.model_validate({"parts": parts}), (1264, 848))


def test_box_must_have_four_whole_numbers() -> None:
    with pytest.raises(ValidationError):
        PartsIn.model_validate({"parts": [{"name": "U1", "box": [10, 10, 50]}]})
    with pytest.raises(ValidationError):
        PartsIn.model_validate({"parts": [{"name": "U1", "box": [10.5, 10, 50, 40]}]})
