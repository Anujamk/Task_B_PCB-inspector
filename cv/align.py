"""Bring a test photo into the reference image's pixel grid.

Two methods behind one interface, ``align(ref, test) -> (aligned, info)``:

- **Feature-based alignment** (``method == "homography"``, the default):
  keypoints in both images -> matches that pass Lowe's ratio test -> a
  homography fitted robustly (MAGSAC) -> sanity checks -> the photo warped onto
  the reference grid. A homography is the exact model for a flat object seen
  from two camera positions, and a PCB is nearly flat, so one 3x3 matrix undoes
  shift, rotation, zoom and tilt at once. That lets a photo framed differently
  (closer, further, cropped, tilted) still line up, where resize-only alignment
  would stretch it into the wrong place.

- **Resize-only alignment** (``method == "resize"``): the photo is resized to
  the reference size, nothing is warped. Used when feature-based alignment is
  switched off (``ALIGN_METHOD``) and as the **fallback** whenever the fit is
  rejected. The per-part search (cv/score.py) still absorbs small drift.

Why the sanity checks: PCBs are full of repeated patterns (pins, vias, resistor
rows), so keypoints can match the wrong copy. MAGSAC drops most wrong matches,
but a fit can still be confidently wrong (e.g. a different board, or matches
clumped in one corner). A rejected fit falls back to resize-only and says so
(``fallback_reason``), instead of warping the photo into a wrong answer.

No ECC refinement for now: the per-part ZNCC search already absorbs the few
pixels of error left after a homography.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

import cv2
import numpy as np

from cv import config

STATUS_OK = "ok"
STATUS_WARNING = "warning"
STATUS_FAILED = "failed"  # reserved: neither method returns it (fallback is resize-only)

METHOD_RESIZE = "resize"
METHOD_HOMOGRAPHY = "homography"


@dataclass(frozen=True)
class AlignInfo:
    """What alignment did, in a form the API/UI can show directly."""

    method: str  # "homography" | "resize"
    status: str  # "ok" | "warning" | "failed"
    message: str  # human-readable, empty when status is "ok"
    test_size: tuple[int, int]  # (width, height) of the photo as loaded
    ref_size: tuple[int, int]  # (width, height) of the reference
    # 3x3 matrix mapping test pixel (x, y, 1) -> reference pixel: diag(sx, sy, 1)
    # for resize-only, a full homography otherwise.
    matrix: np.ndarray = field(repr=False, compare=False)
    inliers: int = 0  # keypoint matches consistent with the homography (0 for resize-only)
    fallback_reason: str = ""  # why feature-based alignment was rejected ("" = not rejected)
    stretched: str = ""  # set when resize-only stretched a photo of another shape


def _size(img: np.ndarray) -> tuple[int, int]:
    return int(img.shape[1]), int(img.shape[0])


def map_points(matrix: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Apply a 3x3 alignment matrix to N x 2 points (test px -> reference px)."""
    pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
    homog = np.hstack([pts, np.ones((len(pts), 1))]) @ matrix.T
    return homog[:, :2] / homog[:, 2:3]


def _corners(size: tuple[int, int]) -> np.ndarray:
    w, h = size
    return np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float64)


def _area_inside(quad: np.ndarray, size: tuple[int, int]) -> float:
    """Area of a convex quad (N x 2) that lies inside the rectangle [0, w] x [0, h]."""
    area, _ = cv2.intersectConvexConvex(quad.astype(np.float32), _corners(size).astype(np.float32))
    return max(0.0, float(area))


# --- Resize-only ------------------------------------------------------------------------

