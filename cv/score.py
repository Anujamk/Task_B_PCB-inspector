"""Per-part scores: how well a test photo matches the reference at each part.

- **ZNCC** (``matchTemplate`` with ``TM_CCOEFF_NORMED``) of the part's reference
  template slid over its search window in the test photo. Zero-mean and
  normalised, so a global brightness/contrast change (another lamp, auto
  exposure) leaves it unchanged; only a change in the *pattern* lowers it. The
  sliding search absorbs camera drift up to the tolerance and gives the match
  position. Computed in **grayscale**: ZNCC judges shape/structure, colour is
  compared separately; grayscale is also ~3x faster.

- **Core-vs-ring** at the match position: HSV histogram of the box's core
  (middle CORE_FRAC) vs the ring of board just outside the box, in the *same*
  photo, Bhattacharyya distance. "Pins locate, centre decides": ZNCC finds the
  part (pins carry most of its structure), the core decides whether the body
  is there. A present part's core differs from the board; a missing part's
  footprint looks like board, so the distance collapses. Comparing within one
  photo cancels lighting and white balance. Other annotated boxes are cut out
  of the ring, so a missing neighbour cannot change it.

  Histogram: colourful pixels go into a hue x saturation histogram; greyish
  pixels (hue is meaningless for them) go into brightness bins, brightness
  relative to the region's median so exposure changes cancel out.

The HSV histogram *score* (test box vs reference box) was dropped as a decision
signal (DECISIONS #8); its colour correction and colour_distinct are parked in
cv/parked/.

Both checks run on the part's **scaled padded crop** (cv/regions.py): one
``INTER_AREA`` resize per part and photo. Core-vs-ring is therefore measured on
averaged pixels (UP: ~126 full-res px per scaled px); calibration jitters the
same scaled crop, so calibration and inspection see the same kind of pixels.

Work is split into ``prepare_part`` (once per part, from the reference: the
template and the ring map; reused by calibration), ``score_crop`` (both checks
on an already-scaled crop; calibration calls it on jittered copies) and
``score_part`` (crop + scale + ``score_crop``, per part, per test photo).
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from cv import config
from cv.regions import Region, crop_scaled, match_to_box, window_of


Rect = tuple[int, int, int, int]  # x0, y0, x1, y1 (x1/y1 exclusive), full-res px


@dataclass(frozen=True)
class PartModel:
    """Everything precomputed from the reference for one part."""

    region: Region
    template: np.ndarray  # grayscale template at the part's scale
    exclude: tuple[Rect, ...] = ()  # other parts' boxes (grown), full-res px, cut out of this part's ring
    ring_map: np.ndarray | None = None  # scaled crop size, 1 = usable as ring (not another part)

    @property
    def name(self) -> str:
        return self.region.name


@dataclass(frozen=True)
class PartScore:
    name: str
    zncc: float  # best TM_CCOEFF_NORMED in the search window, -1..1
    shift: tuple[float, float]  # (dx, dy) of the best match, full-res px
    box: tuple[float, float, float, float]  # matched box, full-res px
    at_edge: bool  # best match on the border of the search range
    core: float  # core-vs-ring Bhattacharyya distance at the match position, 0..1


# --- Colour comparison helpers ------------------------------------------------------

def hsv_histogram(bgr: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    """Hue x saturation bins for colourful pixels + relative-brightness bins for greyish ones.

    - Greyish vs colourful is decided by colourfulness (max - min of B, G, R),
      not HSV saturation: saturation divides by brightness, so dark pixels
      flip to "coloured" under a slight lighting tint (see config).
    - Brightness is divided by the selection's median (median -> 128), so a
      global exposure change leaves the histogram nearly unchanged.

    Returns a float32 vector of length HUE_BINS*SAT_BINS + VAL_BINS that sums
    to 1, or all zeros when no pixel is selected.
    """
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2].astype(np.float32)
    px = bgr.astype(np.int16)
    chroma = px.max(axis=2) - px.min(axis=2)
    sel = np.ones(h.shape, bool) if mask is None else mask.astype(bool)
    coloured = sel & (chroma >= config.HIST_CHROMA_MIN)
    grey = sel & (chroma < config.HIST_CHROMA_MIN)

    hs, _, _ = np.histogram2d(
        h[coloured], s[coloured],
        bins=(config.HIST_HUE_BINS, config.HIST_SAT_BINS),
        range=((0, 180), (0, 256)),
    )
    median = float(np.median(v[sel])) if sel.any() else 128.0
    v_rel = np.clip(v[grey] * (128.0 / max(median, 1.0)), 0, 255)
    vh, _ = np.histogram(v_rel, bins=config.HIST_VAL_BINS, range=(0, 256))
    vec = np.concatenate([hs.ravel(), vh]).astype(np.float32)
    total = vec.sum()
    return vec / total if total > 0 else vec


def bhattacharyya(p: np.ndarray, q: np.ndarray) -> float:
    """Bhattacharyya distance between two histograms that each sum to 1.

    ``sqrt(1 - sum(sqrt(p*q)))``: 0 for identical, 1 for no overlap. Same value
    as OpenCV's ``HISTCMP_BHATTACHARYYA`` for normalised inputs. An empty
    histogram counts as completely different (1.0).
    """
    if p.sum() <= 0 or q.sum() <= 0:
        return 1.0
    bc = float(np.sum(np.sqrt(p.astype(np.float64) * q.astype(np.float64))))
    return float(np.sqrt(max(0.0, 1.0 - bc)))


def ring_mask(image_shape: tuple[int, ...], box: tuple[int, int, int, int],
              frac: float = config.RING_WIDTH_FRAC) -> tuple[tuple[int, int, int, int], np.ndarray]:
    """The band of board around ``box``: returns (outer rect x0,y0,x1,y1, mask inside it).

    Width = ``frac`` x the box's short side, clipped to the image.
    """
    ih, iw = image_shape[:2]
    x, y, w, h = box
    r = max(1, round(frac * min(w, h)))
    x0, y0, x1, y1 = max(0, x - r), max(0, y - r), min(iw, x + w + r), min(ih, y + h + r)
    mask = np.ones((y1 - y0, x1 - x0), np.uint8)
    mask[y - y0:y - y0 + h, x - x0:x - x0 + w] = 0
    return (x0, y0, x1, y1), mask


# --- Core-vs-ring ---------------------------------------------------------------------

def exclusion_margin_px(image_shape: tuple[int, ...]) -> int:
    """How far other boxes are grown before being cut out of a ring (scales with resolution)."""
    return max(1, round(config.RING_EXCLUDE_FRAC * max(image_shape[:2])))


def exclusion_rects(boxes: list[tuple[int, int, int, int]], own: int, margin: int) -> tuple[Rect, ...]:
    """Every box except ``boxes[own]``, grown by ``margin`` px, as rects."""
    return tuple((x - margin, y - margin, x + w + margin, y + h + margin)
                 for i, (x, y, w, h) in enumerate(boxes) if i != own)


def ring_with_exclusion(image_shape: tuple[int, ...], box: tuple[int, int, int, int],
                        exclude: tuple[Rect, ...] = ()) -> tuple[Rect, np.ndarray]:
    """The ring of ``ring_mask`` with the ``exclude`` rectangles cut out."""
    (x0, y0, x1, y1), mask = ring_mask(image_shape, box)
    for ex0, ey0, ex1, ey1 in exclude:
        cx0, cy0, cx1, cy1 = max(x0, ex0), max(y0, ey0), min(x1, ex1), min(y1, ey1)
        if cx0 < cx1 and cy0 < cy1:
            mask[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] = 0
    return (x0, y0, x1, y1), mask


def ring_keep_fraction(image_shape: tuple[int, ...], box: tuple[int, int, int, int],
                       exclude: tuple[Rect, ...]) -> float:
    """Share of the ring's pixels left after the exclusions (1.0 = nothing cut)."""
    _, full = ring_mask(image_shape, box)
    _, kept = ring_with_exclusion(image_shape, box, exclude)
    return float(kept.sum()) / max(1, int(full.sum()))


