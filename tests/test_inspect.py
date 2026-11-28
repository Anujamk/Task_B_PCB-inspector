"""Tests for cv/inspect.py: verdicts, boxes in test-photo px, photo-quality caveats, stale calibration."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import cv2
import numpy as np
import pytest

from cv import config
from cv.calibrate import StaleCalibrationError, calibrate
from cv.inspect import (
    DISPLAY_MISSING,
    DISPLAY_OK_AMBER,
    DISPLAY_OK_GREEN,
    HIGH,
    MISSING,
    OK,
    PRESENT,
    Inspector,
    inspect_photos,
)
from cv.io import load_image
from cv.regions import PartsFile, load_parts

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "data" / "dev" / "test_board_1"
CM = ROOT / "results" / "normalized_drop" / "images"  # colour-matched images (tools/make_colour_matched.py)
LABELS = json.loads((BOARD / "labels.json").read_text(encoding="utf-8"))
CM_LABELS = json.loads((CM / "labels_colour_matched.json").read_text(encoding="utf-8"))
DEV = [(BOARD / f, lab) for f, lab in LABELS.items()] + [(CM / f, lab) for f, lab in CM_LABELS.items()]
QUALITY_CODES = {"camera_moved", "too_dark", "too_bright", "blurry"}


# --- Fixtures ------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def reference():
    return load_image(BOARD / "reference.webp").image


@pytest.fixture(scope="module")
def parts():
    return load_parts(BOARD / "parts.json")


@pytest.fixture(scope="module")
def parts11():
    return load_parts(BOARD / "parts_experiment.json")


def subset(pf: PartsFile, *names: str) -> PartsFile:
    return PartsFile(pf.reference, pf.image_size, tuple(p for p in pf.parts if p.name in names))


@pytest.fixture(scope="module")
def cal(parts, reference):
    return calibrate(reference, parts)


@pytest.fixture(scope="module")
def inspector(reference, parts, cal):
    return Inspector(reference, parts, cal)


@pytest.fixture(scope="module")
def inspector11(reference, parts11):
    return Inspector(reference, parts11, calibrate(reference, parts11))


@pytest.fixture(scope="module")
def dev_results(inspector11):
    return {path.name: (inspector11.inspect(load_image(path).image), lab) for path, lab in DEV}


def shifted(img: np.ndarray, dx: float, dy: float) -> np.ndarray:
    h, w = img.shape[:2]
    return cv2.warpAffine(img, np.float32([[1, 0, dx], [0, 1, dy]]), (w, h), borderMode=cv2.BORDER_REPLICATE)


def gain(img: np.ndarray, g: float) -> np.ndarray:
    return np.clip(img.astype(np.float32) * g, 0, 255).astype(np.uint8)


def blur(img: np.ndarray, sigma: float) -> np.ndarray:
    return cv2.GaussianBlur(img, (0, 0), sigma)


def codes(res) -> set[str]:
    return {c.code for c in res.caveats}


def verdicts(res) -> list[tuple[str, str]]:
    return [(p.name, p.verdict) for p in res.parts]


# --- Verdicts on every labelled photo ----------------------------------------------------

@pytest.mark.parametrize("fname", sorted(LABELS))
def test_every_dev_photo_gets_the_labelled_verdict(inspector, parts, fname) -> None:
    res = inspector.inspect(load_image(BOARD / fname).image)
    expected = {n for n in LABELS[fname]["missing"] if n in {p.name for p in parts.parts}}
    assert set(res.missing) == expected, (fname, [(p.name, round(p.zncc_drop, 1), round(p.core_drop, 1))
                                                  for p in res.parts])
    assert res.verdict == (MISSING if expected else OK)
    assert res.display == (DISPLAY_MISSING if expected else res.display)
    for p in res.parts:
        assert (p.trigger is None) == (p.verdict == PRESENT), p
        assert p.k == inspector.k


def test_all_40_dev_photos_correct_with_11_parts(dev_results) -> None:
    for name, (res, lab) in dev_results.items():
        assert set(res.missing) == set(lab["missing"]), name


def test_tp_11_with_6_parts_is_missing_with_many_missing_caveat(inspector) -> None:
    res = inspector.inspect(load_image(BOARD / "tp_11_UP_U2_L1_Y1_D3.webp").image)
    assert res.verdict == MISSING and set(res.missing) == {"UP", "U2", "L1", "Y1", "D3"}
    assert "many_missing" in codes(res) and res.results_trustworthy


def test_two_part_board_with_both_parts_missing(reference, parts) -> None:
    two = subset(parts, "UP", "U2")
    res = Inspector(reference, two, calibrate(reference, two)).inspect(
        load_image(BOARD / "tp_09_UP_U2_D3.webp").image)
    assert res.verdict == MISSING and set(res.missing) == {"UP", "U2"}  # no special status; caveats allowed


# --- Boxes in test-photo px -----------------------------------------------------------

def test_reference_itself_is_a_plain_green_ok(inspector, parts, reference) -> None:
    res = inspector.inspect(reference)
    assert res.verdict == OK and res.display == DISPLAY_OK_GREEN and res.caveats == () and res.results_trustworthy
    assert res.checks.brightness_ratio == pytest.approx(1.0) and res.checks.sharpness_ratio == pytest.approx(1.0)
    for p, part in zip(res.parts, parts.parts):
        assert p.expected_box == part.box and p.matched_box == part.box and p.offset == (0.0, 0.0)


def test_boxes_follow_the_photo_size(inspector, parts, reference) -> None:
    """A photo at half the reference size: boxes come back in that photo's pixels."""
    h, w = reference.shape[:2]
    res = inspector.inspect(cv2.resize(reference, (w // 2, h // 2), interpolation=cv2.INTER_AREA))
    for p, part in zip(res.parts, parts.parts):
        x, y, bw, bh = part.box
        ex = p.expected_box
        assert abs(ex[0] - x / 2) <= 1 and abs(ex[1] - y / 2) <= 1, (p.name, ex, part.box)
        assert abs(ex[2] - bw / 2) <= 1 and abs(ex[3] - bh / 2) <= 1, (p.name, ex, part.box)


def test_offset_reports_the_drift(inspector, reference) -> None:
    res = inspector.inspect(shifted(reference, 8, -6))
    assert res.verdict == OK
    for p in res.parts:
        assert abs(p.offset[0] - 8) <= 4 and abs(p.offset[1] + 6) <= 4, (p.name, p.offset)


# --- Edge rule (HIGH) --------------------------------------------------------------------

def test_one_missing_part_of_three_at_the_edge_does_not_fire(reference, parts11) -> None:
    three = subset(parts11, "UP", "D3", "R1")
    res = Inspector(reference, three, calibrate(reference, three)).inspect(
        load_image(CM / "cm_flat_same_colour_UP.png").image)  # missing UP's match wanders to its window edge
    assert res.missing == ("UP",)
    assert res.checks.edge_count == 1 and res.checks.edge_threshold == 2
    assert "camera_moved" not in codes(res) and res.results_trustworthy


def test_shift_beyond_tolerance_fires_high_but_keeps_verdicts(inspector11, reference) -> None:
    res = inspector11.inspect(shifted(reference, 35, 0))  # tolerance 19 px
    assert res.checks.edge_threshold == 4 and res.checks.edge_count >= 4
    cav = next(c for c in res.caveats if c.code == "camera_moved")
    assert cav.severity == HIGH and "Retake the photo from the reference position" in cav.message
    assert not res.results_trustworthy and res.display != DISPLAY_OK_GREEN
    assert len(res.parts) == 11 and res.verdict in (OK, MISSING)


def test_display_ok_amber_when_edge_rule_forced(inspector, reference, monkeypatch) -> None:
    monkeypatch.setattr(config, "QUALITY_EDGE_MIN_PARTS", 0)
    monkeypatch.setattr(config, "QUALITY_EDGE_MIN_FRAC", 0.0)
    res = inspector.inspect(reference)
    assert res.verdict == OK and res.display == DISPLAY_OK_AMBER and not res.results_trustworthy


# --- Soft caveats (WARNING) -------------------------------------------------------------

@pytest.mark.parametrize("make, code", [
    (lambda r: gain(r, 0.6), "too_dark"),
    (lambda r: gain(r, 1.4), "too_bright"),
    (lambda r: blur(r, 3), "blurry"),
])
def test_soft_caveat_fires_on_its_case(inspector11, reference, make, code) -> None:
    res = inspector11.inspect(make(reference))
    assert code in codes(res), (res.checks, codes(res))
    assert all(c.severity == "warning" for c in res.caveats if c.code == code)
    assert res.display != DISPLAY_OK_GREEN


def test_no_quality_caveat_on_any_dev_photo(dev_results) -> None:
    for name, (res, _) in dev_results.items():
        assert not codes(res) & QUALITY_CODES, (name, res.checks, codes(res))


def test_lowest_good_sharpness_is_well_above_the_limit(dev_results) -> None:
    low = min(res.checks.sharpness_ratio for res, _ in dev_results.values())
    assert low > 3 * config.QUALITY_SHARPNESS_MIN, low


@pytest.mark.parametrize("g", [0.4, 0.6, 0.8, 1.2, 1.4])
def test_sharpness_is_independent_of_brightness(inspector11, reference, g) -> None:
    """Brightness-normalised Laplacian: an exposure change alone must not read as blur."""
    assert inspector11.inspect(gain(reference, g)).checks.sharpness_ratio >= 0.7


def test_x1_6_brightness_fires_brightness_only(inspector11, reference) -> None:
    """x1.6 reads lower (~0.56) because highlights clip at 255 and real edge
    contrast is lost; still far above the blur limit, so only too_bright fires."""
    res = inspector11.inspect(gain(reference, 1.6))
    assert res.checks.sharpness_ratio >= config.QUALITY_SHARPNESS_MIN
    assert "too_bright" in codes(res) and "blurry" not in codes(res)


def test_many_missing_fires_only_above_half(inspector11, reference, dev_results) -> None:
    """Fires only when more than half are truly or falsely missing; verdict unchanged."""
    res = inspector11.inspect(blur(reference, 6))
    assert "many_missing" in codes(res) and res.verdict == MISSING
    for name, (r, _) in dev_results.items():
        assert ("many_missing" in codes(r)) == (len(r.missing) > len(r.parts) / 2), name


# --- Caveats never change verdicts ---------------------------------------------------------

def no_caveats(monkeypatch) -> None:
    monkeypatch.setattr(config, "QUALITY_EDGE_MIN_PARTS", 10**6)
    monkeypatch.setattr(config, "QUALITY_BRIGHTNESS_MIN", 0.0)
    monkeypatch.setattr(config, "QUALITY_BRIGHTNESS_MAX", float("inf"))
    monkeypatch.setattr(config, "QUALITY_SHARPNESS_MIN", 0.0)
    monkeypatch.setattr(config, "QUALITY_MANY_MISSING_FRAC", 1.0)


@pytest.mark.parametrize("make, code", [
    (lambda r: shifted(r, 35, 0), "camera_moved"),
    (lambda r: gain(r, 0.6), "too_dark"),
    (lambda r: gain(r, 1.4), "too_bright"),
    (lambda r: blur(r, 3), "blurry"),
    (lambda r: blur(r, 6), "many_missing"),
])
def test_verdicts_identical_with_and_without_the_caveat(inspector11, reference, monkeypatch, make, code) -> None:
    photo = make(reference)
    with_cav = inspector11.inspect(photo)
    assert code in codes(with_cav)
    no_caveats(monkeypatch)
    without = inspector11.inspect(photo)
    assert code not in codes(without)
    assert verdicts(with_cav) == verdicts(without) and with_cav.verdict == without.verdict


# --- Calibration state -----------------------------------------------------------------

def test_stale_settings_raise(reference, parts, cal) -> None:
    stale = dataclasses.replace(cal, settings={**cal.settings, "n_jitter": 7})
    with pytest.raises(StaleCalibrationError, match="settings changed"):
        Inspector(reference, parts, stale)


def test_changed_parts_raise(reference, parts, cal) -> None:
    fewer = PartsFile(parts.reference, parts.image_size, parts.parts[:-1])
    with pytest.raises(StaleCalibrationError, match="parts changed"):
        Inspector(reference, fewer, cal)


def test_unreliable_part_turns_ok_amber(reference, parts, cal) -> None:
    weak = dataclasses.replace(cal.parts["D3"], reliable=False, warnings=("body looks like the board",))
    res = Inspector(reference, parts, dataclasses.replace(cal, parts={**cal.parts, "D3": weak})).inspect(reference)
    assert res.verdict == OK and res.display == DISPLAY_OK_AMBER and res.results_trustworthy
    assert any(c.code == "unreliable_part" and c.message.startswith("D3:") for c in res.caveats)


def test_unreliable_missing_part_still_counts(reference, parts, cal) -> None:
    weak = dataclasses.replace(cal.parts["UP"], reliable=False, warnings=("x",))
    insp = Inspector(reference, parts, dataclasses.replace(cal, parts={**cal.parts, "UP": weak}))
    assert "UP" in insp.inspect(load_image(BOARD / "tp_01_UP.webp").image).missing


def test_stretched_photo_gets_a_caveat(inspector, reference) -> None:
    h, w = reference.shape[:2]
    res = inspector.inspect(cv2.resize(reference, (w, int(h * 1.3))))
    assert res.alignment.status == "warning" and "stretched" in codes(res)


def test_progress_is_reported_per_part(reference, parts) -> None:
    calls = []
    calibrate(reference, subset(parts, "UP", "U4"), progress=lambda d, t: calls.append((d, t)))
    assert calls == [(1, 2), (2, 2)]


def test_inspect_photos_keeps_order(inspector, reference) -> None:
    out = inspect_photos(inspector, [reference, gain(reference, 0.6)])
    assert out[0].display == DISPLAY_OK_GREEN and "too_dark" in codes(out[1])
