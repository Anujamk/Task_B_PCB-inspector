"""Spread experiment (CP3): which "present spread" makes k most stable across calibration seeds?

    python tools/spread_experiment.py data/dev/test_board_1
    python tools/spread_experiment.py data/dev/test_board_1 --copies 50

EXPERIMENT ONLY: reads the production calibration's raw jitter scores
(cv/calibrate.jitter_scores); changes nothing in the app.

For every spread method, copy count and seed:
- each part's median and spread per check from its jittered copies,
- drop = (median - score) / max(spread, SPREAD_FLOOR), max over the two checks,
- the zero-error k range: every present row has drop <= k and every missing row
  drop > k, on the grid EXP_K_GRID, plus the continuous range and which
  part/photo sets each end.
Summary per method: intersection of the ranges across seeds, width ratio
(upper / lower), and per part the std (and CV = std / mean) across seeds of its spread.

Spreads: (a) median - min, (b) 1.4826 x MAD, (c) std, (d) median - 10th percentile.
Test photos are scored once (scoring does not depend on the seed).
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a plain script

from calib_dump import set_name  # noqa: E402  (same set names as the calibration table)
from cv import config  # noqa: E402
from cv.align import align  # noqa: E402
from cv.calibrate import jitter_scores  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import load_parts, make_regions  # noqa: E402
from cv.score import prepare_parts, score_part  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CHECKS = ("zncc", "core")


def spread_min(v: np.ndarray) -> float:
    return float(np.median(v) - v.min())


def spread_mad(v: np.ndarray) -> float:
    return float(1.4826 * np.median(np.abs(v - np.median(v))))


def spread_std(v: np.ndarray) -> float:
    return float(np.std(v, ddof=1))


def spread_p10(v: np.ndarray) -> float:
    return float(np.median(v) - np.percentile(v, 10))


SPREADS = {"a median-min": spread_min, "b 1.4826*MAD": spread_mad, "c std": spread_std, "d median-p10": spread_p10}


def k_grid() -> np.ndarray:
    first, last, step = config.EXP_K_GRID
    return np.round(np.arange(first, last + step / 2, step), 6)


def score_photos(board: Path, images_dir: Path, reference: np.ndarray, models) -> list[dict]:
    """Every labelled photo x part, scored once with the production code."""
    images = [(f, board / f, lab) for f, lab in json.loads((board / "labels.json").read_text(encoding="utf-8")).items()]
    cm = images_dir / "labels_colour_matched.json"
    if cm.exists():
        images += [(f, images_dir / f, lab) for f, lab in json.loads(cm.read_text(encoding="utf-8")).items()]
    rows = []
    for fname, path, lab in images:
        test, _ = align(reference, load_image(path).image)
        for m in models:
            missing = m.name in lab["missing"]
            sc = score_part(m, test)
            rows.append({"image": fname, "set": set_name(fname, lab["source"], missing), "part": m.name,
                         "missing": missing, "zncc": sc.zncc, "core": sc.core})
    return rows


def k_range(rows: list[dict], cal: dict) -> dict:
    """Zero-error k range (grid and continuous) and the rows that set each end."""
    def drop(r):
        return max((cal[r["part"]][c][0] - r[c]) / max(cal[r["part"]][c][1], config.SPREAD_FLOOR) for c in CHECKS)
    pres = max(((drop(r), r) for r in rows if not r["missing"]), key=lambda t: t[0])
    miss = min(((drop(r), r) for r in rows if r["missing"]), key=lambda t: t[0])
    ok = [k for k in k_grid() if pres[0] <= k < miss[0]]
    return {"lo_cont": pres[0], "hi_cont": miss[0],
            "lo": ok[0] if ok else None, "hi": ok[-1] if ok else None,
            "lo_by": f"{pres[1]['part']} in {pres[1]['image']} ({pres[1]['set']})",
            "hi_by": f"{miss[1]['part']} in {miss[1]['image']} ({miss[1]['set']})"}


def fmt_range(lo, hi) -> str:
    return f"{lo:.1f}-{hi:.1f}" if lo is not None else "none"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", type=Path)
    ap.add_argument("--parts", default="parts_experiment.json")
    ap.add_argument("--images", type=Path, default=ROOT / "results" / "normalized_drop" / "images")
    ap.add_argument("--copies", type=int, nargs="+", default=list(config.EXP_SPREAD_COPIES))
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "spread_experiment")
    args = ap.parse_args()

    parts = load_parts(args.board / args.parts)
    reference = load_image(args.board / parts.reference).image
    models = prepare_parts(reference, make_regions(parts))
    names = [m.name for m in models]
    rows = score_photos(args.board, args.images, reference, models)
    n_p = sum(not r["missing"] for r in rows)
    seeds = range(config.EXP_SPREAD_SEEDS)

    md = [f"# Spread experiment ({args.parts}, {len(rows) // len(names)} photos, {n_p} present / "
          f"{len(rows) - n_p} missing rows)", "",
          f"Scaled-crop calibration, ring exclusion on, seeds {seeds.start}-{seeds.stop - 1}, "
          f"floor {config.SPREAD_FLOOR}, k grid {config.EXP_K_GRID[0]}-{config.EXP_K_GRID[1]} step {config.EXP_K_GRID[2]}. "
          "Zero-error: every present drop <= k < every missing drop. "
          "'cont' = the continuous range (largest present drop, smallest missing drop).", ""]
    csv_rows, part_rows = [], []
    for n in args.copies:
        t0 = time.perf_counter()
        raw = {seed: {m.name: jitter_scores(reference, m, seed, n) for m in models} for seed in seeds}
        t_cal = time.perf_counter() - t0
        md += [f"## {n} copies per part ({t_cal / len(seeds):.1f} s per calibration of {len(names)} parts)", ""]
        summary = []
        for sname, fn in SPREADS.items():
            per_seed, spreads = [], {(p, c): [] for p in names for c in CHECKS}
            for seed in seeds:
                cal = {}
                for p in names:
                    z, c = raw[seed][p]
                    cal[p] = {"zncc": (float(np.median(z)), fn(z)), "core": (float(np.median(c)), fn(c))}
                    for chk in CHECKS:
                        spreads[(p, chk)].append(cal[p][chk][1])
                r = k_range(rows, cal)
                per_seed.append(r)
                csv_rows.append({"copies": n, "spread": sname, "seed": seed, **{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()}})
            md += [f"### ({sname}), {n} copies", "",
                   "| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |",
                   "|---|---|---|---|---|---|"]
            for seed, r in zip(seeds, per_seed):
                ratio = f"{r['hi'] / r['lo']:.2f}" if r["lo"] else "-"
                md.append(f"| {seed} | {fmt_range(r['lo'], r['hi'])} | {r['lo_cont']:.2f}-{r['hi_cont']:.2f} | "
                          f"{r['lo_by']} | {r['hi_by']} | {ratio} |")
            los = [r["lo"] for r in per_seed]
            his = [r["hi"] for r in per_seed]
            if all(v is not None for v in los) and max(los) <= min(his):
                inter = (max(los), min(his))
            else:
                inter = (None, None)
            n_none = sum(v is None for v in los)
            summary.append((sname, inter, n_none, min(r["lo_cont"] for r in per_seed), max(r["lo_cont"] for r in per_seed),
                            min(r["hi_cont"] for r in per_seed), max(r["hi_cont"] for r in per_seed)))
            md.append("")
            for p in names:
                for chk in CHECKS:
                    v = np.array(spreads[(p, chk)])
                    part_rows.append({"copies": n, "spread": sname, "part": p, "check": chk, "mean": v.mean(),
                                      "std": v.std(ddof=1), "cv": v.std(ddof=1) / v.mean() if v.mean() > 0 else float("nan"),
                                      "floor_hits": int((v < config.SPREAD_FLOOR).sum())})

        md += [f"### Summary, {n} copies", "",
               "| spread | intersection over 8 seeds (grid) | width ratio | seeds with no zero-error k | largest present drop (min-max over seeds) | smallest missing drop (min-max over seeds) |",
               "|---|---|---|---|---|---|"]
        for sname, (lo, hi), n_none, plo, phi, mlo, mhi in summary:
            ratio = f"{hi / lo:.2f}" if lo else "-"
            md.append(f"| {sname} | {fmt_range(lo, hi)} | {ratio} | {n_none} | {plo:.2f}-{phi:.2f} | {mlo:.2f}-{mhi:.2f} |")
        md += ["", f"### Std across seeds of each part's spread, {n} copies (CV = std / mean, comparable across methods; "
               f"'f' = seeds below the floor)", ""]
        hdr = "| part | check | " + " | ".join(f"{s} std (CV)" for s in SPREADS) + " |"
        md += [hdr, "|---|---|" + "---|" * len(SPREADS)]
        for p in names:
            for chk in CHECKS:
                cells = []
                for s in SPREADS:
                    r = next(x for x in part_rows if x["copies"] == n and x["spread"] == s and x["part"] == p and x["check"] == chk)
                    cells.append(f"{r['std']:.4f} ({r['cv']:.2f})" + (f" f{r['floor_hits']}" if r["floor_hits"] else ""))
                md.append(f"| {p} | {chk} | " + " | ".join(cells) + " |")
        md.append("")

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for fname, data in (("ranges.csv", csv_rows), ("part_spreads.csv", part_rows)):
        with (args.out / fname).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()} for r in data)
    print("\n".join(md))
    print(f"wrote {args.out / 'summary.md'}, ranges.csv, part_spreads.csv")


if __name__ == "__main__":
    main()