def core_rect(box: tuple[int, int, int, int], frac: float = config.CORE_FRAC) -> tuple[int, int, int, int]:
    """The middle ``frac`` (per side) of the box, as (x, y, w, h)."""
    x, y, w, h = box
    cw, ch = max(1, round(w * frac)), max(1, round(h * frac))
    return x + (w - cw) // 2, y + (h - ch) // 2, cw, ch


def core_vs_ring_masked(image: np.ndarray, box: tuple[int, int, int, int], ring_rect: Rect,
                        ring: np.ndarray) -> float:
    """Bhattacharyya distance between the box's core and a given ring (rect + mask inside it).

    High (~0.8-1.0) when a part's body sits on the board; collapses when the
    footprint looks like the surrounding board. If the ring is cut away
    completely, the empty histogram gives 1.0 (cannot tell; ``reliable``
    flags such parts at calibration).
    """
    cx, cy, cw, ch = core_rect(box)
    x0, y0, x1, y1 = ring_rect
    return bhattacharyya(hsv_histogram(image[cy:cy + ch, cx:cx + cw]), hsv_histogram(image[y0:y1, x0:x1], ring))


def core_vs_ring(image: np.ndarray, box: tuple[int, int, int, int], exclude: tuple[Rect, ...] = ()) -> float:
    """Core-vs-ring on any image, ring built here (tests/tools; inspection uses ``score_crop``)."""
    rect, mask = ring_with_exclusion(image.shape, box, exclude)
    return core_vs_ring_masked(image, box, rect, mask)


