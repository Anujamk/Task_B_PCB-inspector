"""Per-part scores: how well a test photo matches the reference at each part.

Two scores per part (locked decision 3), combined later by ZNCC-first fusion
(cv/inspect.py):

- **ZNCC** (``matchTemplate`` with ``TM_CCOEFF_NORMED``) of the part's reference
  template slid over its search window in the test photo. Zero-mean and
  normalised, so a global brightness/contrast change (another lamp, auto
  exposure) leaves it unchanged; only a change in the *pattern* lowers it. The
  sliding search absorbs camera drift up to the tolerance. Computed in
  **grayscale**: ZNCC should judge shape/structure; colour is the histogram's
  job, and using colour in both would count the same evidence twice. Grayscale
  is also ~3x faster.
- **HSV histogram** of the box at its *expected* position, compared with the
  reference box by Bhattacharyya distance (0 = same, 1 = disjoint). Position-free
  inside the box, so it is a second opinion that does not depend on the match.
  Colourful pixels go into a hue x saturation histogram; greyish pixels (hue is
  meaningless for them) go into brightness bins, brightness taken relative to
  the region's median so exposure changes cancel out. Both halves share one
  vector normalised to sum 1, so the split between "coloured" and "grey" also
  counts. Before the histogram, the test box is colour-corrected with
  per-channel gains from the ring of board around the part, so a white-balance
  tint between photos does not look like a change.

Work is split into ``prepare_part`` (once per part, from the reference; reused
by calibration) and ``score_part`` (per part, per test photo).
"""

from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np

from cv import config
from cv.regions import Region, crop_window, match_to_box


@dataclass(frozen=True)
class PartModel:
    """Everything precomputed from the reference for one part."""

    region: Region
    template: np.ndarray  # grayscale template at the part's scale
    ref_hist: np.ndarray  # HSV histogram of the reference box (sums to 1)
    ring_distance: float  # Bhattacharyya distance box vs surrounding ring
    colour_distinct: bool
    ring_rect: tuple[int, int, int, int]  # x0, y0, x1, y1 of the ring, full-res px
    ring_sel: np.ndarray  # bool mask of ring pixels inside ring_rect
    ref_ring_mean: np.ndarray  # mean B, G, R of the reference ring (colour correction)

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
    hist: float  # Bhattacharyya distance to the reference box, 0..1 (after colour correction)
    gains: tuple[float, float, float]  # B, G, R colour-correction gains applied before the histogram


# --- Histogram ----------------------------------------------------------------------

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


def ring_mean(image: np.ndarray, rect: tuple[int, int, int, int], sel: np.ndarray) -> np.ndarray:
    """Mean B, G, R over the ring pixels."""
    x0, y0, x1, y1 = rect
    return image[y0:y1, x0:x1][sel].astype(np.float64).mean(axis=0)


def colour_gains(ref_mean: np.ndarray, test_mean: np.ndarray) -> np.ndarray:
    """Per-channel gains that map the test ring's colour onto the reference ring's.

    Why the ring: it is board right next to the part, so it sees the same
    lighting as the part (handles uneven light, unlike one gain per photo),
    and it excludes the box, so a missing part does not bend its own
    correction. Clamped to [WB_GAIN_MIN, WB_GAIN_MAX].
    """
    gains = ref_mean / np.maximum(test_mean, 1.0)
    return np.clip(gains, config.WB_GAIN_MIN, config.WB_GAIN_MAX)


def apply_gains(bgr: np.ndarray, gains: np.ndarray) -> np.ndarray:
    return np.clip(bgr.astype(np.float32) * gains.astype(np.float32), 0, 255).astype(np.uint8)


def colour_distance_to_ring(reference: np.ndarray, box: tuple[int, int, int, int]) -> float:
    """How different the part's colours are from the board right around it.

    Computed on the full-res reference (once per part, so speed is irrelevant).
    """
    x, y, w, h = box
    (x0, y0, x1, y1), mask = ring_mask(reference.shape, box)
    ring = hsv_histogram(reference[y0:y1, x0:x1], mask)
    part = hsv_histogram(reference[y:y + h, x:x + w])
    return bhattacharyya(part, ring)


# --- Prepare (reference, once) ------------------------------------------------------

def _box_from_window(window: np.ndarray, region: Region) -> np.ndarray:
    tx, ty, tw, th = region.template_rect
    return window[ty:ty + th, tx:tx + tw]


def prepare_part(reference: np.ndarray, region: Region) -> PartModel:
    """Precompute the template, reference histogram and colour_distinct for one part.

    Template and reference histogram come from the *scaled* reference window, so
    the test box is compared at exactly the same scale and resampling.
    """
    window = crop_window(reference, region)
    box_bgr = _box_from_window(window, region)
    dist = colour_distance_to_ring(reference, region.part.box)
    rect, mask = ring_mask(reference.shape, region.part.box)
    sel = mask.astype(bool)
    return PartModel(
        region=region,
        template=cv2.cvtColor(box_bgr, cv2.COLOR_BGR2GRAY),
        ref_hist=hsv_histogram(box_bgr),
        ring_distance=dist,
        colour_distinct=dist > config.COLOUR_DISTINCT_MIN,
        ring_rect=rect,
        ring_sel=sel,
        ref_ring_mean=ring_mean(reference, rect, sel),
    )


def prepare_parts(reference: np.ndarray, regions: list[Region]) -> list[PartModel]:
    return [prepare_part(reference, r) for r in regions]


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


def score_part(model: PartModel, aligned_test: np.ndarray) -> PartScore:
    """ZNCC (searched) + colour-corrected histogram (at the expected position) for one part.

    ``aligned_test`` must already be on the reference pixel grid (cv/align.py).
    The window is cropped and scaled once and shared by both scores. ZNCC gets
    no colour correction: it is already invariant to brightness/contrast.
    The gains are applied after scaling, which is equivalent (both are linear).
    """
    window = crop_window(aligned_test, model.region)
    best, loc, at_edge = zncc_match(model, cv2.cvtColor(window, cv2.COLOR_BGR2GRAY))
    box, shift = match_to_box(model.region, loc)
    gains = colour_gains(model.ref_ring_mean, ring_mean(aligned_test, model.ring_rect, model.ring_sel))
    test_box = apply_gains(_box_from_window(window, model.region), gains)
    hist = bhattacharyya(model.ref_hist, hsv_histogram(test_box))
    return PartScore(model.name, best, shift, box, at_edge, hist, tuple(float(g) for g in gains))


def score_image(models: list[PartModel], aligned_test: np.ndarray) -> list[PartScore]:
    return [score_part(m, aligned_test) for m in models]
