"""Per-part calibration: how each check behaves when the part IS present.

Runs once per board, at annotation time, on the reference alone. For every
part, the padded crop is scaled once by the part's s (cv/regions.py), then
N_JITTER jittered copies of that small crop (shift, rotation, brightness, tint,
blur, noise) are scored with the same code as a test photo
(cv/score.score_crop). That gives, per check:

- ``median``: the typical "present" score;
- ``spread``: the standard deviation, how far a present part's score wobbles.

Inspection (step 2.6) turns a score into a **normalized drop**:

    drop = (median - score) / max(spread, SPREAD_FLOOR)

and calls a part MISSING if either check's drop exceeds DROP_K. Normalizing by
each part's own spread lets one k work for parts whose scores live on very
different scales (U4's core barely moves; UP's ZNCC wobbles by 0.07).

Why only "present" copies, no fake-missing ones: inpainted fakes were far too
easy to detect (AI_COLLAB decision 5); the spread of present scores is the
quantity a cut-off really depends on.

Why the standard deviation (CP3, results/spread_experiment): the spread must
be repeatable, or k would depend on the random draw. median - min rests on the
single most extreme copy, so it moved most between calibration seeds; the std
uses every copy and varied least (CV 0.02-0.08 over 8 seeds at 200 copies).
Parts whose std is tiny (flat cores) are held up by SPREAD_FLOOR. ``min`` is
still stored, for display and debugging.

``reliable`` flags parts where one of the checks cannot work: the core looks
like the board, the template has little structure, the ring is mostly cut
away by neighbours, or the box is too small.
"""

from __future__ import annotations

import json
import zlib
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

import cv2
import numpy as np

from cv import config
from cv.regions import PartsFile, Region, crop_scaled, make_regions
from cv.score import PartModel, model_ring_kept, prepare_parts, score_crop

# Bumped when the calibration *method* changes without any config value changing,
# so is_current() rejects calibrations made the old way.
PIPELINE = "scaled-crop"

CHECKS = ("zncc", "core")


class CalibrationError(ValueError):
    """calibration.json is missing fields or malformed."""


class StaleCalibrationError(CalibrationError):
    """The calibration was made with other settings or other parts: recalibrate (no user action needed)."""


@dataclass(frozen=True)
class CheckStats:
    median: float
    min: float
    spread: float  # standard deviation of the jittered copies' scores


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
        "pipeline": PIPELINE,
        "spread": "std",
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


def jitter_crop(scaled_crop: np.ndarray, rng: np.random.Generator, region: Region) -> np.ndarray:
    """One "same part, new shot" copy of the *scaled* crop: shift, rotation, brightness, tint, blur, noise.

    The whole crop moves (part and board together), like a camera wobble; the
    shift stays within JITTER_SHIFT_FRAC of the search tolerance.

    Config values are in full-res terms and converted to scaled px, so the copy
    looks like "jitter at full resolution, then scale" (checked in the step 2.5
    equivalence run):
    - shift x s (sub-pixel warpAffine); rotation, gain and tint need no change;
    - blur sigma x s: a blur of sigma full-res px is sigma*s scaled px;
    - noise std x s: INTER_AREA averages ~1/s^2 pixels, which divides
      independent noise by 1/s.
    Random draws come in the same order as the full-res version, so a seed
    gives the same shift/rotation/gain/tint/blur per copy.
    """
    h, w = scaled_crop.shape[:2]
    s = float(np.sqrt(region.sx * region.sy))
    dx, dy = rng.uniform(-1, 1, 2) * config.JITTER_SHIFT_FRAC * region.tolerance_px
    m = cv2.getRotationMatrix2D((w / 2, h / 2), rng.uniform(-1, 1) * config.JITTER_ROT_DEG, 1.0)
    m[:, 2] += (dx * region.sx, dy * region.sy)
    out = cv2.warpAffine(scaled_crop, m, (w, h), flags=cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    out *= rng.uniform(1 - config.JITTER_BRIGHTNESS, 1 + config.JITTER_BRIGHTNESS)
    out *= rng.uniform(1 - config.JITTER_TINT, 1 + config.JITTER_TINT, 3).astype(np.float32)
    sigma = rng.uniform(0, config.JITTER_BLUR_MAX)
    if sigma > 0.3:  # threshold on the full-res sigma, as before
        out = cv2.GaussianBlur(out, (0, 0), sigma * s)
    # float32 noise: half the memory traffic of float64, same per-part seed.
    out += rng.standard_normal(out.shape, dtype=np.float32) * np.float32(config.JITTER_NOISE * s)
    return np.clip(out, 0, 255).astype(np.uint8)


def stats(values: list[float]) -> CheckStats:
    v = np.asarray(values, dtype=np.float64)
    med = float(np.median(v))
    # Sample std (ddof=1), as in tools/spread_experiment.py where k was chosen.
    return CheckStats(median=med, min=float(v.min()), spread=float(np.std(v, ddof=1)))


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


def jitter_scores(reference: np.ndarray, model: PartModel, seed: int,
                  n: int = config.N_JITTER) -> tuple[np.ndarray, np.ndarray]:
    """Raw ZNCC and core-vs-ring scores of ``n`` jittered copies of one part (present scores)."""
    rng = np.random.default_rng(part_seed(model.name, seed))
    crop = crop_scaled(reference, model.region)  # the one resize; every copy jitters the small crop
    z, c = np.empty(n), np.empty(n)
    for i in range(n):
        z[i], _, _, c[i] = score_crop(model, jitter_crop(crop, rng, model.region))
    return z, c


def calibrate_part(reference: np.ndarray, model: PartModel, seed: int) -> PartCalibration:
    """Jitter one part N_JITTER times and summarise each check."""
    z, c = jitter_scores(reference, model, seed)
    zs, cs = stats(list(z)), stats(list(c))
    kept = model_ring_kept(model)
    warnings = part_warnings(zs, cs, kept, model.region.too_small)
    return PartCalibration(model.name, zs, cs, kept, model.region.too_small, reliable=not warnings,
                           warnings=tuple(warnings))


def calibrate(reference: np.ndarray, parts: PartsFile, seed: int = 0,
              progress: Callable[[int, int], None] | None = None) -> Calibration:
    """Calibrate every part of a board from its reference image.

    ``progress(done, total)`` is called after each part, so the API can show
    "recalibrating 4/11" (it takes ~8 s at dev size, ~16 s at 12 MP).
    """
    models = prepare_parts(reference, make_regions(parts))
    out = {}
    for i, m in enumerate(models, 1):
        out[m.name] = calibrate_part(reference, m, seed)
        if progress is not None:
            progress(i, len(models))
    return Calibration(current_settings(seed), out)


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