def build_ring_map(region: Region, exclude: tuple[Rect, ...]) -> np.ndarray:
    """Per part, once: which scaled-crop pixels may be used as ring (1) or belong to another part (0).

    The ring follows the ZNCC match, so its exact pixels change per photo; this
    map makes each per-photo ring a slice plus zeroing the box. Excluded boxes are
    rounded outwards, so a neighbour's edge never leaks into the ring.
    """
    cw, ch = region.crop_size
    x0, y0 = region.crop[:2]
    out = np.ones((ch, cw), np.uint8)
    for ex0, ey0, ex1, ey1 in exclude:
        u0, v0 = max(0, int(np.floor((ex0 - x0) * region.sx))), max(0, int(np.floor((ey0 - y0) * region.sy)))
        u1, v1 = min(cw, int(np.ceil((ex1 - x0) * region.sx))), min(ch, int(np.ceil((ey1 - y0) * region.sy)))
        if u0 < u1 and v0 < v1:
            out[v0:v1, u0:u1] = 0
    return out


def ring_from_map(ring_map: np.ndarray, box: tuple[int, int, int, int], r: int) -> tuple[Rect, np.ndarray]:
    """The ring of width ``r`` around ``box`` (scaled-crop px), cut from the part's ring map."""
    ch, cw = ring_map.shape
    x, y, w, h = box
    x0, y0, x1, y1 = max(0, x - r), max(0, y - r), min(cw, x + w + r), min(ch, y + h + r)
    mask = ring_map[y0:y1, x0:x1].copy()
    mask[max(0, y - y0):y + h - y0, max(0, x - x0):x + w - x0] = 0
    return (x0, y0, x1, y1), mask


def expected_box(region: Region) -> tuple[int, int, int, int]:
    """The part's box at its annotated position, in scaled-crop px."""
    u, v = region.window_offset
    tx, ty, tw, th = region.template_rect
    return u + tx, v + ty, tw, th


def model_ring_kept(model: PartModel) -> float:
    """Share of the part's ring (at the annotated position) left after other parts are cut out."""
    box, r = expected_box(model.region), model.region.ring_px
    _, kept = ring_from_map(model.ring_map, box, r)
    _, full = ring_from_map(np.ones_like(model.ring_map), box, r)
    return float(kept.sum()) / max(1, int(full.sum()))


