"""EXPERIMENT: colour-matched "missing" images for the normalized-drop study.

    python tools/make_colour_matched.py data/dev/test_board_1

For every part in parts_experiment.json, two edits of the reference, one part per image
(the other parts stay present and act as extra perturbed present cases):

a. flat_same_colour: the whole box filled with the median colour of the part's
   core (its body). Same colour as the part, but markings and texture are gone.
   This is the hardest case for a colour check: core-vs-ring barely changes.
b. same_colour_with_pads: (a) plus flat silver rectangles where the reference
   had metal (pins, terminals, end caps), so the pin structure that ZNCC locks
   onto is roughly still there.

Pad rectangles: inside the reference box, metal = low colourfulness (max-min of
B,G,R < HIST_CHROMA_MIN) and bright (V above the box's EXP_PAD_V_PERCENTILE-th
percentile). White silkscreen inside the box also qualifies. After a
morphological open, every connected region above a minimum area becomes its
bounding rectangle, filled with the median colour of the metal pixels.

Each edited image is then perturbed as a whole (rotation, shift, brightness,
tint, blur, noise; ranges in cv/config.py EXPERIMENTAL), saved as PNG, and its
parameters recorded in labels_colour_matched.json. Before/after crops are saved
for a visual check.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a plain script

from cv import config  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import load_parts  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "results" / "normalized_drop" / "images"
VARIANTS = ("flat_same_colour", "same_colour_with_pads")
SEED_BASE = 300


def core_rect(box: tuple[int, int, int, int], frac: float = config.EXP_CORE_FRAC) -> tuple[int, int, int, int]:
    x, y, w, h = box
    cw, ch = max(1, round(w * frac)), max(1, round(h * frac))
    return x + (w - cw) // 2, y + (h - ch) // 2, cw, ch


def body_colour(image: np.ndarray, box: tuple[int, int, int, int]) -> np.ndarray:
    cx, cy, cw, ch = core_rect(box)
    return np.median(image[cy:cy + ch, cx:cx + cw].reshape(-1, 3), axis=0)


def metal_rects(image: np.ndarray, box: tuple[int, int, int, int]) -> tuple[list[tuple[int, int, int, int]], np.ndarray]:
    """Bounding rectangles (full-res x, y, w, h) of the metal regions in the box + their median colour."""
    x, y, w, h = box
    crop = image[y:y + h, x:x + w]
    px = crop.astype(np.int16)
    chroma = px.max(axis=2) - px.min(axis=2)
    v = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[..., 2]
    metal = ((chroma < config.HIST_CHROMA_MIN) & (v > np.percentile(v, config.EXP_PAD_V_PERCENTILE))).astype(np.uint8)
    k = 3 if min(w, h) >= 40 else 2
    metal = cv2.morphologyEx(metal, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(metal, connectivity=8)
    min_area = max(4, int(0.002 * w * h))
    rects = [(x + int(sx), y + int(sy), int(sw), int(sh))
             for sx, sy, sw, sh, area in stats[1:] if area >= min_area]
    colour = np.median(crop[metal.astype(bool)], axis=0) if metal.any() else np.array([190, 190, 190])
    return rects, colour


def edit(reference: np.ndarray, box: tuple[int, int, int, int], variant: str) -> tuple[np.ndarray, int]:
    out = reference.copy()
    x, y, w, h = box
    out[y:y + h, x:x + w] = body_colour(reference, box).astype(np.uint8)
    n_pads = 0
    if variant == "same_colour_with_pads":
        rects, colour = metal_rects(reference, box)
        for rx, ry, rw, rh in rects:
            out[ry:ry + rh, rx:rx + rw] = colour.astype(np.uint8)
        n_pads = len(rects)
    return out, n_pads


def perturb(image: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, dict]:
    """Whole-image 'new shot': rotation about the centre, shift, brightness, tint, blur, noise."""
    h, w = image.shape[:2]
    rot = float(rng.uniform(-1, 1) * config.EXP_PERTURB_ROT_DEG)
    dx, dy = (rng.uniform(-1, 1, 2) * config.EXP_PERTURB_SHIFT_PX).tolist()
    m = cv2.getRotationMatrix2D((w / 2, h / 2), rot, 1.0)
    m[:, 2] += (dx, dy)
    out = cv2.warpAffine(image, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    gain = float(rng.uniform(1 - config.EXP_PERTURB_BRIGHTNESS, 1 + config.EXP_PERTURB_BRIGHTNESS))
    tint = rng.uniform(1 - config.EXP_PERTURB_TINT, 1 + config.EXP_PERTURB_TINT, 3)
    out *= gain * tint
    blur = float(rng.uniform(0, config.EXP_PERTURB_BLUR_MAX))
    if blur > 0.3:
        out = cv2.GaussianBlur(out, (0, 0), blur)
    out += rng.normal(0, config.EXP_PERTURB_NOISE, out.shape)
    params = {"rot": round(rot, 2), "shift": [round(dx, 1), round(dy, 1)], "gain": round(gain, 3),
              "tint_bgr": [round(float(t), 3) for t in tint], "blur": round(blur, 2), "noise": config.EXP_PERTURB_NOISE}
    return np.clip(out, 0, 255).astype(np.uint8), params


def crop_pair(before: np.ndarray, after: np.ndarray, box: tuple[int, int, int, int], title: str) -> np.ndarray:
    x, y, w, h = box
    m = max(10, min(w, h) // 3)
    ih, iw = before.shape[:2]
    x0, y0, x1, y1 = max(0, x - m), max(0, y - m), min(iw, x + w + m), min(ih, y + h + m)
    pair = np.hstack([before[y0:y1, x0:x1], np.full((y1 - y0, 4, 3), 255, np.uint8), after[y0:y1, x0:x1]])
    scale = max(1, 200 // pair.shape[0])
    pair = cv2.resize(pair, None, fx=scale, fy=scale, interpolation=cv2.INTER_NEAREST)
    bar = np.zeros((22, pair.shape[1], 3), np.uint8)
    cv2.putText(bar, title, (4, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
    return np.vstack([bar, pair])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", type=Path)
    args = ap.parse_args()

    parts = load_parts(args.board / "parts_experiment.json")
    reference = load_image(args.board / parts.reference).image
    (OUT / "crops").mkdir(parents=True, exist_ok=True)

    labels: dict[str, dict] = {}
    i = 0
    for variant in VARIANTS:
        for part in parts.parts:
            seed = SEED_BASE + i
            i += 1
            edited, n_pads = edit(reference, part.box, variant)
            final, params = perturb(edited, np.random.default_rng(seed))
            name = f"cm_{variant}_{part.name}.png"
            cv2.imwrite(str(OUT / name), final)
            cv2.imwrite(str(OUT / "crops" / f"{variant}_{part.name}.png"),
                        crop_pair(reference, final, part.box, f"{part.name} {variant} (left: reference, right: test)"))
            labels[name] = {"missing": [part.name], "source": variant, "seed": seed, **params,
                            **({"pads": n_pads} if variant == "same_colour_with_pads" else {})}
            print(f"{name:<45} seed {seed}" + (f"  pads {n_pads}" if n_pads else ""))

    (OUT / "labels_colour_matched.json").write_text(
        "{\n" + ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in labels.items()) + "\n}\n", encoding="utf-8")
    print(f"\nwrote {len(labels)} images + labels_colour_matched.json to {OUT}")


if __name__ == "__main__":
    main()
