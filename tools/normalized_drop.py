"""EXPERIMENT: candidate fusion rule "normalized drop, no decider" on board #1.

    python tools/make_colour_matched.py data/dev/test_board_1   (first, writes the images)
    python tools/normalized_drop.py data/dev/test_board_1                       (run v2, default)
    python tools/normalized_drop.py data/dev/test_board_1 --no-ring-exclude --methods a b \
        --out results/normalized_drop                                           (run-1 style)

Two checks per part, both "higher = present":
  1. zncc: whole-box ZNCC from the local search (cv/score.py).
  2. core: at the match position, histogram distance between the box's core
     (middle EXP_CORE_FRAC per side) and the ring just outside the box, in the
     same photo (raw distance, not a ratio). With the ring fix (default), every
     OTHER annotated box, grown by EXP_RING_EXCLUDE_DILATE_PX, is cut out of
     the ring, so a missing neighbour cannot change this part's ring.

Per part, EXP_N_JITTER jittered copies of the padded crop (pasted into the
reference) give each check's "present" distribution. No fake-missing.

  drop = (present_median - score) / max(spread, EXP_SPREAD_FLOOR)
  spread (a) = median - min,  (b) = 1.4826 * MAD
  MISSING if any check's drop > k.

Nothing here is used by the app.
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a plain script

from cv import config  # noqa: E402
from cv.align import align  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import load_parts, make_regions  # noqa: E402
from cv.score import PartModel, bhattacharyya, hsv_histogram, prepare_parts, ring_mask, score_part  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CHECKS = ("zncc", "core")
METHOD_LABELS = {"a": "median-min", "b": "1.4826*MAD"}
LIGHTING = "missing_UP_Y1_D3_lighting_changes.webp"
MISSING_SETS = ("transplant", "gemini", "flat_same_colour", "same_colour_with_pads")

Rect = tuple[int, int, int, int]  # x0, y0, x1, y1 (exclusive)


# --- geometry helpers -----------------------------------------------------------------

def box_rect(box: tuple[int, int, int, int], grow: int = 0) -> Rect:
    x, y, w, h = box
    return x - grow, y - grow, x + w + grow, y + h + grow


def overlaps(a: Rect, b: Rect) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def ring_with_exclusion(shape: tuple[int, ...], box: tuple[int, int, int, int],
                        exclude: list[Rect]) -> tuple[Rect, np.ndarray]:
    """The usual ring (cv/score.ring_mask) with the ``exclude`` rectangles cut out."""
    (x0, y0, x1, y1), mask = ring_mask(shape, box)
    for ex0, ey0, ex1, ey1 in exclude:
        cx0, cy0, cx1, cy1 = max(x0, ex0), max(y0, ey0), min(x1, ex1), min(y1, ey1)
        if cx0 < cx1 and cy0 < cy1:
            mask[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] = 0
    return (x0, y0, x1, y1), mask


# --- the two checks -------------------------------------------------------------------

def core_vs_ring(image: np.ndarray, box: tuple[int, int, int, int], exclude: list[Rect]) -> float:
    x, y, w, h = box
    f = config.EXP_CORE_FRAC
    cw, ch = max(1, round(w * f)), max(1, round(h * f))
    cx, cy = x + (w - cw) // 2, y + (h - ch) // 2
    (x0, y0, x1, y1), m = ring_with_exclusion(image.shape, box, exclude)
    return bhattacharyya(hsv_histogram(image[cy:cy + ch, cx:cx + cw]), hsv_histogram(image[y0:y1, x0:x1], m))


def both_checks(model: PartModel, image: np.ndarray, exclude: list[Rect]) -> tuple[float, float]:
    sc = score_part(model, image)
    ih, iw = image.shape[:2]
    x, y, w, h = (int(round(v)) for v in sc.box)
    x, y = min(max(0, x), iw - w), min(max(0, y), ih - h)  # keep the matched box inside the image
    return sc.zncc, core_vs_ring(image, (x, y, w, h), exclude)


# --- jitter "calibration" ---------------------------------------------------------------

def padded_rect(model: PartModel, shape: tuple[int, ...], margin: int = 10) -> Rect:
    ih, iw = shape[:2]
    wx0, wy0, wx1, wy1 = model.region.window
    (rx0, ry0, rx1, ry1), _ = ring_mask(shape, model.region.part.box)
    return (max(0, min(wx0, rx0) - margin), max(0, min(wy0, ry0) - margin),
            min(iw, max(wx1, rx1) + margin), min(ih, max(wy1, ry1) + margin))


def jitter_crop(crop: np.ndarray, rng: np.random.Generator, tol: int) -> np.ndarray:
    h, w = crop.shape[:2]
    dx, dy = rng.uniform(-1, 1, 2) * config.EXP_JITTER_SHIFT_FRAC * tol
    m = cv2.getRotationMatrix2D((w / 2, h / 2), rng.uniform(-1, 1) * config.EXP_JITTER_ROT_DEG, 1.0)
    m[:, 2] += (dx, dy)
    out = cv2.warpAffine(crop, m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    out *= rng.uniform(1 - config.EXP_JITTER_BRIGHTNESS, 1 + config.EXP_JITTER_BRIGHTNESS)
    out *= rng.uniform(1 - config.EXP_JITTER_TINT, 1 + config.EXP_JITTER_TINT, 3)
    s = rng.uniform(0, config.EXP_JITTER_BLUR_MAX)
    if s > 0.3:
        out = cv2.GaussianBlur(out, (0, 0), s)
    out += rng.normal(0, config.EXP_JITTER_NOISE, out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)


def calibrate(reference: np.ndarray, models: list[PartModel], excl: dict[str, list[Rect]],
              seed: int = 0) -> dict[str, dict]:
    """Per part and check: median and both spreads of the jitter scores."""
    canvas = reference.copy()
    cal: dict[str, dict] = {}
    for i, m in enumerate(models):
        rng = np.random.default_rng(seed + i)
        x0, y0, x1, y1 = padded_rect(m, reference.shape)
        scores = {c: [] for c in CHECKS}
        for _ in range(config.EXP_N_JITTER):
            canvas[y0:y1, x0:x1] = jitter_crop(reference[y0:y1, x0:x1], rng, m.region.tolerance_px)
            z, c = both_checks(m, canvas, excl[m.name])
            scores["zncc"].append(z)
            scores["core"].append(c)
        canvas[y0:y1, x0:x1] = reference[y0:y1, x0:x1]
        cal[m.name] = {}
        for check, vals in scores.items():
            v = np.array(vals)
            med = float(np.median(v))
            cal[m.name][check] = {"median": med, "min": float(v.min()), "a": med - float(v.min()),
                                  "b": 1.4826 * float(np.median(np.abs(v - med)))}
    return cal


def drop(score: float, c: dict, method: str) -> float:
    return (c["median"] - score) / max(c[method], config.EXP_SPREAD_FLOOR)


# --- test sets --------------------------------------------------------------------------

def set_name(fname: str, source: str, missing: bool) -> str:
    if missing:
        return source
    if source == "perturbed":
        return "control"
    if fname == LIGHTING:
        return "gemini_lighting"
    return f"present_in_{source}"


def load_sets(board: Path, images_dir: Path) -> list[tuple[str, Path, dict]]:
    images = [(f, board / f, lab) for f, lab in json.loads((board / "labels.json").read_text(encoding="utf-8")).items()]
    cm = images_dir / "labels_colour_matched.json"
    images += [(f, images_dir / f, lab) for f, lab in json.loads(cm.read_text(encoding="utf-8")).items()]
    return images


# --- reporting --------------------------------------------------------------------------

def md_table(header: list[str], rows: list[list]) -> str:
    def fmt(v):
        return f"{v:.2f}" if isinstance(v, float) else str(v)
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]
    return "\n".join(lines)


def kname(k: float) -> str:
    return f"{k:g}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", type=Path)
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "normalized_drop_v2")
    ap.add_argument("--images", type=Path, default=ROOT / "results" / "normalized_drop" / "images",
                    help="folder with the colour-matched images (make_colour_matched.py)")
    ap.add_argument("--methods", nargs="+", default=["a"], choices=list(METHOD_LABELS))
    ap.add_argument("--no-ring-exclude", action="store_true", help="run-1 behaviour: rings keep other boxes")
    args = ap.parse_args()
    methods = {m: METHOD_LABELS[m] for m in args.methods}
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)

    parts = load_parts(args.board / "parts_experiment.json")
    reference = load_image(args.board / parts.reference).image
    models = prepare_parts(reference, make_regions(parts))
    names = [m.name for m in models]
    boxes = {p.name: p.box for p in parts.parts}
    d = config.EXP_RING_EXCLUDE_DILATE_PX
    excl = {n: ([] if args.no_ring_exclude else [box_rect(b, d) for o, b in boxes.items() if o != n]) for n in names}

    # ring report (at the reference position)
    ring_rows, ring_warn = [], []
    for m in models:
        _, full = ring_mask(reference.shape, boxes[m.name])
        _, kept = ring_with_exclusion(reference.shape, boxes[m.name], excl[m.name])
        n_full, n_kept = int(full.sum()), int(kept.sum())
        frac = n_kept / max(1, n_full)
        flag = "⚠ below 30%" if frac < config.EXP_RING_MIN_KEEP else ""
        if flag:
            ring_warn.append(m.name)
        ring_rows.append([m.name, n_full, n_full - n_kept, f"{100 * frac:.0f}%", flag])

    cal = calibrate(reference, models, excl)

    # area each part's checks look at, for "neighbour-modified"
    looks_at = {m.name: [m.region.window, ring_mask(reference.shape, m.region.part.box)[0]] for m in models}

    rows: list[dict] = []
    for fname, path, lab in load_sets(args.board, args.images):
        test, _ = align(reference, load_image(path).image)
        for m in models:
            missing = m.name in lab["missing"]
            z, c = both_checks(m, test, excl[m.name])
            neighbours = [o for o in lab["missing"] if o != m.name and o in boxes
                          and any(overlaps(box_rect(boxes[o]), r) for r in looks_at[m.name])]
            row = {"image": fname, "set": set_name(fname, lab["source"], missing), "part": m.name,
                   "label": "M" if missing else "P", "zncc": z, "core": c,
                   "neighbour_modified": "+".join(neighbours) if not missing else ""}
            for meth in methods:
                row[f"zncc_drop_{meth}"] = drop(z, cal[m.name]["zncc"], meth)
                row[f"core_drop_{meth}"] = drop(c, cal[m.name]["core"], meth)
                for k in config.EXP_K_VALUES:
                    zt, ct = row[f"zncc_drop_{meth}"] > k, row[f"core_drop_{meth}"] > k
                    row[f"verdict_{meth}_k{kname(k)}"] = "MISSING" if (zt or ct) else "PRESENT"
                    row[f"trigger_{meth}_k{kname(k)}"] = "both" if zt and ct else "zncc" if zt else "core" if ct else ""
            rows.append(row)

    with (out / "scores.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})

    present_sets = sorted({r["set"] for r in rows if r["label"] == "P"})
    md: list[str] = [f"# Normalized drop, no decider: board #1 ({out.name})", "",
                     f"- jitter copies per part: {config.EXP_N_JITTER}",
                     f"- spread: {', '.join(f'{k} = {v}' for k, v in methods.items())}; floor {config.EXP_SPREAD_FLOOR}",
                     f"- k: {', '.join(kname(k) for k in config.EXP_K_VALUES)}",
                     "- ring fix: " + ("off" if args.no_ring_exclude else
                                       f"other boxes grown by {d} px are cut out of each ring"),
                     f"- colour-matched images: {args.images.relative_to(ROOT) if args.images.is_relative_to(ROOT) else args.images}",
                     ""]

    md += ["## Ring pixels per part (at the reference position)", "",
           md_table(["part", "ring px", "removed", "kept", ""], ring_rows), "",
           f"Rings below {int(config.EXP_RING_MIN_KEEP * 100)}% kept: {', '.join(ring_warn) if ring_warn else 'none'}", ""]

    md += ["## Jitter calibration and floor hits", "",
           f"Floor = {config.EXP_SPREAD_FLOOR}; ✔ = spread below the floor, so the floor is used.", ""]
    hdr = ["part", "zncc median"] + [f"zncc spread {m}" for m in methods] + [f"zncc floor {m}" for m in methods] \
        + ["core median"] + [f"core spread {m}" for m in methods] + [f"core floor {m}" for m in methods]
    trs = []
    for n in names:
        row = [n, cal[n]["zncc"]["median"]]
        row += [cal[n]["zncc"][m] for m in methods] + ["✔" if cal[n]["zncc"][m] < config.EXP_SPREAD_FLOOR else "" for m in methods]
        row += [cal[n]["core"]["median"]]
        row += [cal[n]["core"][m] for m in methods] + ["✔" if cal[n]["core"][m] < config.EXP_SPREAD_FLOOR else "" for m in methods]
        trs.append(row)
    md += [md_table(hdr, trs), ""]
    for meth, label in methods.items():
        hits = [f"{n} ({c})" for n in names for c in CHECKS if cal[n][c][meth] < config.EXP_SPREAD_FLOOR]
        md.append(f"- Spread {meth} ({label}): {len(hits)} of {len(names) * 2} part-checks hit the floor"
                  + (f": {', '.join(hits)}" if hits else ""))
    md.append("")

    def dval(r, check, meth):
        return max(r[f"zncc_drop_{meth}"], r[f"core_drop_{meth}"]) if check == "max" else r[f"{check}_drop_{meth}"]

    md += ["## Separation per part", "",
           "Worst present = largest drop over all present rows (k must be above it). "
           "Missing columns = smallest drop in that missing set (k must be below it). "
           "max = max(zncc drop, core drop), the quantity the rule thresholds.", ""]
    for meth, label in methods.items():
        md += [f"### Spread {meth}: {label}", ""]
        for check in ("zncc", "core", "max"):
            trs = []
            for n in names:
                cells = [n, max(dval(r, check, meth) for r in rows if r["part"] == n and r["label"] == "P")]
                for s in MISSING_SETS:
                    ms = [dval(r, check, meth) for r in rows if r["part"] == n and r["set"] == s]
                    cells.append(min(ms) if ms else "-")
                trs.append(cells)
            md += [f"**{check}**", "", md_table(["part", "worst present"] + [f"min {s}" for s in MISSING_SETS], trs), ""]

    md += ["## Worst present drop with and without neighbour-modified images", "",
           "Neighbour-modified = a present row where one of the image's missing parts overlaps this part's "
           "search window or its original (uncut) ring.", ""]
    for meth, label in methods.items():
        trs = []
        for n in names:
            pr = [r for r in rows if r["part"] == n and r["label"] == "P"]
            clean = [r for r in pr if not r["neighbour_modified"]]
            cells: list = [n, len(pr) - len(clean)]
            for check in ("zncc", "core", "max"):
                worst_all = max(pr, key=lambda r: dval(r, check, meth))
                cells += [dval(worst_all, check, meth),
                          max(dval(r, check, meth) for r in clean) if clean else "-"]
            worst = max(pr, key=lambda r: dval(r, "max", meth))
            cells.append(f"{worst['image']}" + (f" (neighbour {worst['neighbour_modified']})" if worst["neighbour_modified"] else ""))
            trs.append(cells)
        md += [f"### Spread {meth}: {label}", "",
               md_table(["part", "# nbr rows", "zncc all", "zncc w/o nbr", "core all", "core w/o nbr",
                         "max all", "max w/o nbr", "worst (max) row"], trs), ""]
    nbr = sorted({(r["part"], r["image"], r["neighbour_modified"]) for r in rows if r["neighbour_modified"]})
    md += ["Neighbour-modified present rows:", ""] + [f"- {p} in {i} (missing neighbour: {n})" for p, i, n in nbr] + [""]

    md += ["## Verdicts per k", "",
           "False alarms = present rows called MISSING; misses = missing rows called PRESENT. "
           "Trigger shares are over all MISSING verdicts.", ""]
    for meth, label in methods.items():
        trs = []
        for k in config.EXP_K_VALUES:
            kk = kname(k)
            cells = [kk]
            for s in present_sets:
                sel = [r for r in rows if r["set"] == s]
                cells.append(f"{sum(r[f'verdict_{meth}_k{kk}'] == 'MISSING' for r in sel)}/{len(sel)}")
            for s in MISSING_SETS:
                sel = [r for r in rows if r["set"] == s]
                cells.append(f"{sum(r[f'verdict_{meth}_k{kk}'] == 'PRESENT' for r in sel)}/{len(sel)}")
            flags = [r[f"trigger_{meth}_k{kk}"] for r in rows if r[f"verdict_{meth}_k{kk}"] == "MISSING"]
            nf = max(1, len(flags))
            cells += [f"{100 * flags.count('core') / nf:.0f}%", f"{100 * flags.count('zncc') / nf:.0f}%",
                      f"{100 * flags.count('both') / nf:.0f}%"]
            trs.append(cells)
        header = (["k"] + [f"FA {s}" for s in present_sets] + [f"miss {s}" for s in MISSING_SETS]
                  + ["core only", "zncc only", "both"])
        md += [f"### Spread {meth}: {label}", "", md_table(header, trs), ""]
        md += ["Wrong verdicts per k:", ""]
        for k in config.EXP_K_VALUES:
            kk = kname(k)
            errs = [r for r in rows if (r[f"verdict_{meth}_k{kk}"] == "MISSING") != (r["label"] == "M")]
            md.append(f"- k={kk}: " + ("; ".join(
                f"{r['part']} in {r['image']} [{'FA' if r['label'] == 'P' else 'miss'}] "
                f"zncc {r[f'zncc_drop_{meth}']:.1f} / core {r[f'core_drop_{meth}']:.1f}"
                + (f" (nbr {r['neighbour_modified']})" if r["neighbour_modified"] else "")
                for r in errs) or "none"))
        md.append("")

    md += ["## Blind spots", "",
           "A missing row where neither check's drop exceeds that check's worst present drop for the part: "
           "no k separates it.", ""]
    for meth, label in methods.items():
        worst = {(n, c): max(r[f"{c}_drop_{meth}"] for r in rows if r["part"] == n and r["label"] == "P")
                 for n in names for c in CHECKS}
        blind = [r for r in rows if r["label"] == "M"
                 and all(r[f"{c}_drop_{meth}"] <= worst[(r["part"], c)] for c in CHECKS)]
        md.append(f"- Spread {meth} ({label}): " + (", ".join(f"{r['part']} in {r['image']} ({r['set']})" for r in blind)
                                                     if blind else "none"))
    md.append("")

    ex_dir = out / "examples"
    ex_dir.mkdir(exist_ok=True)
    md += ["## Example crops (left: reference, right: test)", ""]
    for name in ("same_colour_with_pads_UP", "flat_same_colour_D3", "same_colour_with_pads_C7", "flat_same_colour_R4"):
        src = args.images / "crops" / f"{name}.png"
        if src.exists():
            shutil.copy(src, ex_dir / f"{name}.png")
            md += [f"![{name}](examples/{name}.png)", ""]

    md += ["## Notes", "",
           "- Passive boxes (C5_top, C7, R1, R3_b, R4) are in data/dev/test_board_1/parts_experiment.json; "
           "the silkscreen repeats R3/C5/R12/R13, so the names are made unique.",
           "- Passives have no transplant or Gemini missing cases; their only missing evidence is the two colour-matched sets.",
           "- Pad detection (same_colour_with_pads) is approximate: 59 of UP's 64 pins found; most of UP's bottom row "
           "is missed (darker in the reference); white silkscreen inside a box can count as a pad.",
           "- Present rows include present parts inside missing/transplant/colour-matched images (set present_in_<source>).",
           "- The core-vs-ring check uses no colour correction (the old histogram gains are parked in cv/parked/).", ""]
    (out / "summary.md").write_text("\n".join(md), encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
