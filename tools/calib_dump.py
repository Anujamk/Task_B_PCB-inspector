"""Calibrate a dev board with cv/calibrate.py and show how well the drops separate (CP3).

    python tools/calib_dump.py data/dev/test_board_1
    python tools/calib_dump.py data/dev/test_board_1 --parts parts_experiment.json --timing

1. Calibration per part: median and spread of each check, floor hits, ring kept,
   flags and warnings.
2. Every labelled photo (labels.json, plus the colour-matched sets from
   tools/make_colour_matched.py when present) scored with the production code:
   per part, worst present drop vs smallest missing drop per set, for ZNCC, core
   and max(both). k must sit above the first and below the second.
3. Verdicts per k: false alarms per present set, misses per missing set, which
   check triggered, and the wrong rows.
4. --timing: calibration time per board at dev size and 12 MP.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a plain script

from cv import config  # noqa: E402
from cv.align import align  # noqa: E402
from cv.calibrate import calibrate, drop  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import load_parts, make_regions  # noqa: E402
from cv.score import prepare_parts, ring_mask, score_part  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LIGHTING = "missing_UP_Y1_D3_lighting_changes.webp"
MISSING_SETS = ("transplant", "gemini", "flat_same_colour", "same_colour_with_pads")
DEFAULT_K = [2.0, 2.2, 2.4, 2.6, 2.8, 3.0]


def table(header: list[str], rows: list[list]) -> str:
    def fmt(v):
        return f"{v:.2f}" if isinstance(v, float) else str(v)
    cells = [header] + [[fmt(v) for v in r] for r in rows]
    widths = [max(len(c[i]) for c in cells) for i in range(len(header))]
    lines = ["  " + "  ".join(c.rjust(w) if i else c.ljust(w) for i, (c, w) in enumerate(zip(row, widths)))
             for row in cells]
    lines.insert(1, "  " + "  ".join("-" * w for w in widths))
    return "\n".join(lines)


def set_name(fname: str, source: str, missing: bool) -> str:
    if missing:
        return source
    if source == "perturbed":
        return "control"
    if fname == LIGHTING:
        return "gemini_lighting"
    return f"present_in_{source}"


def overlaps(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", type=Path)
    ap.add_argument("--parts", default="parts.json", help="parts file inside the board folder")
    ap.add_argument("--images", type=Path, default=ROOT / "results" / "normalized_drop" / "images",
                    help="colour-matched images folder (skipped if missing)")
    ap.add_argument("--k", type=float, nargs="+", default=DEFAULT_K)
    ap.add_argument("--timing", action="store_true")
    ap.add_argument("--csv", type=Path)
    args = ap.parse_args()

    parts = load_parts(args.board / args.parts)
    reference = load_image(args.board / parts.reference).image
    t0 = time.perf_counter()
    cal = calibrate(reference, parts)
    t_cal = time.perf_counter() - t0
    models = prepare_parts(reference, make_regions(parts))
    names = [m.name for m in models]

    # 1. calibration
    print(f"== Calibration ({args.parts}, {config.N_JITTER} copies per part, {t_cal:.1f} s) ==")
    print(f"   spread = median - min; '*' = below SPREAD_FLOOR {config.SPREAD_FLOOR}, floor used\n")
    rows = []
    for n in names:
        p = cal.parts[n]
        f = lambda s: f"{s.spread:.3f}" + ("*" if s.spread < config.SPREAD_FLOOR else "")  # noqa: E731
        rows.append([n, p.zncc.median, f(p.zncc), p.core.median, f(p.core), f"{100 * p.ring_kept:.0f}%",
                     "yes" if p.too_small else "", "yes" if p.reliable else "NO", "; ".join(p.warnings)])
    print(table(["part", "zncc med", "zncc spread", "core med", "core spread", "ring kept", "too small",
                 "reliable", "warnings"], rows))

    # 2. score every labelled photo
    all_boxes = {p.name: p.box for p in parts.parts}
    exp = args.board / "parts_experiment.json"
    if exp.exists():  # boxes of parts edited in the colour-matched images, for "neighbour-modified"
        all_boxes = {**{p.name: p.box for p in load_parts(exp).parts}, **all_boxes}
    looks_at = {m.name: [m.region.window, ring_mask(reference.shape, m.region.part.box)[0]] for m in models}

    images = [(f, args.board / f, lab) for f, lab in json.loads((args.board / "labels.json").read_text(encoding="utf-8")).items()]
    cm = args.images / "labels_colour_matched.json"
    if cm.exists():
        images += [(f, args.images / f, lab) for f, lab in json.loads(cm.read_text(encoding="utf-8")).items()]

    data = []
    for fname, path, lab in images:
        test, _ = align(reference, load_image(path).image)
        for m in models:
            missing = m.name in lab["missing"]
            sc = score_part(m, test)
            nbr = [o for o in lab["missing"] if o != m.name and o in all_boxes and any(
                overlaps((all_boxes[o][0], all_boxes[o][1], all_boxes[o][0] + all_boxes[o][2],
                          all_boxes[o][1] + all_boxes[o][3]), r) for r in looks_at[m.name])]
            data.append({"image": fname, "set": set_name(fname, lab["source"], missing), "part": m.name,
                         "label": "M" if missing else "P", "zncc": sc.zncc, "core": sc.core,
                         "zncc_drop": drop(sc.zncc, cal.parts[m.name].zncc),
                         "core_drop": drop(sc.core, cal.parts[m.name].core),
                         "neighbour_modified": "+".join(nbr) if not missing else ""})
    for r in data:
        r["max_drop"] = max(r["zncc_drop"], r["core_drop"])

    present_sets = sorted({r["set"] for r in data if r["label"] == "P"})
    n_p = sum(r["label"] == "P" for r in data)
    print(f"\n== Separation per part ({len(images)} photos, {n_p} present / {len(data) - n_p} missing rows) ==")
    print("   worst present = largest drop on a present row (k must be above it);")
    print("   'w/o nbr' = without rows where a missing neighbour overlaps the part's window or ring;")
    print("   other columns = smallest drop in that missing set (k must be below it)")
    for check in ("max", "zncc", "core"):
        key = f"{check}_drop"
        rows = []
        for n in names:
            pr = [r for r in data if r["part"] == n and r["label"] == "P"]
            clean = [r[key] for r in pr if not r["neighbour_modified"]]
            row = [n, max(r[key] for r in pr), max(clean) if clean else "-"]
            for s in MISSING_SETS:
                ms = [r[key] for r in data if r["part"] == n and r["set"] == s]
                row.append(min(ms) if ms else "-")
            rows.append(row)
        print(f"\n  [{check}]")
        print(table(["part", "worst present", "w/o nbr"] + [f"min {s}" for s in MISSING_SETS], rows))

    # 3. verdicts per k
    print("\n== Verdicts per k (FA = present called MISSING, miss = missing called PRESENT) ==\n")
    rows = []
    for k in args.k:
        row = [f"{k:g}"]
        for s in present_sets:
            sel = [r for r in data if r["set"] == s]
            row.append(f"{sum(r['max_drop'] > k for r in sel)}/{len(sel)}")
        for s in MISSING_SETS:
            sel = [r for r in data if r["set"] == s]
            row.append(f"{sum(r['max_drop'] <= k for r in sel)}/{len(sel)}" if sel else "-")
        flags = [("both" if r["zncc_drop"] > k and r["core_drop"] > k else "zncc" if r["zncc_drop"] > k else "core")
                 for r in data if r["max_drop"] > k]
        nf = max(1, len(flags))
        row += [f"{100 * flags.count(t) / nf:.0f}%" for t in ("core", "zncc", "both")]
        rows.append(row)
    print(table(["k"] + [f"FA {s}" for s in present_sets] + [f"miss {s}" for s in MISSING_SETS]
                + ["core only", "zncc only", "both"], rows))
    print()
    for k in args.k:
        errs = [r for r in data if (r["max_drop"] > k) != (r["label"] == "M")]
        print(f"  k={k:g}: " + ("; ".join(
            f"{r['part']} in {r['image']} [{'FA' if r['label'] == 'P' else 'miss'}] "
            f"zncc {r['zncc_drop']:.1f} / core {r['core_drop']:.1f}" for r in errs) or "no errors"))

    worst = {(n, c): max(r[f"{c}_drop"] for r in data if r["part"] == n and r["label"] == "P")
             for n in names for c in ("zncc", "core")}
    blind = [r for r in data if r["label"] == "M" and all(r[f"{c}_drop"] <= worst[(r["part"], c)] for c in ("zncc", "core"))]
    print("\n  blind spots (no k separates them): " + (", ".join(f"{r['part']} in {r['image']}" for r in blind) or "none"))

    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in data)
        print(f"\n  wrote {len(data)} rows to {args.csv}")

    # 4. timing
    if args.timing:
        from score_dump import scaled_board  # same 12 MP upscaling as the ZNCC timing
        print("\n== Calibration time per board ==")
        for side in (max(reference.shape[:2]), 4000):
            ref_s, _, parts_s = scaled_board(reference, reference, parts, side)
            t0 = time.perf_counter()
            calibrate(ref_s, parts_s)
            print(f"  {parts_s.image_size[0]}x{parts_s.image_size[1]}: {time.perf_counter() - t0:.1f} s "
                  f"({len(parts_s.parts)} parts x {config.N_JITTER} copies)")


if __name__ == "__main__":
    main()
