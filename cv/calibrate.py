"""Per-part calibration: how each check behaves when the part IS present.

Runs once per board, at annotation time, on the reference alone. For every
part, N_JITTER jittered copies of its padded crop (shift, rotation, brightness,
tint, blur, noise) are pasted into a copy of the reference and scored exactly
like a test photo (cv/score.score_part). That gives, per check:

- ``median``: the typical "present" score;
- ``spread = median - min``: how far a present part's score can wobble.

Inspection (step 2.6) turns a score into a **normalized drop**:

    drop = (median - score) / max(spread, SPREAD_FLOOR)

and calls a part MISSING if either check's drop exceeds DROP_K. Normalizing by
each part's own spread lets one k work for parts whose scores live on very
different scales (U4's core barely moves; UP's ZNCC wobbles by 0.07).

Why only "present" copies, no fake-missing ones: inpainted fakes were far too
easy to detect (AI_COLLAB decision 5); the spread of present scores is the
quantity a cut-off really depends on.

Why median - min rather than a standard deviation: chosen in the normalized-
drop experiment (results/normalized_drop_v2); with MAD the near-zero spreads
of flat parts produced false alarms.

``reliable`` flags parts where one of the checks cannot work: the core looks
like the board, the template has little structure, the ring is mostly cut
away by neighbours, or the box is too small.
"""

from __future__ import annotations

import json
import zlib
from dataclasses import asdict, dataclass, field
from pathlib import Path

import cv2
import numpy as np

from cv import config
from cv.regions import PartsFile, make_regions
from cv.score import PartModel, prepare_parts, ring_keep_fraction, ring_mask, score_part

CHECKS = ("zncc", "core")


class CalibrationError(ValueError):
    """calibration.json is missing fields or malformed."""


@dataclass(frozen=True)
class CheckStats:
    median: float
    min: float
    spread: float  # median - min


@dataclass(frozen=True)
class PartCalibration:
    name: str
    zncc: CheckStats
    core: CheckStats
    ring_kept: float  # share of the ring left after neighbours are cut out
    too_small: bool
    reliable: bool
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class Calibration:
    settings: dict
    parts: dict[str, PartCalibration] = field(default_factory=dict)


def current_settings(seed: int = 0) -> dict:
    """Everything a calibration depends on; stored so a config change can be detected."""
    return {
        "n_jitter": config.N_JITTER,
        "seed": seed,
        "spread_floor": config.SPREAD_FLOOR,
        "core_frac": config.CORE_FRAC,
        "ring_width_frac": config.RING_WIDTH_FRAC,
        "ring_exclude_frac": config.RING_EXCLUDE_FRAC,
        "target_short_side": config.TARGET_SHORT_SIDE,
        "search_tolerance_frac": config.SEARCH_TOLERANCE_FRAC,
        "jitter": {
            "shift_frac": config.JITTER_SHIFT_FRAC, "rot_deg": config.JITTER_ROT_DEG,
            "brightness": config.JITTER_BRIGHTNESS, "tint": config.JITTER_TINT,
            "blur_max": config.JITTER_BLUR_MAX, "noise": config.JITTER_NOISE,
        },
    }


def is_current(cal: Calibration) -> bool:
    """False when the calibration was made with other settings (recalibrate)."""
    return cal.settings == current_settings(cal.settings.get("seed", 0))


# --- Jitter -----------------------------------------------------------------------------

def part_seed(name: str, seed: int) -> int:
    """Per-part seed from the part's name, so adding/reordering parts leaves the others unchanged."""
    return zlib.crc32(name.encode("utf-8")) ^ seed


def padded_rect(model: PartModel, shape: tuple[int, ...], margin: int = 10) -> tuple[int, int, int, int]:
    """Search window + ring + margin: everything the part's checks look at."""
    ih, iw = shape[:2]
    wx0, wy0, wx1, wy1 = model.region.window
    (rx0, ry0, rx1, ry1), _ = ring_mask(shape, model.region.part.box)
    return (max(0, min(wx0, rx0) - margin), max(0, min(wy0, ry0) - margin),
            min(iw, max(wx1, rx1) + margin), min(ih, max(wy1, ry1) + margin))