# --- Prepare (reference, once) ------------------------------------------------------

def prepare_part(reference: np.ndarray, region: Region, exclude: tuple[Rect, ...] = ()) -> PartModel:
    """Precompute the grayscale template and the ring map for one part.

    The template is cut from the *scaled* reference crop, so the test window
    is compared at exactly the same scale and resampling.
    """
    window = window_of(crop_scaled(reference, region), region)
    tx, ty, tw, th = region.template_rect
    return PartModel(region=region, template=cv2.cvtColor(window[ty:ty + th, tx:tx + tw], cv2.COLOR_BGR2GRAY),
                     exclude=exclude, ring_map=build_ring_map(region, exclude))


def prepare_parts(reference: np.ndarray, regions: list[Region]) -> list[PartModel]:
    """All parts of a board; each part's ring excludes the other parts' boxes."""
    boxes = [r.part.box for r in regions]
    margin = exclusion_margin_px(reference.shape)
    return [prepare_part(reference, r, exclusion_rects(boxes, i, margin)) for i, r in enumerate(regions)]


# --- Score (test photo, per part) ----------------------------------------------------

def zncc_match(model: PartModel, window_gray: np.ndarray) -> tuple[float, tuple[int, int], bool]:
    """Best ZNCC of the template inside the scaled grayscale search window.

    Returns ``(score, (mx, my), at_edge)``. ``at_edge`` is True when the best
    position lies on the border of the search range on a side where the range
    extends beyond the expected position: the part may have drifted further
    than the tolerance, so the score may be an underestimate. A border that *is*
    the expected position (window clipped at the image edge) does not count.
    """
    scores = cv2.matchTemplate(window_gray, model.template, cv2.TM_CCOEFF_NORMED)
    # A flat (zero-variance) patch makes the normalisation 0/0; treat as no match.
    scores = np.nan_to_num(scores, nan=-1.0, posinf=-1.0, neginf=-1.0)
    _, best, _, (mx, my) = cv2.minMaxLoc(scores)
    tx, ty = model.region.template_rect[:2]
    max_x, max_y = scores.shape[1] - 1, scores.shape[0] - 1
    at_edge = (mx == 0 and tx > 0) or (mx == max_x and max_x > tx) \
        or (my == 0 and ty > 0) or (my == max_y and max_y > ty)
    return float(best), (mx, my), bool(at_edge)


def score_crop(model: PartModel, scaled_crop: np.ndarray) -> tuple[float, tuple[int, int], bool, float]:
    """Both checks on the part's scaled crop: ``(zncc, match position, at_edge, core)``.

    Shared by inspection (``score_part``) and calibration (jittered crops), so
    both measure exactly the same way. The matched box always lies inside the
    window, hence inside the crop.
    """
    region = model.region
    best, loc, at_edge = zncc_match(model, cv2.cvtColor(window_of(scaled_crop, region), cv2.COLOR_BGR2GRAY))
    u, v = region.window_offset
    _, _, tw, th = region.template_rect
    box = (u + loc[0], v + loc[1], tw, th)
    rect, ring = ring_from_map(model.ring_map, box, region.ring_px)
    return best, loc, at_edge, core_vs_ring_masked(scaled_crop, box, rect, ring)


def score_part(model: PartModel, aligned_test: np.ndarray) -> PartScore:
    """Searched ZNCC, then core-vs-ring at the match position, for one part.

    ``aligned_test`` must already be on the reference pixel grid (cv/align.py).
    """
    best, loc, at_edge, core = score_crop(model, crop_scaled(aligned_test, model.region))
    box, shift = match_to_box(model.region, loc)
    return PartScore(model.name, best, shift, box, at_edge, core)


def score_image(models: list[PartModel], aligned_test: np.ndarray) -> list[PartScore]:
    return [score_part(m, aligned_test) for m in models]