def align_resize(ref_size: tuple[int, int], test: np.ndarray,
                 fallback_reason: str = "") -> tuple[np.ndarray, AlignInfo]:
    """Resize ``test`` onto the reference grid. Never fails: a photo of another
    shape (also portrait vs landscape) is stretched and flagged."""
    test_size = _size(test)
    (rw, rh), (tw, th) = ref_size, test_size
    matrix = np.diag([rw / tw, rh / th, 1.0])

    if test_size == ref_size:
        aligned = test.copy()
    else:
        # INTER_AREA averages source pixels when shrinking (no aliasing on fine
        # traces); it is not meant for enlarging, where INTER_LINEAR is used.
        interp = cv2.INTER_AREA if tw * th > rw * rh else cv2.INTER_LINEAR
        aligned = cv2.resize(test, ref_size, interpolation=interp)

    stretched = ""
    aspect_diff = abs((tw / th) / (rw / rh) - 1.0)
    if aspect_diff > config.ASPECT_TOLERANCE:
        stretched = (f"Photo has a different shape than the reference ({tw}x{th} vs {rw}x{rh}, "
                     f"{aspect_diff:.0%} aspect difference); it was stretched to fit, so results may be off.")
    message = " ".join(m for m in (_fallback_message(fallback_reason), stretched) if m)
    status = STATUS_WARNING if message else STATUS_OK
    return aligned, AlignInfo(METHOD_RESIZE, status, message, test_size, ref_size, matrix,
                              fallback_reason=fallback_reason, stretched=stretched)


def _fallback_message(reason: str) -> str:
    return f"Couldn't line the photo up with the reference ({reason}); checked as taken." if reason else ""


# --- Feature-based ----------------------------------------------------------------------

def _detector(name: str):
    """SIFT or ORB (the only two in opencv-python-headless 5.1; AKAZE needs contrib).

    SIFT: float descriptors, compared with L2. ORB: binary descriptors, Hamming.
    """
    if name == "sift":
        return cv2.SIFT_create(nfeatures=config.ALIGN_MAX_FEATURES), cv2.NORM_L2
    if name == "orb":
        return cv2.ORB_create(nfeatures=config.ALIGN_MAX_FEATURES), cv2.NORM_HAMMING
    raise ValueError(f"unknown ALIGN_DETECTOR {name!r} (use 'sift' or 'orb')")


@dataclass(frozen=True)
class _Features:
    points: np.ndarray  # N x 2, full-res px of the image they came from
    descriptors: np.ndarray | None


def _features(image: np.ndarray, detector) -> _Features:
    """Keypoints on a grey copy at ``ALIGN_WORK_LONG_SIDE``, returned in full-res px.

    A fixed working size keeps the time per photo flat (a 12 MP photo costs the
    same as a 1 MP one) and gives both images keypoints at a similar scale.
    """
    h, w = image.shape[:2]
    f = min(1.0, config.ALIGN_WORK_LONG_SIDE / max(h, w))
    grey = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    if f < 1.0:
        grey = cv2.resize(grey, (max(1, round(w * f)), max(1, round(h * f))), interpolation=cv2.INTER_AREA)
    kps, des = detector.detectAndCompute(grey, None)
    pts = np.array([kp.pt for kp in kps], np.float64).reshape(-1, 2) / f
    return _Features(pts, des)


def check_homography(H: np.ndarray, test_size: tuple[int, int], ref_size: tuple[int, int],
                     inlier_ref_pts: np.ndarray) -> str:
    """Reasons a fitted homography is not believable; "" if it passes.

    Each check catches a way a fit can be confidently wrong:
    - zoom: the board appears more than ALIGN_MAX_ZOOM times bigger/smaller than
      a same-framing photo would (resolution differences already factored out);
    - anisotropy / mirror: a real camera does not squash one axis or flip the board;
    - perspective: strong tilt makes the w term vary a lot across the photo; the
      task assumes roughly the same camera position, so a big tilt means a bad fit;
    - outline: the photo's outline must stay a convex quad covering at least
      ALIGN_MIN_COVERAGE of the reference;
    - spread: inliers clumped in a small area extrapolate badly to the far parts.
    """
    tw, th = test_size
    rw, rh = ref_size
    corners = _corners(test_size)
    w = np.hstack([corners, np.ones((4, 1))]) @ H[2]
    if np.any(w <= 0):
        return "the fit folds the photo over"
    if w.max() / w.min() > config.ALIGN_MAX_PERSPECTIVE:
        return "the fit needs too much tilt"

    # Linear part at the photo's centre (the local Jacobian), in units where 1 = same framing.
    cx, cy = tw / 2, th / 2
    wc = H[2] @ [cx, cy, 1.0]
    p = H @ [cx, cy, 1.0]
    J = (H[:2, :2] - np.outer(p[:2] / wc, H[2, :2])) / wc
    expected = np.sqrt((rw * rh) / (tw * th))
    det = float(np.linalg.det(J))
    if det <= 0:
        return "the fit mirrors the photo"
    zoom = np.sqrt(det) / expected
    if not 1 / config.ALIGN_MAX_ZOOM <= zoom <= config.ALIGN_MAX_ZOOM:
        return f"the fit needs a zoom of {zoom:.2f}x"
    sv = np.linalg.svd(J, compute_uv=False)
    if sv[0] / sv[1] > config.ALIGN_MAX_ANISOTROPY:
        return "the fit squashes one direction"

    quad = map_points(H, corners)
    if not cv2.isContourConvex(quad.astype(np.float32)):
        return "the fit twists the photo"
    if _area_inside(quad, ref_size) / (rw * rh) < config.ALIGN_MIN_COVERAGE:
        return "the photo covers too little of the board"

    hull = cv2.convexHull(inlier_ref_pts.astype(np.float32))
    if cv2.contourArea(hull) / (rw * rh) < config.ALIGN_MIN_INLIER_SPREAD:
        return "matching features are bunched in one area"
    return ""


