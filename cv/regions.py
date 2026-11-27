"""Per-part geometry: which pixels belong to a part, at what scale, and how to
map coordinates between the full-resolution image and the scaled crops.

Two regions per part, both defined in full-resolution reference pixels:

- **template**: exactly the part's box. No surrounding board is included: an
  empty footprint would still match the shared background and push the score
  of a *missing* part up.
- **search window**: the box grown by the search tolerance on every side,
  clipped to the image. ZNCC slides the template inside it (cv/score.py), which
  absorbs camera drift; calibration jitter (cv/calibrate.py) moves within it too.

Both are shrunk by the part's scale ``s = min(1, TARGET_SHORT_SIDE / short_side)``
(target 96 px, see cv/config.py) with ``INTER_AREA``. The template is cut *out of the scaled reference window*
rather than resized on its own, so template and window share exactly the same
scale (resizing them separately would round to slightly different scales).

Coordinates use the edge convention: full-res ``X`` maps to scaled
``u = (X - x0) * sx``, where ``(x0, y0)`` is the window's top-left and
``sx, sy`` are the *actual* per-axis scales after rounding the window size
(``scaled_size / full_size``), so round-trips are exact.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from cv import config


class PartsError(ValueError):
    """parts.json breaks one of the format rules (ARCHITECTURE.md "Data formats")."""


@dataclass(frozen=True)
class Part:
    name: str
    box: tuple[int, int, int, int]  # x, y, w, h in full-res upright reference px


@dataclass(frozen=True)
class PartsFile:
    reference: str
    image_size: tuple[int, int]  # width, height
    parts: tuple[Part, ...]


def validate_parts(data: dict) -> PartsFile:
    """Check a parsed parts.json against the CP1 rules; raise PartsError on the first problem."""
    try:
        reference = data["reference"]
        iw, ih = (int(v) for v in data["image_size"])
        raw_parts = data["parts"]
    except (KeyError, TypeError, ValueError) as exc:
        raise PartsError(f"parts.json needs 'reference', 'image_size' [w, h] and 'parts': {exc}") from exc
    if iw <= 0 or ih <= 0:
        raise PartsError(f"image_size must be positive, got {[iw, ih]}")

    parts: list[Part] = []
    seen: set[str] = set()
    for i, p in enumerate(raw_parts):
        name = p.get("name") if isinstance(p, dict) else None
        if not isinstance(name, str) or not name or name != name.strip():
            raise PartsError(f"part #{i + 1}: name must be a non-empty string without surrounding spaces")
        if name in seen:
            raise PartsError(f"duplicate part name {name!r}")
        seen.add(name)
        box = p.get("box")
        if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, int) and not isinstance(v, bool) for v in box)):
            raise PartsError(f"part {name!r}: box must be 4 whole numbers [x, y, w, h], got {box!r}")
        x, y, w, h = box
        if w <= 0 or h <= 0:
            raise PartsError(f"part {name!r}: width and height must be > 0, got {box}")
        if x < 0 or y < 0 or x + w > iw or y + h > ih:
            raise PartsError(f"part {name!r}: box {box} is not fully inside the {iw}x{ih} image")
        parts.append(Part(name, (x, y, w, h)))
    if not parts:
        raise PartsError("parts.json has no parts")
    return PartsFile(reference, (iw, ih), tuple(parts))


def load_parts(path: Path | str) -> PartsFile:
    """Read and validate a parts.json file."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise PartsError(f"{path}: not valid JSON ({exc})") from exc
    return validate_parts(data)


def part_scale(box: tuple[int, int, int, int], target: int = config.TARGET_SHORT_SIDE) -> float:
    """``s = min(1, target / short_side)``: shrink big parts, never enlarge small ones."""
    _, _, w, h = box
    return min(1.0, target / min(w, h))


def search_tolerance_px(image_size: tuple[int, int], frac: float = config.SEARCH_TOLERANCE_FRAC) -> int:
    """Search tolerance in full-res px, proportional to the reference's long side."""
    return max(1, round(frac * max(image_size)))


