// Pure coordinate maths for the annotation canvas (no DOM, no Konva), so it can be
// unit-tested in static/dev/tests.html.
//
// Coordinate systems:
// - image px: full-resolution, upright reference pixels (what the API stores).
//   The Konva image node is laid out at the full-res size, so Konva "world"
//   coordinates ARE image px; display.jpg is just stretched onto that node.
//   display_scale (display_px = image_px * display_scale) is therefore never needed
//   for box maths, and there is no rounding drift from it.
// - screen px: CSS pixels inside the canvas. screen = image * view.scale + view.offset.

/** Drags shorter than this on screen (either side) are clicks, not boxes. */
export const MIN_DRAG_SCREEN_PX = 5;

/** Rectangle from two corners in any order (a reverse drag gives positive w and h). */
export function normRect(x0, y0, x1, y1) {
  return { x: Math.min(x0, x1), y: Math.min(y0, y1), w: Math.abs(x1 - x0), h: Math.abs(y1 - y0) };
}

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

/**
 * Snap a box to whole image pixels, fully inside a W x H image, at least 1 x 1.
 * Rounds the two corners (not x and w separately), so a box keeps its edges where
 * they were drawn instead of growing or shrinking by rounding w.
 */
export function snapBox(box, W, H) {
  let x0 = clamp(Math.round(box.x), 0, W - 1);
  let y0 = clamp(Math.round(box.y), 0, H - 1);
  let x1 = clamp(Math.round(box.x + box.w), 0, W);
  let y1 = clamp(Math.round(box.y + box.h), 0, H);
  if (x1 <= x0) x1 = x0 + 1;
  if (y1 <= y0) y1 = y0 + 1;
  return { x: x0, y: y0, w: x1 - x0, h: y1 - y0 };
}

/** Keep a box of fixed size inside the image by moving it (used while dragging). */
export function keepInside(box, W, H) {
  return { ...box, x: clamp(box.x, 0, Math.max(0, W - box.w)), y: clamp(box.y, 0, Math.max(0, H - box.h)) };
}

/** Clamp a point to the image. */
export function clampPoint(p, W, H) {
  return { x: clamp(p.x, 0, W), y: clamp(p.y, 0, H) };
}

/**
 * Whole-photo view: the largest scale that shows the full W x H image inside a
 * viewW x viewH panel with `pad` screen px around it, centred. Never crops or stretches.
 */
export function fitView(W, H, viewW, viewH, pad = 0) {
  const scale = Math.max(1e-6, Math.min((viewW - 2 * pad) / W, (viewH - 2 * pad) / H));
  return { scale, offset: { x: (viewW - W * scale) / 2, y: (viewH - H * scale) / 2 } };
}

/** Most zoomed-in view: 8 screen px per full-res image px (enough to place an edge on a pixel). */
export const MAX_ZOOM = 8;

/** Zoom limits: never smaller than the whole-photo view, never past MAX_ZOOM (or fit, if larger). */
export function clampScale(scale, fitScale) {
  return Math.min(Math.max(fitScale, MAX_ZOOM), Math.max(fitScale, scale));
}

/** Offset that keeps the image point under screen point `at` fixed when the scale changes. */
export function zoomOffset(at, view, newScale) {
  const p = toImage(at, view);
  return { x: at.x - p.x * newScale, y: at.y - p.y * newScale };
}

/**
 * Keep the photo from being panned away: it always reaches the middle of the panel
 * on both axes (the whole-photo view, centred, always satisfies this).
 */
export function clampPan(offset, scale, W, H, viewW, viewH) {
  return {
    x: clamp(offset.x, viewW / 2 - W * scale, viewW / 2),
    y: clamp(offset.y, viewH / 2 - H * scale, viewH / 2),
  };
}

export function toScreen(p, view) {
  return { x: p.x * view.scale + view.offset.x, y: p.y * view.scale + view.offset.y };
}

export function toImage(p, view) {
  return { x: (p.x - view.offset.x) / view.scale, y: (p.y - view.offset.y) / view.scale };
}

/** True when a drag of (w, h) image px is too small on screen to be a deliberate box. */
export function isClick(w, h, scale) {
  return w * scale < MIN_DRAG_SCREEN_PX || h * scale < MIN_DRAG_SCREEN_PX;
}

/**
 * After a Konva Transformer resize the node has scaleX/scaleY != 1. Fold the scale
 * into width and height (so strokes and later maths see a plain rectangle), then snap.
 */
export function foldScale(node, W, H) {
  return snapBox({ x: node.x, y: node.y, w: node.width * node.scaleX, h: node.height * node.scaleY }, W, H);
}

/** Box as the API wants it: [x, y, w, h] whole numbers. */
export function toApiBox(b) {
  return [b.x, b.y, b.w, b.h];
}

export function fromApiBox([x, y, w, h]) {
  return { x, y, w, h };
}

/**
 * Result box [x, y, w, h] in test-photo px as CSS percentages of the photo
 * ({left, top, width, height}), clipped to the photo. A box from the inverse
 * alignment can poke past the edge; null when nothing of it is inside.
 * Percentages let the box scale with the photo at any displayed size, so
 * nothing has to be recomputed when the window is resized.
 */
export function boxPercent([x, y, w, h], W, H) {
  const x0 = clamp(x, 0, W), y0 = clamp(y, 0, H);
  const x1 = clamp(x + w, 0, W), y1 = clamp(y + h, 0, H);
  if (x1 <= x0 || y1 <= y0) return null;
  return { left: (100 * x0) / W, top: (100 * y0) / H, width: (100 * (x1 - x0)) / W, height: (100 * (y1 - y0)) / H };
}