class Aligner:
    """One reference, ready to align photos: its keypoints are computed once and reused."""

    def __init__(self, reference: np.ndarray, method: str | None = None, detector: str | None = None) -> None:
        self.ref_size = _size(reference)
        self.method = method or config.ALIGN_METHOD
        self.detector_name = detector or config.ALIGN_DETECTOR
        self._reference = reference
        self._ref_feats: _Features | None = None  # lazy: resize-only never needs them

    def align(self, test: np.ndarray) -> tuple[np.ndarray | None, AlignInfo]:
        if self.method == METHOD_RESIZE:
            return align_resize(self.ref_size, test)
        H, inliers, reason = self.fit(test)
        if reason:
            aligned, info = align_resize(self.ref_size, test, fallback_reason=reason)
            return aligned, replace(info, inliers=inliers)
        if self.correction_px(H, _size(test)) <= config.ALIGN_SNAP_FRAC * max(self.ref_size):
            # The photo is already where the resize puts it: warping would only add
            # resampling blur (sharpness x0.9, boxes off by a pixel) for drift the
            # per-part search absorbs anyway and calibration jittered for.
            aligned, info = align_resize(self.ref_size, test)
            return aligned, replace(info, inliers=inliers)
        return self.warp(test, H), AlignInfo(METHOD_HOMOGRAPHY, STATUS_OK, "", _size(test), self.ref_size, H,
                                             inliers=inliers)

    def correction_px(self, H: np.ndarray, test_size: tuple[int, int]) -> float:
        """How far (reference px) the homography moves the photo's corners compared with a plain resize."""
        (rw, rh), (tw, th) = self.ref_size, test_size
        corners = _corners(test_size)
        return float(np.abs(map_points(H, corners) - map_points(np.diag([rw / tw, rh / th, 1.0]), corners)).max())

    def fit(self, test: np.ndarray) -> tuple[np.ndarray | None, int, str]:
        """Homography test px -> reference px: ``(H, inliers, "")`` or ``(None, inliers, reason)``."""
        detector, norm = _detector(self.detector_name)
        if self._ref_feats is None:
            self._ref_feats = _features(self._reference, detector)
        ref, tst = self._ref_feats, _features(test, detector)
        if ref.descriptors is None or tst.descriptors is None or len(ref.points) < 2 or len(tst.points) < 2:
            return None, 0, "no features found"

        # Lowe's ratio test: keep a match only if it is clearly better than the
        # second-best candidate. On repeated PCB patterns the two are often close,
        # and those ambiguous matches are the dangerous ones.
        pairs = cv2.BFMatcher(norm).knnMatch(tst.descriptors, ref.descriptors, k=2)
        good = [p[0] for p in pairs if len(p) == 2 and p[0].distance < config.ALIGN_RATIO * p[1].distance]
        if len(good) < config.ALIGN_MIN_INLIERS:
            return None, 0, f"only {len(good)} matching features" if good else "no matching features"
        src = tst.points[[m.queryIdx for m in good]]
        dst = ref.points[[m.trainIdx for m in good]]

        # MAGSAC: robust fit that scores each model by how well *all* matches fit
        # (not just a 0/1 inlier count), so the threshold matters less. The
        # threshold is set in reference px, scaled from the working size.
        thresh = config.ALIGN_RANSAC_PX * max(self.ref_size) / config.ALIGN_WORK_LONG_SIDE
        H, mask = cv2.findHomography(src, dst, cv2.USAC_MAGSAC, thresh, maxIters=config.ALIGN_MAX_ITERS,
                                     confidence=0.999)
        if H is None or mask is None:
            return None, 0, "no consistent fit"
        inl = mask.ravel().astype(bool)
        n = int(inl.sum())
        if n < config.ALIGN_MIN_INLIERS:
            return None, n, f"only {n} consistent matches"
        if n / len(good) < config.ALIGN_MIN_INLIER_RATIO:
            return None, n, f"only {n / len(good):.0%} of matches agree"
        H = H / H[2, 2]
        reason = check_homography(H, _size(test), self.ref_size, dst[inl])
        return (None, n, reason) if reason else (H, n, "")

    def warp(self, test: np.ndarray, H: np.ndarray) -> np.ndarray:
        """Warp ``test`` onto the reference grid with ``H``; outside the photo is black.

        A photo with more pixels than the reference is first shrunk uniformly
        with INTER_AREA (as resize-only does), so the warp itself never
        downsamples by much: a bilinear warp that shrinks a lot would alias
        fine traces. Black outside: a part that falls outside the photo then
        reads as missing rather than as smeared edge pixels (inspect also flags
        it as out of view).
        """
        tw, th = _size(test)
        rw, rh = self.ref_size
        p = min(1.0, np.sqrt((rw * rh) / (tw * th)))
        src, P = test, np.eye(3)
        if p < 1.0:
            src = cv2.resize(test, (max(1, round(tw * p)), max(1, round(th * p))), interpolation=cv2.INTER_AREA)
            P = np.diag([src.shape[1] / tw, src.shape[0] / th, 1.0])
        return cv2.warpPerspective(src, H @ np.linalg.inv(P), self.ref_size, flags=cv2.INTER_LINEAR,
                                   borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def align(ref: np.ndarray, test: np.ndarray) -> tuple[np.ndarray | None, AlignInfo]:
    """Align ``test`` onto ``ref``'s pixel grid; return ``(aligned, info)``.

    One-off convenience; ``Aligner`` keeps the reference keypoints between photos.
    ``aligned`` is typed ``| None`` for ``STATUS_FAILED``, which no method returns
    today (a rejected fit falls back to resize-only).
    """
    return Aligner(ref).align(test)


def valid_mask(info: AlignInfo, size: tuple[int, int]) -> np.ndarray:
    """Which pixels of the reference grid (scaled to ``size`` = (w, h)) came from the photo.

    All True for resize-only; for a homography, False where the warp filled black.
    Photo-quality checks use it so the black fill does not read as "too dark".
    """
    w, h = size
    if info.method != METHOD_HOMOGRAPHY:
        return np.ones((h, w), bool)
    (tw, th), (rw, rh) = info.test_size, info.ref_size
    S = np.diag([w / rw, h / rh, 1.0])
    T = np.diag([tw / w, th / h, 1.0])  # a photo-shaped canvas of size (w, h) -> test px
    ones = np.full((h, w), 255, np.uint8)
    out = cv2.warpPerspective(ones, S @ info.matrix @ T, (w, h), flags=cv2.INTER_NEAREST,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return out > 0


def part_in_view(info: AlignInfo, box: tuple[float, float, float, float]) -> float:
    """Share (0-1) of a reference-px box that lies inside the test photo."""
    if info.method != METHOD_HOMOGRAPHY:
        return 1.0
    x, y, w, h = box
    quad = map_points(np.linalg.inv(info.matrix), _corners((w, h)) + [x, y])
    if not cv2.isContourConvex(quad.astype(np.float32)):
        return 0.0
    area = cv2.contourArea(quad.astype(np.float32))
    return _area_inside(quad, info.test_size) / area if area > 0 else 0.0