@dataclass(frozen=True)
class Region:
    """Everything needed to crop, scale and map one part."""

    part: Part
    s: float  # nominal scale
    window: tuple[int, int, int, int]  # x0, y0, x1, y1 in full-res px (x1/y1 exclusive)
    scaled_size: tuple[int, int]  # (width, height) of the scaled window
    sx: float  # actual horizontal scale: scaled_width / full_width
    sy: float  # actual vertical scale
    template_rect: tuple[int, int, int, int]  # tx, ty, tw, th inside the scaled window
    tolerance_px: int  # search tolerance used, full-res px
    too_small: bool

    @property
    def name(self) -> str:
        return self.part.name


def make_region(part: Part, image_size: tuple[int, int], target: int = config.TARGET_SHORT_SIDE) -> Region:
    """Build the template + search window geometry for one part.

    ``target`` is only overridden by tools/score_dump.py --timing, which compares
    target sizes; the app always uses the config value.
    """
    iw, ih = image_size
    x, y, w, h = part.box
    s = part_scale(part.box, target)
    pad = search_tolerance_px(image_size)

    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(iw, x + w + pad), min(ih, y + h + pad)
    sw, sh = max(1, round((x1 - x0) * s)), max(1, round((y1 - y0) * s))
    sx, sy = sw / (x1 - x0), sh / (y1 - y0)

    tx, ty = round((x - x0) * sx), round((y - y0) * sy)
    tw, th = max(1, round(w * sx)), max(1, round(h * sy))
    tw, th = min(tw, sw - tx), min(th, sh - ty)  # rounding must not leave the window

    return Region(
        part=part,
        s=s,
        window=(x0, y0, x1, y1),
        scaled_size=(sw, sh),
        sx=sx,
        sy=sy,
        template_rect=(tx, ty, tw, th),
        tolerance_px=pad,
        too_small=min(w, h) < config.TOO_SMALL_PX,
    )


def make_regions(parts: PartsFile, target: int = config.TARGET_SHORT_SIDE) -> list[Region]:
    return [make_region(p, parts.image_size, target) for p in parts.parts]


def crop_window(image: np.ndarray, region: Region) -> np.ndarray:
    """The part's search window from ``image`` (aligned to the reference grid), scaled by the part's s."""
    x0, y0, x1, y1 = region.window
    crop = image[y0:y1, x0:x1]
    if region.scaled_size == (x1 - x0, y1 - y0):
        return crop.copy()
    # INTER_AREA: averages the full-res pixels under each scaled pixel (no aliasing).
    return cv2.resize(crop, region.scaled_size, interpolation=cv2.INTER_AREA)


def crop_template(reference: np.ndarray, region: Region) -> np.ndarray:
    """The part itself, cut from the scaled reference window (same scale as the window)."""
    tx, ty, tw, th = region.template_rect
    return crop_window(reference, region)[ty:ty + th, tx:tx + tw].copy()


def to_scaled(region: Region, points: np.ndarray) -> np.ndarray:
    """Full-res image points (N x 2, x/y) -> scaled-window coordinates."""
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
    x0, y0 = region.window[:2]
    return np.column_stack([(pts[:, 0] - x0) * region.sx, (pts[:, 1] - y0) * region.sy])


def to_full(region: Region, points: np.ndarray) -> np.ndarray:
    """Scaled-window coordinates (N x 2) -> full-res image points."""
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
    x0, y0 = region.window[:2]
    return np.column_stack([pts[:, 0] / region.sx + x0, pts[:, 1] / region.sy + y0])


def match_to_box(region: Region, match_xy: tuple[float, float]) -> tuple[tuple[float, float, float, float], tuple[float, float]]:
    """Turn a template-match position (top-left, scaled window coords) into full-res terms.

    Returns ``(box, shift)``: the matched box ``(x, y, w, h)`` in full-res px and
    its ``(dx, dy)`` shift from the expected position. The shift is measured
    against ``template_rect`` (not the raw box), so the rounding of the
    template's position cancels out: a perfect match on the reference itself
    gives exactly (0, 0).
    """
    tx, ty, _, _ = region.template_rect
    mx, my = match_xy
    dx, dy = (mx - tx) / region.sx, (my - ty) / region.sy
    x, y, w, h = region.part.box
    return (x + dx, y + dy, float(w), float(h)), (dx, dy)
