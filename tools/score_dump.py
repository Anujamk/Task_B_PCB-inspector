"""Print per-part ZNCC + histogram scores for every labelled test photo of a dev board.

    python tools/score_dump.py data/dev/test_board_1 [--timing] [--csv out.csv]

Evidence for CP2: do present and missing parts separate, and is the histogram
needed? ``--timing`` adds the ZNCC time per photo for several target short
sides (evidence for TARGET_SHORT_SIDE, AI_COLLAB decision 7).
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a plain script

from cv.align import align  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import Part, PartsFile, crop_window, load_parts, make_regions  # noqa: E402
from cv.score import prepare_parts, score_image, zncc_match  # noqa: E402

TIMING_TARGETS: list[int | None] = [32, 48, 64, 96, None]  # None = full resolution
TIMING_RUNS = 100


def score_board(board: Path) -> tuple[list[dict], list]:
    parts = load_parts(board / "parts.json")
    labels = json.loads((board / "labels.json").read_text(encoding="utf-8"))
    reference = load_image(board / parts.reference).image
    models = prepare_parts(reference, make_regions(parts))

    rows: list[dict] = []
    for fname, label in labels.items():
        aligned, info = align(reference, load_image(board / fname).image)
        if aligned is None:
            print(f"{fname}: alignment failed ({info.message})")
            continue
        for sc in score_image(models, aligned):
            rows.append({
                "image": fname,
                "source": label["source"],
                "part": sc.name,
                "label": "M" if sc.name in label["missing"] else "P",
                "zncc": sc.zncc,
                "hist": sc.hist,
                "dx": sc.shift[0],
                "dy": sc.shift[1],
                "at_edge": sc.at_edge,
            })
    return rows, models


def print_per_image(rows: list[dict]) -> None:
    print("\n== Per image ==")
    current = None
    for r in rows:
        if r["image"] != current:
            current = r["image"]
            print(f"\n{current}  [{r['source']}]")
            print(f"  {'part':<5} {'lbl':<3} {'zncc':>6} {'hist':>6} {'dx':>6} {'dy':>6}  edge")
        edge = "EDGE" if r["at_edge"] else ""
        print(f"  {r['part']:<5} {r['label']:<3} {r['zncc']:6.3f} {r['hist']:6.3f} {r['dx']:6.1f} {r['dy']:6.1f}  {edge}")


def _fmt(v: float | None) -> str:
    return "   -  " if v is None else f"{v:6.3f}"


def print_summary(rows: list[dict], models: list) -> None:
    print("\n== Separation per part (all sources) ==")
    print("  ZNCC: min over present vs max over missing (gap > 0 = a single cut-off separates them)")
    print("  hist: max over present vs min over missing")
    print(f"  {'part':<5} {'nP':>3} {'nM':>3} {'minP':>6} {'maxM':>6} {'gap':>6}   "
          f"{'hP max':>6} {'hM min':>6}   {'ring':>5} distinct")
    for m in models:
        pr = [r for r in rows if r["part"] == m.name and r["label"] == "P"]
        mi = [r for r in rows if r["part"] == m.name and r["label"] == "M"]
        min_p = min((r["zncc"] for r in pr), default=None)
        max_m = max((r["zncc"] for r in mi), default=None)
        gap = None if min_p is None or max_m is None else min_p - max_m
        hp = max((r["hist"] for r in pr), default=None)
        hm = min((r["hist"] for r in mi), default=None)
        print(f"  {m.name:<5} {len(pr):>3} {len(mi):>3} {_fmt(min_p)} {_fmt(max_m)} {_fmt(gap)}   "
              f"{_fmt(hp)} {_fmt(hm)}   {m.ring_distance:5.2f} {'yes' if m.colour_distinct else 'no'}")

    print("\n== ZNCC by source: min present / max missing ==")
    sources = sorted({r["source"] for r in rows})
    print(f"  {'part':<5} " + " ".join(f"{s:>17}" for s in sources))
    for m in models:
        cells = []
        for s in sources:
            sub = [r for r in rows if r["part"] == m.name and r["source"] == s]
            p = min((r["zncc"] for r in sub if r["label"] == "P"), default=None)
            q = max((r["zncc"] for r in sub if r["label"] == "M"), default=None)
            cells.append(f"{_fmt(p).strip():>8} / {_fmt(q).strip():<6}")
        print(f"  {m.name:<5} " + " ".join(cells))

    edges = [r for r in rows if r["at_edge"]]
    print(f"\n  matches at the search-window edge: {len(edges)}"
          + "".join(f"\n    {r['image']} {r['part']} ({r['label']})" for r in edges))


# --- Timing -------------------------------------------------------------------------

def scaled_board(reference: np.ndarray, test: np.ndarray, parts: PartsFile, long_side: int):
    """Reference, test and parts resized so the long side is ``long_side``."""
    h, w = reference.shape[:2]
    f = long_side / max(w, h)
    size = (round(w * f), round(h * f))
    interp = cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA
    ref = cv2.resize(reference, size, interpolation=interp)
    tst = cv2.resize(test, size, interpolation=interp)
    scaled = tuple(
        Part(p.name, tuple(int(round(v * f)) for v in p.box))  # type: ignore[arg-type]
        for p in parts.parts
    )
    return ref, tst, PartsFile(parts.reference, size, scaled)


def time_zncc(reference: np.ndarray, test: np.ndarray, parts: PartsFile, target: int | None) -> float:
    """Median ms per photo for crop + scale + gray + matchTemplate over all parts."""
    models = prepare_parts(reference, make_regions(parts, target or 10**9))
    times = []
    for _ in range(TIMING_RUNS):
        t0 = time.perf_counter()
        for m in models:
            zncc_match(m, cv2.cvtColor(crop_window(test, m.region), cv2.COLOR_BGR2GRAY))
        times.append((time.perf_counter() - t0) * 1000)
    return statistics.median(times)


def print_timing(board: Path) -> None:
    parts = load_parts(board / "parts.json")
    reference = load_image(board / parts.reference).image
    labels = json.loads((board / "labels.json").read_text(encoding="utf-8"))
    test_name = next(n for n, lab in labels.items() if not lab["missing"])
    test, _ = align(reference, load_image(board / test_name).image)

    dev_side = max(reference.shape[:2])
    sizes = [dev_side, 4000]
    boards = {s: scaled_board(reference, test, parts, s) for s in sizes}
    print(f"\n== ZNCC time per photo, all {len(parts.parts)} parts "
          f"(median of {TIMING_RUNS} runs, {cv2.getNumThreads()} threads; test image {test_name}) ==")
    print(f"  {'target':<9} " + " ".join(f"{'%dx%d' % boards[s][2].image_size:>12}" for s in sizes))
    for target in TIMING_TARGETS:
        cells = [f"{time_zncc(*boards[s], target):9.1f} ms" for s in sizes]
        print(f"  {str(target or 'full-res'):<9} " + " ".join(cells))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("board", type=Path, help="folder with parts.json, labels.json and the images")
    ap.add_argument("--timing", action="store_true", help="also time ZNCC for several target short sides")
    ap.add_argument("--csv", type=Path, help="write the per-part rows to this CSV file")
    args = ap.parse_args()

    rows, models = score_board(args.board)
    print_per_image(rows)
    print_summary(rows, models)
    if args.csv:
        with args.csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\n  wrote {len(rows)} rows to {args.csv}")
    if args.timing:
        print_timing(args.board)


if __name__ == "__main__":
    main()
