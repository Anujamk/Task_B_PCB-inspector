"""Inspect a test photo: which named parts are missing, and where.

Pipeline per photo: align (cv/align.py) -> per part, ZNCC + core-vs-ring on the
scaled crop (cv/score.py) -> normalized drops against the part's calibration
(cv/calibrate.py) -> verdict -> photo-quality caveats.

**Normalized-drop fusion, no decider**: per part and check,
``drop = (median - score) / max(spread, SPREAD_FLOOR)``; MISSING if either
check's drop > k (DROP_K, chosen at CP3). Either check can flag a part: ZNCC
catches a changed pattern, core-vs-ring catches a body that vanished while its
pins (which carry most of the ZNCC structure) stayed. ``trigger`` records which.

**Every photo gets OK or MISSING, with every part's result** (DECISIONS #10).
A missed part is the expensive error, so a MISSING always counts, also for a
part flagged unreliable at calibration. Photo-quality problems never change a
verdict; they add **caveats**:

- ``high`` (camera moved: a part lies outside the photo after alignment, or
  several parts matched at the edge of their search area): results may be wrong; ``results_trustworthy`` is False and the UI shows
  an amber banner with muted/dashed boxes.
- ``warning`` (no believable alignment fit so the photo was checked as taken,
  much darker/brighter or blurrier than the reference, many parts missing,
  photo stretched, a part with a weak check).

``display`` is ``ok_green`` only for an OK with no caveat at all, ``ok_amber``
for an OK with any caveat, ``missing`` otherwise: never a plain green OK that
hides a weak check.

Boxes are returned in **test-photo pixels**: the reference box passed through
the inverse of the alignment transform (homography or resize), so the UI draws
on the photo it shows and never needs to know about alignment. For a MISSING
part the UI draws ``expected_box`` (the match position of a missing part means
nothing); for a PRESENT part, ``matched_box``.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import cv2
import numpy as np

from cv import config
from cv.align import METHOD_HOMOGRAPHY, AlignInfo, Aligner, map_points, part_in_view, valid_mask
from cv.calibrate import Calibration, StaleCalibrationError, drop, is_current
from cv.regions import PartsFile, make_regions
from cv.score import exclusion_margin_px, prepare_parts, score_part

PRESENT = "PRESENT"
MISSING = "MISSING"
OK = "OK"

HIGH = "high"
WARNING = "warning"

DISPLAY_OK_GREEN = "ok_green"
DISPLAY_OK_AMBER = "ok_amber"
DISPLAY_MISSING = "missing"

Box = tuple[int, int, int, int]  # x, y, w, h


@dataclass(frozen=True)
class PartResult:
    name: str
    verdict: str  # PRESENT | MISSING
    expected_box: Box  # annotated box, test-photo px
    matched_box: Box  # where ZNCC found the part, test-photo px
    offset: tuple[float, float]  # matched centre - expected centre, test-photo px
    zncc: float
    core: float
    zncc_drop: float
    core_drop: float
    k: float
    trigger: str | None  # "zncc" | "core" | "both" | None (PRESENT)
    at_edge: bool  # best match on the border of the search window
    reliable: bool
    warnings: tuple[str, ...] = ()  # from calibration


@dataclass(frozen=True)
class Caveat:
    code: str  # camera_moved | alignment_fallback | too_dark | too_bright | blurry | many_missing | stretched
    #            | unreliable_part
    severity: str  # "high" | "warning"
    message: str  # plain English, says what to do


@dataclass(frozen=True)
class Checks:
    """The numbers behind the photo-quality caveats (for the UI and the eval)."""

    edge_count: int
    edge_threshold: int
    brightness_ratio: float  # test / reference, median of board pixels
    sharpness_ratio: float  # test / reference, Laplacian variance of the brightness-normalised board


@dataclass(frozen=True)
class PhotoResult:
    verdict: str  # OK | MISSING
    missing: tuple[str, ...]
    display: str  # ok_green | ok_amber | missing
    results_trustworthy: bool  # False when any HIGH caveat fired: UI mutes the boxes
    caveats: tuple[Caveat, ...]
    checks: Checks
    alignment: AlignInfo
    parts: tuple[PartResult, ...]
    elapsed_ms: float = 0.0


# --- Boxes -----------------------------------------------------------------------------

def to_test_box(ref_to_test: np.ndarray, box: tuple[float, float, float, float]) -> Box:
    """Reference-px box -> test-photo-px box: corners through the transform, upright bounding box.

    Exact for the resize; for a small homography the upright box around the
    warped corners is a close fit.
    """
    x, y, w, h = box
    pts = map_points(ref_to_test, np.array([[x, y], [x + w, y], [x, y + h], [x + w, y + h]], float))
    x0, y0 = pts.min(axis=0)
    x1, y1 = pts.max(axis=0)
    return int(round(x0)), int(round(y0)), int(round(x1 - x0)), int(round(y1 - y0))


def centre(b: Box) -> tuple[float, float]:
    return b[0] + b[2] / 2, b[1] + b[3] / 2


def trigger_of(zncc_drop: float, core_drop: float, k: float) -> str | None:
    z, c = zncc_drop > k, core_drop > k
    return "both" if z and c else "zncc" if z else "core" if c else None


# --- Photo quality ---------------------------------------------------------------------

def board_mask(shape: tuple[int, ...], boxes: list[Box]) -> np.ndarray:
    """Board pixels at the working size: outside every part box (grown by the ring-exclusion margin).

    Parts are excluded so a missing part cannot change the brightness or
    sharpness measure: these checks are about the *photo*, not the parts. The
    mask is shrunk 1 px so the Laplacian never straddles a box edge.
    """
    full = np.full(shape[:2], 255, np.uint8)
    g = exclusion_margin_px(shape)
    for x, y, w, h in boxes:
        full[max(0, y - g):y + h + g, max(0, x - g):x + w + g] = 0
    small = cv2.resize(full, work_size(shape), interpolation=cv2.INTER_NEAREST)
    return cv2.erode(small, np.ones((3, 3), np.uint8)) > 0


def work_size(shape: tuple[int, ...]) -> tuple[int, int]:
    f = config.QUALITY_WORK_LONG_SIDE / max(shape[:2])
    return max(1, round(shape[1] * f)), max(1, round(shape[0] * f))


def board_stats(image: np.ndarray, mask: np.ndarray) -> tuple[float, float]:
    """(median brightness, sharpness) of the board pixels, at the fixed working size.

    Sharpness = variance of the Laplacian of the grey image *divided by its board
    median*: the Laplacian scales with brightness, so without this a darker photo
    would also read as blurrier (x0.6 gave 0.36). With it, the two checks are
    independent (x0.4-x1.4 stay >= 0.7).
    """
    grey = cv2.cvtColor(cv2.resize(image, work_size(image.shape), interpolation=cv2.INTER_AREA),
                        cv2.COLOR_BGR2GRAY).astype(np.float32)
    med = float(np.median(grey[mask])) if mask.any() else float(np.median(grey))
    lap = cv2.Laplacian(grey / max(med, 1.0), cv2.CV_32F)
    return med, float(lap[mask].var()) if mask.any() else float(lap.var())


def edge_threshold(n_parts: int) -> int:
    return max(config.QUALITY_EDGE_MIN_PARTS, math.ceil(config.QUALITY_EDGE_MIN_FRAC * n_parts))


def quality_caveats(checks: Checks, n_parts: int, n_missing: int, info: AlignInfo,
                    out_of_view: tuple[str, ...] = ()) -> list[Caveat]:
    """Photo-quality caveats; none of them changes a verdict.

    ``camera_moved`` (HIGH) has two causes, reported as one caveat: parts that
    fall outside the photo after alignment (named, the more specific message),
    or many parts matched at the edge of their search area.
    """
    out = []
    if out_of_view:
        out.append(Caveat("camera_moved", HIGH,
                          f"Part of the board is outside this photo ({', '.join(out_of_view)}). Results for "
                          f"{'that part' if len(out_of_view) == 1 else 'those parts'} may be wrong. "
                          "Retake the photo with the whole board in view."))
    elif checks.edge_count >= checks.edge_threshold:
        out.append(Caveat("camera_moved", HIGH,
                          f"Camera position changed ({checks.edge_count} of {n_parts} parts at the edge of their "
                          "search area). These results may be wrong. Retake the photo from the reference position."))
    if info.fallback_reason:
        out.append(Caveat("alignment_fallback", WARNING,
                          f"Couldn't line the photo up with the reference ({info.fallback_reason}); checked as "
                          "taken, so results may be off if the camera moved. Retake from the reference position."))
    if checks.brightness_ratio < config.QUALITY_BRIGHTNESS_MIN:
        out.append(Caveat("too_dark", WARNING, "Photo is much darker than the reference; results may be "
                                               "unreliable. Retake with similar lighting."))
    elif checks.brightness_ratio > config.QUALITY_BRIGHTNESS_MAX:
        out.append(Caveat("too_bright", WARNING, "Photo is much brighter than the reference; results may be "
                                                 "unreliable. Retake with similar lighting."))
    if checks.sharpness_ratio < config.QUALITY_SHARPNESS_MIN:
        out.append(Caveat("blurry", WARNING, "Photo is much blurrier than the reference; results may be "
                                             "unreliable. Retake in focus."))
    if n_missing > config.QUALITY_MANY_MISSING_FRAC * n_parts:
        out.append(Caveat("many_missing", WARNING, "Many parts are missing. If that's unexpected, check it's "
                                                   "the same board under similar light and retake."))
    if info.stretched:
        out.append(Caveat("stretched", WARNING, info.stretched))
    return out


def display_of(verdict: str, caveats: list[Caveat]) -> str:
    if verdict == MISSING:
        return DISPLAY_MISSING
    return DISPLAY_OK_AMBER if caveats else DISPLAY_OK_GREEN


# --- Inspector --------------------------------------------------------------------------

class Inspector:
    """One board, ready to inspect photos: part models and reference board stats prepared once."""

    def __init__(self, reference: np.ndarray, parts: PartsFile, calibration: Calibration,
                 k: float | None = None) -> None:
        self.k = config.DROP_K if k is None else k
        if self.k is None:
            raise ValueError("DROP_K is not set (chosen at CP3)")
        if not is_current(calibration):
            raise StaleCalibrationError("Board recalibrated (settings changed)")
        if {p.name for p in parts.parts} != set(calibration.parts):
            raise StaleCalibrationError("Board recalibrated (parts changed)")
        self.reference = reference
        self.calibration = calibration
        self.models = prepare_parts(reference, make_regions(parts))
        self.mask = board_mask(reference.shape, [p.box for p in parts.parts])
        self.ref_brightness, self.ref_sharpness = board_stats(reference, self.mask)
        self.aligner = Aligner(reference)  # reference keypoints computed once, on the first photo

    def inspect(self, photo: np.ndarray) -> PhotoResult:
        t0 = time.perf_counter()
        aligned, info = self.aligner.align(photo)
        ref_to_test = np.linalg.inv(info.matrix)  # info.matrix maps test px -> reference px

        results = []
        for m in self.models:
            cal = self.calibration.parts[m.name]
            sc = score_part(m, aligned)
            zd, cd = drop(sc.zncc, cal.zncc), drop(sc.core, cal.core)
            trig = trigger_of(zd, cd, self.k)
            exp_box = to_test_box(ref_to_test, m.region.part.box)
            match_box = to_test_box(ref_to_test, sc.box)
            (ex, ey), (mx, my) = centre(exp_box), centre(match_box)
            results.append(PartResult(
                name=m.name, verdict=MISSING if trig else PRESENT, expected_box=exp_box, matched_box=match_box,
                offset=(round(mx - ex, 1), round(my - ey, 1)), zncc=sc.zncc, core=sc.core,
                zncc_drop=zd, core_drop=cd, k=self.k, trigger=trig, at_edge=sc.at_edge,
                reliable=cal.reliable, warnings=cal.warnings))

        brightness, sharpness = board_stats(aligned, self.photo_mask(info))
        checks = Checks(edge_count=sum(p.at_edge for p in results), edge_threshold=edge_threshold(len(results)),
                        brightness_ratio=brightness / max(self.ref_brightness, 1.0),
                        sharpness_ratio=sharpness / max(self.ref_sharpness, 1e-12))
        missing = tuple(p.name for p in results if p.verdict == MISSING)
        verdict = MISSING if missing else OK
        out_of_view = tuple(m.name for m in self.models
                            if part_in_view(info, m.region.part.box) < config.ALIGN_MIN_PART_IN_VIEW)
        caveats = quality_caveats(checks, len(results), len(missing), info, out_of_view)
        caveats += [Caveat("unreliable_part", WARNING, f"{p.name}: checked with low confidence "
                                                       f"({'; '.join(p.warnings)}). Consider redrawing its box.")
                    for p in results if not p.reliable]
        return PhotoResult(verdict=verdict, missing=missing, display=display_of(verdict, caveats),
                           results_trustworthy=not any(c.severity == HIGH for c in caveats),
                           caveats=tuple(caveats), checks=checks, alignment=info, parts=tuple(results),
                           elapsed_ms=1000 * (time.perf_counter() - t0))

    def photo_mask(self, info: AlignInfo) -> np.ndarray:
        """Board pixels for the brightness/sharpness checks, minus the black fill
        a homography leaves where the photo does not reach (shrunk 1 px like the
        part mask, so the Laplacian never sees the fill edge)."""
        if info.method != METHOD_HOMOGRAPHY:
            return self.mask
        h, w = self.mask.shape
        valid = cv2.erode(valid_mask(info, (w, h)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        mask = self.mask & valid
        return mask if mask.any() else self.mask


def inspect_photos(inspector: Inspector, photos: list[np.ndarray]) -> list[PhotoResult]:
    """Inspect several photos of the same board (the API limits how many)."""
    return [inspector.inspect(p) for p in photos]