def jitter_crop(crop: np.ndarray, rng: np.random.Generator, tolerance_px: int) -> np.ndarray:
    """One "same part, new shot" copy of the crop: shift, rotation, brightness, tint, blur, noise.

    The whole crop moves (part and board together), like a camera wobble; the
    shift stays within JITTER_SHIFT_FRAC of the search tolerance.
    """
    h, w = crop.shape[:2]
    dx, dy = rng.uniform(-1, 1, 2) * config.JITTER_SHIFT_FRAC * tolerance_px
    m = cv2.getRotationMatrix2D((w / 2, h / 2), rng.uniform(-1, 1) * config.JITTER_ROT_DEG, 1.0)
    m[:, 2] += (dx, dy)
    out = cv2.warpAffine(crop, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    out *= rng.uniform(1 - config.JITTER_BRIGHTNESS, 1 + config.JITTER_BRIGHTNESS)
    out *= rng.uniform(1 - config.JITTER_TINT, 1 + config.JITTER_TINT, 3)
    sigma = rng.uniform(0, config.JITTER_BLUR_MAX)
    if sigma > 0.3:
        out = cv2.GaussianBlur(out, (0, 0), sigma)
    out += rng.normal(0, config.JITTER_NOISE, out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)


def stats(values: list[float]) -> CheckStats:
    v = np.asarray(values, dtype=np.float64)
    med = float(np.median(v))
    return CheckStats(median=med, min=float(v.min()), spread=med - float(v.min()))


# --- Calibrate --------------------------------------------------------------------------

def part_warnings(zncc: CheckStats, core: CheckStats, ring_kept: float, too_small: bool) -> list[str]:
    """Plain-language reasons a part cannot be checked reliably (shown in the UI)."""
    out = []
    if too_small:
        out.append(f"too small: draw a larger box (short side under {config.TOO_SMALL_PX} px)")
    if core.median < config.RELIABLE_CORE_MIN:
        out.append("body looks like the board: the colour check cannot tell if it is missing")
    if zncc.median < config.RELIABLE_ZNCC_MIN:
        out.append("little pattern inside the box: the pattern match is unreliable")
    if ring_kept < config.RING_MIN_KEEP:
        out.append("too close to other parts: little bare board around it to compare with")
    return out


def calibrate_part(reference: np.ndarray, canvas: np.ndarray, model: PartModel, seed: int) -> PartCalibration:
    """Jitter one part N_JITTER times on ``canvas`` (a copy of the reference) and summarise.

    ``canvas`` is restored before returning, so parts can share it.
    """
    rng = np.random.default_rng(part_seed(model.name, seed))
    x0, y0, x1, y1 = padded_rect(model, reference.shape)
    original = reference[y0:y1, x0:x1]
    z, c = [], []
    try:
        for _ in range(config.N_JITTER):
            canvas[y0:y1, x0:x1] = jitter_crop(original, rng, model.region.tolerance_px)
            sc = score_part(model, canvas)
            z.append(sc.zncc)
            c.append(sc.core)
    finally:
        canvas[y0:y1, x0:x1] = original

    zs, cs = stats(z), stats(c)
    kept = ring_keep_fraction(reference.shape, model.region.part.box, model.exclude)
    warnings = part_warnings(zs, cs, kept, model.region.too_small)
    return PartCalibration(model.name, zs, cs, kept, model.region.too_small, reliable=not warnings,
                           warnings=tuple(warnings))


def calibrate(reference: np.ndarray, parts: PartsFile, seed: int = 0) -> Calibration:
    """Calibrate every part of a board from its reference image."""
    models = prepare_parts(reference, make_regions(parts))
    canvas = reference.copy()
    return Calibration(current_settings(seed), {m.name: calibrate_part(reference, canvas, m, seed) for m in models})


def drop(score: float, s: CheckStats) -> float:
    """Normalized drop: how many "present spreads" the score fell below the present median."""
    return (s.median - score) / max(s.spread, config.SPREAD_FLOOR)


# --- calibration.json ----------------------------------------------------------------------

def to_dict(cal: Calibration) -> dict:
    parts = {}
    for name, p in cal.parts.items():
        d = asdict(p)
        d.pop("name")
        d["warnings"] = list(p.warnings)
        parts[name] = d
    return {"settings": cal.settings, "parts": parts}


def from_dict(data: dict) -> Calibration:
    try:
        parts = {}
        for name, p in data["parts"].items():
            parts[name] = PartCalibration(
                name=name,
                zncc=CheckStats(**p["zncc"]),
                core=CheckStats(**p["core"]),
                ring_kept=float(p["ring_kept"]),
                too_small=bool(p["too_small"]),
                reliable=bool(p["reliable"]),
                warnings=tuple(p.get("warnings", ())),
            )
        return Calibration(dict(data["settings"]), parts)
    except (KeyError, TypeError) as exc:
        raise CalibrationError(f"calibration.json is malformed: {exc!r}") from exc


def save_calibration(path: Path | str, cal: Calibration) -> None:
    Path(path).write_text(json.dumps(to_dict(cal), indent=2) + "\n", encoding="utf-8")


def load_calibration(path: Path | str) -> Calibration:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CalibrationError(f"{path}: not valid JSON ({exc})") from exc
    return from_dict(data)
