"""JSON contract of the API (Pydantic models) and the conversions from cv/ results.

The models are the contract the UI is built on (reviewed at CP5; field rules in
ARCHITECTURE.md "API"). cv/ returns plain dataclasses and knows nothing about
Pydantic or FastAPI; the ``*_out`` functions here turn them into these models.

Coordinates: part boxes are ``[x, y, w, h]`` in full-resolution, upright pixels
of the image they belong to: the reference for annotation, the *test photo*
(after EXIF rotation) for inspect results. ``image_size`` says which size that
is, so the UI can scale boxes onto whatever it displays.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from cv.calibrate import Calibration, CheckStats, PartCalibration
from cv.inspect import Caveat, PartResult, PhotoResult
from cv.regions import validate_parts

Box = tuple[int, int, int, int]  # x, y, w, h
Size = tuple[int, int]  # width, height
DIGITS = 4  # scores in JSON: enough to compare, not noise


def r(v: float) -> float:
    return round(float(v), DIGITS)


# --- Parts (annotation) -------------------------------------------------------------------

class PartIn(BaseModel):
    name: str
    box: Box = Field(description="[x, y, w, h] in full-resolution reference pixels")


class PartsIn(BaseModel):
    """Body of PUT /api/profiles/{id}/parts. Checked against the reference size by ``check_parts``."""

    parts: list[PartIn]


def check_parts(body: PartsIn, image_size: Size, reference: str = "reference.jpg") -> None:
    """Same rules as parts.json (cv.regions.validate_parts): one rule set, same messages.

    Raises ``PartsError`` (the API turns it into a 400 with the message).
    """
    validate_parts({"reference": reference, "image_size": list(image_size),
                    "parts": [{"name": p.name, "box": list(p.box)} for p in body.parts]})


# --- Calibration ------------------------------------------------------------------------------

class CheckStatsOut(BaseModel):
    median: float
    spread: float


class PartCalibrationOut(BaseModel):
    name: str
    reliable: bool
    too_small: bool
    warnings: list[str]
    ring_kept: float = Field(description="share of the ring left after other parts are cut out, 0-1")
    zncc: CheckStatsOut
    core: CheckStatsOut


class Progress(BaseModel):
    done: int
    total: int


class CalibrationStatus(BaseModel):
    state: Literal["none", "running", "ready", "failed"]
    progress: Progress | None = Field(None, description="while running: parts done / total")
    notice: str | None = Field(None, description='shown once, e.g. "Board recalibrated (settings changed)"')
    error: str | None = Field(None, description="when failed: plain-English reason")
    elapsed_s: float | None = None


class CalibrationReport(BaseModel):
    """Response of PUT /api/profiles/{id}/parts (and the calibration part of GET /api/profiles/{id})."""

    status: CalibrationStatus
    all_reliable: bool
    parts: list[PartCalibrationOut]


def stats_out(s: CheckStats) -> CheckStatsOut:
    return CheckStatsOut(median=r(s.median), spread=r(s.spread))


def part_calibration_out(p: PartCalibration) -> PartCalibrationOut:
    return PartCalibrationOut(name=p.name, reliable=p.reliable, too_small=p.too_small, warnings=list(p.warnings),
                              ring_kept=r(p.ring_kept), zncc=stats_out(p.zncc), core=stats_out(p.core))


def calibration_report(cal: Calibration, status: CalibrationStatus) -> CalibrationReport:
    parts = [part_calibration_out(p) for p in cal.parts.values()]
    return CalibrationReport(status=status, all_reliable=all(p.reliable for p in parts), parts=parts)


# --- Profiles --------------------------------------------------------------------------------

class ProfileSummary(BaseModel):
    """One entry of GET /api/profiles."""

    id: str
    name: str
    created_at: datetime
    n_parts: int
    calibration_state: Literal["none", "running", "ready", "failed"]


class Profile(ProfileSummary):
    """GET /api/profiles/{id} (and POST /api/profiles, which returns the new profile incl. its id):
    everything the annotation and inspect screens need."""

    image_size: Size = Field(description="reference, full resolution (width, height), after EXIF rotation")
    display_size: Size = Field(description="display.jpg (width, height)")
    display_scale: float = Field(description="display_px = full_res_px * display_scale")
    display_url: str
    parts: list[PartIn]
    calibration: CalibrationReport | None = None


# --- Inspect --------------------------------------------------------------------------------

class CaveatOut(BaseModel):
    code: str
    severity: Literal["high", "warning"]
    message: str


class ChecksOut(BaseModel):
    edge_count: int
    edge_threshold: int
    brightness_ratio: float
    sharpness_ratio: float


class AlignmentOut(BaseModel):
    method: str
    status: Literal["ok", "warning", "failed"]
    message: str


class PartResultOut(BaseModel):
    name: str
    verdict: Literal["PRESENT", "MISSING"]
    expected_box: Box = Field(description="annotated box in test-photo px; draw this for MISSING parts")
    matched_box: Box = Field(description="where the part was found, test-photo px; draw this for PRESENT parts")
    offset: tuple[float, float] = Field(description="matched centre - expected centre, test-photo px")
    zncc: float
    core: float
    zncc_drop: float
    core_drop: float
    k: float
    trigger: Literal["zncc", "core", "both"] | None
    at_edge: bool
    reliable: bool
    warnings: list[str]


class PhotoResultOut(BaseModel):
    filename: str
    image_size: Size = Field(description="test photo, full resolution (width, height), after EXIF rotation")
    verdict: Literal["OK", "MISSING"]
    display: Literal["ok_green", "ok_amber", "missing"]
    results_trustworthy: bool = Field(description="false on a HIGH caveat: amber banner, muted boxes, never green")
    missing: list[str]
    caveats: list[CaveatOut]
    checks: ChecksOut
    alignment: AlignmentOut
    parts: list[PartResultOut]
    elapsed_ms: float

    @field_validator("caveats")
    @classmethod
    def high_first(cls, v: list[CaveatOut]) -> list[CaveatOut]:
        """HIGH caveats first, so the banner can show caveats[0]."""
        return sorted(v, key=lambda c: c.severity != "high")


class InspectResponse(BaseModel):
    """Response of POST /api/profiles/{id}/inspect: one entry per photo, in upload order."""

    photos: list[PhotoResultOut]
    notice: str | None = Field(None, description='one-time, e.g. "Board recalibrated (settings changed)"')


def caveat_out(c: Caveat) -> CaveatOut:
    return CaveatOut(code=c.code, severity=c.severity, message=c.message)


def part_result_out(p: PartResult) -> PartResultOut:
    return PartResultOut(name=p.name, verdict=p.verdict, expected_box=p.expected_box, matched_box=p.matched_box,
                         offset=p.offset, zncc=r(p.zncc), core=r(p.core), zncc_drop=r(p.zncc_drop),
                         core_drop=r(p.core_drop), k=p.k, trigger=p.trigger, at_edge=p.at_edge,
                         reliable=p.reliable, warnings=list(p.warnings))


def photo_result_out(filename: str, image_size: Size, res: PhotoResult) -> PhotoResultOut:
    c = res.checks
    a = res.alignment
    return PhotoResultOut(
        filename=filename, image_size=image_size, verdict=res.verdict, display=res.display,
        results_trustworthy=res.results_trustworthy, missing=list(res.missing),
        caveats=[caveat_out(x) for x in res.caveats],
        checks=ChecksOut(edge_count=c.edge_count, edge_threshold=c.edge_threshold,
                         brightness_ratio=r(c.brightness_ratio), sharpness_ratio=r(c.sharpness_ratio)),
        alignment=AlignmentOut(method=a.method, status=a.status, message=a.message),
        parts=[part_result_out(p) for p in res.parts], elapsed_ms=round(res.elapsed_ms, 1))

