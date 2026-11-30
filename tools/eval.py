"""Evaluate the production pipeline on every labelled dev photo (CP4 and step 5.2 evidence).

    python tools/eval.py                                   # every board in data/dev/, both part files
    python tools/eval.py --board data/dev/test_board_1 --parts parts.json
    python tools/eval.py --timing                          # also time calibration + inspection at 12 MP
    python tools/eval.py --no-moves                        # skip the synthetic camera-moved group

Per board and part file: calibrate (cv/calibrate.py) -> inspect with cv/inspect.py
  - every photo in labels.json (the headline group),
  - the colour-matched fakes from tools/make_colour_matched.py (separate group),
  - every dev photo under synthetic camera moves (separate group), with the app's
    feature-based alignment and again with resize-only, to show what alignment buys.

Reports: calibration, accuracy with MISSING as the positive class (overall, per
part, per set), photos fully correct, false-alarm rate on complete boards,
separation margins to k per part, photo verdicts/caveats, camera moves, the
zero-error k range with leave-one-part-out, a spread-floor sweep, timing.
Writes results/eval/<board>/<parts file>/rows.csv and summary.md, plus a headline
table over every run in results/eval/summary.md.

Only one board exists, so the roadmap's leave-one-board-out cannot run. Leave-one-
part-out asks the same question on a smaller scale: does a k chosen without a part
still work on that part?
"""

from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a plain script

from cv import config  # noqa: E402
from cv.align import Aligner  # noqa: E402
from cv.calibrate import Calibration, calibrate  # noqa: E402
from cv.inspect import HIGH, MISSING, Inspector, PhotoResult  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import PartsFile, load_parts  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PARTS = ("parts.json", "parts_experiment.json")
DEFAULT_EXTRA = ROOT / "results" / "normalized_drop" / "images"
DEV, CM, MOVED = "dev", "colour-matched", "camera-moved"
STILL = (DEV, CM)  # photos taken from the reference position

# Synthetic camera moves (same set as the step 5.1 comparison): shift, small and large
# rotation with zoom, zoom out, and a perspective tilt. Parameters as in camera_move().
CAMERA_MOVES: dict[str, dict] = {
    "shift 25,15 px": dict(dx=25, dy=15),
    "rotate 3 deg": dict(ang=3),
    "rotate 8 deg, zoom 0.85": dict(ang=8, zoom=0.85),
    "zoom 0.8": dict(zoom=0.8),
    "tilt 0.12, zoom 0.9": dict(tilt=0.12, zoom=0.9),
}
# Spread floors to sweep. 1e-6 stands for "no floor" (avoids dividing by a zero std).
FLOORS = (1e-6, 0.005, 0.01, 0.02, 0.03)

# A photo to run: (name, path, label entry, group, camera-move key or "").
Photo = tuple[str, Path, dict, str, str]


# --- Metrics (pure, tested in tests/test_eval.py) ------------------------------------------

def metrics(rows: list[dict]) -> dict:
    """Confusion counts with MISSING as the positive class, plus precision and recall.

    ``rows`` need ``label`` and ``verdict`` (each "MISSING" or "PRESENT").
    Precision/recall are None when undefined (nothing flagged / nothing missing).
    """
    tp = sum(r["label"] == MISSING and r["verdict"] == MISSING for r in rows)
    fp = sum(r["label"] != MISSING and r["verdict"] == MISSING for r in rows)
    fn = sum(r["label"] == MISSING and r["verdict"] != MISSING for r in rows)
    tn = len(rows) - tp - fp - fn
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "n": len(rows),
            "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None}


def photos_fully_correct(rows: list[dict]) -> tuple[int, int]:
    """(photos where every part's verdict matches its label, photos)."""
    by_photo: dict[str, bool] = {}
    for r in rows:
        by_photo[r["photo"]] = by_photo.get(r["photo"], True) and r["label"] == r["verdict"]
    return sum(by_photo.values()), len(by_photo)


def zero_error_range(rows: list[dict]) -> tuple[float, float]:
    """(lo, hi): every k with lo <= k < hi classifies all ``rows`` correctly.

    A part is MISSING when its drop > k, so a present part needs k >= its drop
    (lo = worst present drop) and a missing part needs k < its drop (hi = smallest
    missing drop). The range is empty when lo >= hi. -inf / inf when a side has no rows.
    """
    lo = max((r["max_drop"] for r in rows if r["label"] != MISSING), default=-math.inf)
    hi = min((r["max_drop"] for r in rows if r["label"] == MISSING), default=math.inf)
    return lo, hi


def errors_at(rows: list[dict], k: float) -> int:
    """Wrong verdicts if the threshold were ``k`` (MISSING when drop > k)."""
    return sum((r["max_drop"] > k) != (r["label"] == MISSING) for r in rows)


def leave_one_part_out(rows: list[dict]) -> list[dict]:
    """Choose k from every other part, then test it on the part left out.

    The chosen k is the middle of the others' zero-error range: the same "room on
    both sides" rule that picked k = 3.8 at CP3. Stands in for leave-one-board-out,
    which needs a second board.
    """
    out = []
    for part in dict.fromkeys(r["part"] for r in rows):
        lo, hi = zero_error_range([r for r in rows if r["part"] != part])
        k = (lo + hi) / 2 if lo < hi and math.isfinite(lo) and math.isfinite(hi) else None
        mine = [r for r in rows if r["part"] == part]
        plo, phi = zero_error_range(mine)
        out.append({"part": part, "others_lo": lo, "others_hi": hi, "k": k, "part_lo": plo, "part_hi": phi,
                    "errors": None if k is None else errors_at(mine, k)})
    return out


def redrop(rows: list[dict], cal: Calibration, floor: float) -> list[dict]:
    """Rows with ``max_drop`` recomputed for another spread floor (the scores don't depend on it)."""
    out = []
    for r in rows:
        p = cal.parts[r["part"]]
        zd = (p.zncc.median - r["zncc"]) / max(p.zncc.spread, floor)
        cd = (p.core.median - r["core"]) / max(p.core.spread, floor)
        out.append({**r, "max_drop": max(zd, cd)})
    return out


def fmt(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, float):
        return "inf" if v == math.inf else "-inf" if v == -math.inf else f"{v:.3f}"
    return str(v)


def table(header: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + \
           ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]


def k_range_text(lo: float, hi: float) -> str:
    return f"{fmt(lo)} to {fmt(hi)}" if lo < hi else f"none ({fmt(lo)} >= {fmt(hi)})"


# --- Photos -----------------------------------------------------------------------------------

def camera_move(img: np.ndarray, ang: float = 0, zoom: float = 1.0, dx: float = 0, dy: float = 0,
                tilt: float = 0.0) -> np.ndarray:
    """A synthetic 'camera moved' photo: rotate/zoom about the centre, shift, then tilt.

    Same model as tests/test_align.camera_move (tools don't import from tests).
    Edges are replicated so the moved photo has no black border of its own.
    """
    h, w = img.shape[:2]
    G = np.vstack([cv2.getRotationMatrix2D((w / 2, h / 2), ang, zoom), [0, 0, 1]])
    G[0, 2] += dx
    G[1, 2] += dy
    if tilt:
        T = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]])
        P = np.eye(3)
        P[2, 0] = tilt / w
        G = G @ np.linalg.inv(T) @ P @ T
    return cv2.warpPerspective(img, G, (w, h), borderMode=cv2.BORDER_REPLICATE)


def labelled_photos(board: Path, extra: Path | None) -> list[Photo]:
    """labels.json photos, plus the optional colour-matched set."""
    out = [(f, board / f, lab, DEV, "")
           for f, lab in json.loads((board / "labels.json").read_text(encoding="utf-8")).items()]
    if extra is not None and (extra / "labels_colour_matched.json").exists():
        cm = json.loads((extra / "labels_colour_matched.json").read_text(encoding="utf-8"))
        out += [(f, extra / f, lab, CM, "") for f, lab in cm.items()]
    return out


def moved_photos(photos: list[Photo]) -> list[Photo]:
    """Every dev photo under every camera move."""
    return [(f"{f} @ {m}", path, lab, MOVED, m) for f, path, lab, g, _ in photos if g == DEV for m in CAMERA_MOVES]


def run_photos(insp: Inspector, parts: PartsFile, photos: list[Photo]
               ) -> tuple[list[dict], list[tuple[str, str, PhotoResult]]]:
    names = {p.name for p in parts.parts}
    rows, results = [], []
    for fname, path, lab, group, move in photos:
        img = load_image(path).image
        if move:
            img = camera_move(img, **CAMERA_MOVES[move])
        res = insp.inspect(img)
        results.append((fname, group, res))
        truth = {n for n in lab["missing"] if n in names}  # labels may name parts not in this part file
        for p in res.parts:
            label = MISSING if p.name in truth else "PRESENT"
            rows.append({"photo": fname, "group": group, "set": lab["source"], "move": move, "part": p.name,
                         "label": label, "verdict": p.verdict,
                         "zncc": p.zncc, "core": p.core, "zncc_drop": p.zncc_drop, "core_drop": p.core_drop,
                         "max_drop": max(p.zncc_drop, p.core_drop), "k": p.k, "trigger": p.trigger or "",
                         "correct": p.verdict == label, "align": res.alignment.method,
                         "fallback": bool(res.alignment.fallback_reason), "elapsed_ms": res.elapsed_ms})
    return rows, results


def resize_only(insp: Inspector, reference: np.ndarray) -> Inspector:
    """The same inspector with feature-based alignment switched off (step 4 behaviour)."""
    other = copy.copy(insp)
    other.aligner = Aligner(reference, method="resize")
    return other


# --- Report -----------------------------------------------------------------------------------

def caveat_text(r: PhotoResult) -> str:
    return ", ".join(f"{c.code}{' (HIGH)' if c.severity == HIGH else ''}" for c in r.caveats) or "-"


def report(board: Path, parts_name: str, cal: Calibration, t_cal: float, rows: list[dict], results,
           resize_rows: list[dict], resize_results, timing_12mp: list[str]) -> list[str]:
    dev = [r for r in rows if r["group"] == DEV]
    still = [r for r in rows if r["group"] in STILL]
    moved = [r for r in rows if r["group"] == MOVED]
    k = rows[0]["k"]
    n_of = lambda g: len({r["photo"] for r in rows if r["group"] == g})  # noqa: E731
    md = [f"# Evaluation: {board.name}, {parts_name}", "",
          f"k = {k}; spread floor {config.SPREAD_FLOOR}; alignment {config.ALIGN_METHOD} ({config.ALIGN_DETECTOR}); "
          f"{len(cal.parts)} parts; {n_of(DEV)} dev photos (headline)"
          + (f"; {n_of(CM)} colour-matched fakes" if n_of(CM) else "")
          + (f"; {n_of(MOVED)} camera-moved photos ({len(CAMERA_MOVES)} synthetic moves of each dev photo)"
             if n_of(MOVED) else "") + ". Only the dev photos count in the headline; the others are separate groups.", ""]

    md += ["## 1. Calibration", "", f"{t_cal:.1f} s for {len(cal.parts)} parts.", ""]
    md += table(["part", "zncc median", "zncc spread", "core median", "core spread", "ring kept", "reliable", "warnings"],
                [[n, p.zncc.median, p.zncc.spread, p.core.median, p.core.spread, f"{100 * p.ring_kept:.0f}%",
                  "yes" if p.reliable else "NO", "; ".join(p.warnings) or "-"] for n, p in cal.parts.items()])

    md += ["", "## 2. Accuracy (MISSING = positive)", ""]
    acc = []
    for gname, g in [("dev photos (headline)", DEV), ("colour-matched fakes", CM), ("camera-moved (synthetic)", MOVED)]:
        rs = [r for r in rows if r["group"] == g]
        if rs:
            m = metrics(rs)
            ok, n = photos_fully_correct(rs)
            acc.append([gname, m["n"], m["tp"], m["fp"], m["fn"], m["tn"], m["precision"], m["recall"], f"{ok}/{n}"])
    md += table(["group", "part checks", "TP", "FP", "FN", "TN", "precision", "recall", "photos fully correct"], acc)
    complete = [r for r in dev if r["set"] == "perturbed"]
    if complete:
        fa = sum(r["verdict"] == MISSING for r in complete)
        md += ["", f"False alarms on complete boards (perturbed controls): {fa} of {len(complete)} part checks "
                   f"on {len({r['photo'] for r in complete})} photos."]

    md += ["", "### Per set (still photos)", ""]
    md += table(["set", "group", "part checks", "TP", "FP", "FN", "precision", "recall"],
                [[s, g, m["n"], m["tp"], m["fp"], m["fn"], m["precision"], m["recall"]]
                 for (s, g) in sorted({(r["set"], r["group"]) for r in still})
                 for m in [metrics([r for r in still if r["set"] == s and r["group"] == g])]])

    md += ["", "### Per part (dev photos)", ""]
    md += table(["part", "missing cases", "TP", "FP", "FN", "precision", "recall"],
                [[n, m["tp"] + m["fn"], m["tp"], m["fp"], m["fn"], m["precision"], m["recall"]]
                 for n in cal.parts for m in [metrics([r for r in dev if r["part"] == n])]])

    md += ["", "## 3. Separation per part (still photos: dev + colour-matched)", "",
           "Drop = max of the two checks' normalized drops. A present part needs drop <= k, a missing one drop > k.", ""]
    sep = []
    for n in cal.parts:
        lo, hi = zero_error_range([r for r in still if r["part"] == n])
        n_miss = sum(r["part"] == n and r["label"] == MISSING for r in still)
        sep.append([n, lo, k - lo, None if n_miss == 0 else hi, None if n_miss == 0 else hi - k, n_miss])
    md += table(["part", "worst present drop", "room below k", "smallest missing drop", "room above k", "missing cases"], sep)

    wrong = [r for r in rows if not r["correct"]]
    md += ["", f"Wrong part verdicts (all groups): {len(wrong)}" + ("" if not wrong else ":"), ""]
    md += [f"- {r['part']} in {r['photo']} ({r['group']}): label {r['label']}, verdict {r['verdict']}, "
           f"zncc drop {r['zncc_drop']:.1f}, core drop {r['core_drop']:.1f}" for r in wrong]

    md += ["", "## 4. Photos (still)", ""]
    md += table(["photo", "group", "verdict", "display", "missing", "caveats"],
                [[f, g, r.verdict, r.display, ", ".join(r.missing) or "-", caveat_text(r)]
                 for f, g, r in results if g in STILL])
    counts = Counter(c.code for _, g, r in results if g in STILL for c in r.caveats)
    md += ["", "Caveat counts: " + (", ".join(f"{c} {n}" for c, n in counts.most_common()) or "none")]

    if moved:
        md += camera_section(rows, results, resize_rows, resize_results)
    md += k_section(still, moved, k)
    md += floor_section(still, cal, k)

    ms = [r.elapsed_ms for _, g, r in results if g in STILL]
    ms_moved = [r.elapsed_ms for _, g, r in results if g == MOVED]
    md += ["", "## 8. Timing", "",
           f"- Calibration: {t_cal:.1f} s ({len(cal.parts)} parts).",
           f"- Inspection per still photo: median {statistics.median(ms):.0f} ms, max {max(ms):.0f} ms."]
    if ms_moved:
        md += [f"- Inspection per camera-moved photo (warped): median {statistics.median(ms_moved):.0f} ms, "
               f"max {max(ms_moved):.0f} ms."]
    md += timing_12mp
    return md


def move_cells(rows: list[dict], results) -> list:
    """Photos fully correct, part errors, photos with a HIGH caveat, alignment fallbacks."""
    ok, n = photos_fully_correct(rows)
    high = sum(any(c.severity == HIGH for c in r.caveats) for _, _, r in results)
    fb = sum(bool(r.alignment.fallback_reason) for _, _, r in results)
    return [f"{ok}/{n}", sum(not r["correct"] for r in rows), high, fb]


def camera_section(rows, results, resize_rows, resize_results) -> list[str]:
    md = ["", "## 5. Camera moved (synthetic, separate group)", "",
          "Every dev photo warped by a known camera move, then inspected with the app's feature-based alignment "
          f"({config.ALIGN_DETECTOR} keypoints -> homography) and again with resize-only alignment. "
          "Edges are replicated, so a part that leaves the frame shows smeared border pixels.", ""]
    tab = []
    for m in CAMERA_MOVES:
        mr = [r for r in rows if r["move"] == m]
        mres = [x for x in results if x[0].endswith(f"@ {m}")]
        rr = [r for r in resize_rows if r["move"] == m]
        rres = [x for x in resize_results if x[0].endswith(f"@ {m}")]
        tab.append([m, *move_cells(mr, mres), *(move_cells(rr, rres)[:3] if rr else ["-"] * 3)])
    md += table(["move", "aligned: photos right", "part errors", "HIGH caveat", "fallbacks",
                 "resize-only: photos right", "part errors", "HIGH caveat"], tab)
    wrong_high = [(r["photo"], r["part"]) for r in rows if r["group"] == MOVED and not r["correct"]]
    flagged = {f for f, _, r in results if any(c.severity == HIGH for c in r.caveats)}
    if wrong_high:
        md += ["", f"Aligned errors on a photo carrying a HIGH caveat (user told to retake): "
                   f"{sum(f in flagged for f, _ in wrong_high)} of {len(wrong_high)}."]
    return md


def k_section(still: list[dict], moved: list[dict], k: float) -> list[str]:
    md = ["", "## 6. Choosing k: zero-error range and leave-one-part-out", "",
          "Zero-error range = every k that gets every part check right (worst present drop <= k < smallest "
          "missing drop). Only one board exists, so leave-one-board-out is replaced by leave-one-part-out: "
          "k is set to the middle of the other parts' range, then tested on the part left out.", ""]
    rng = [["dev photos", *zero_error_range([r for r in still if r["group"] == DEV])],
           ["dev + colour-matched", *zero_error_range(still)]]
    if moved:
        rng.append(["camera-moved (aligned)", *zero_error_range(moved)])
    md += table(["rows", "lowest k", "highest k (exclusive)", f"k = {k} inside"],
                [[n, lo, hi, "yes" if lo <= k < hi else "NO"] for n, lo, hi in rng])
    lopo = leave_one_part_out(still)
    md += ["", "Leave-one-part-out on the still photos:", ""]
    md += table(["part left out", "others: k range", "k chosen", "part's own range", "errors on the part"],
                [[x["part"], k_range_text(x["others_lo"], x["others_hi"]), x["k"],
                  k_range_text(x["part_lo"], x["part_hi"]), x["errors"]] for x in lopo])
    ks = [x["k"] for x in lopo if x["k"] is not None]
    if ks:
        md += ["", f"Chosen k ranged {min(ks):.2f} to {max(ks):.2f}; total errors on left-out parts: "
                   f"{sum(x['errors'] or 0 for x in lopo)}."]
    return md


def floor_section(still: list[dict], cal: Calibration, k: float) -> list[str]:
    md = ["", "## 7. Spread floor sweep (still photos)", "",
          "drop = (median - score) / max(spread, floor). The floor only matters for parts whose jitter spread is "
          "below it; the scores don't change, so drops are recomputed from the same rows.", ""]
    tab = []
    for floor in FLOORS:
        rs = redrop(still, cal, floor)
        lo, hi = zero_error_range(rs)
        binds_z = sum(p.zncc.spread < floor for p in cal.parts.values())
        binds_c = sum(p.core.spread < floor for p in cal.parts.values())
        name = "none" if floor < 1e-3 else f"{floor:g}" + (" (current)" if floor == config.SPREAD_FLOOR else "")
        tab.append([name, f"{binds_z} / {binds_c}", lo, hi, None if lo >= hi or lo <= 0 else hi / lo,
                    errors_at(rs, k)])
    md += table(["floor", "parts held up (zncc / core)", "lowest k", "highest k (exclusive)", "range ratio hi/lo",
                 f"errors at k = {k}"], tab)
    return md


def timing_at_12mp(reference: np.ndarray, parts: PartsFile, photos: list[Photo], n_photos: int = 5) -> list[str]:
    """Calibration + inspection time with reference and photos upscaled to a 4000 px long side."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from score_dump import scaled_board  # same upscaling as the earlier timing tables
    ref_s, _, parts_s = scaled_board(reference, reference, parts, 4000)
    t0 = time.perf_counter()
    cal = calibrate(ref_s, parts_s)
    t_cal = time.perf_counter() - t0
    insp = Inspector(ref_s, parts_s, cal)
    still, moved = [], []
    for _, path, _, _, _ in photos[:n_photos]:
        img = load_image(path).image
        _, s, _ = scaled_board(reference, img, parts, 4000)
        _, m, _ = scaled_board(reference, camera_move(img, **CAMERA_MOVES["rotate 8 deg, zoom 0.85"]), parts, 4000)
        still.append(insp.inspect(s).elapsed_ms)
        moved.append(insp.inspect(m).elapsed_ms)
    return [f"- At {parts_s.image_size[0]}x{parts_s.image_size[1]} (upscaled): calibration {t_cal:.1f} s; "
            f"inspection median {statistics.median(still):.0f} ms unmoved, {statistics.median(moved):.0f} ms "
            f"moved (rotate 8 deg, zoom 0.85; warped) over {len(still)} photos each; "
            f"3 photos per check is about {3 * statistics.median(moved) / 1000:.1f} s at worst."]


def headline(board: Path, parts_name: str, rows: list[dict], results, k: float) -> list[list]:
    """One line per group for results/eval/summary.md."""
    flagged = {f for f, _, r in results if any(c.severity == HIGH for c in r.caveats)}
    out = []
    for g in (DEV, CM, MOVED):
        rs = [r for r in rows if r["group"] == g]
        if not rs:
            continue
        m = metrics(rs)
        ok, n = photos_fully_correct(rs)
        complete = [r for r in rs if r["set"] == "perturbed"]
        wrong = [r for r in rs if not r["correct"]]
        lo, hi = zero_error_range(rs)
        out.append([board.name, Path(parts_name).stem, g, n, m["n"], m["precision"], m["recall"], f"{ok}/{n}",
                    f"{len(wrong)} ({sum(r['photo'] in flagged for r in wrong)} on HIGH-flagged photos)",
                    f"{sum(r['verdict'] == MISSING for r in complete)}/{len(complete)}" if complete else "-",
                    k_range_text(lo, hi), "yes" if lo <= k < hi else "NO"])
    return out


def evaluate(board: Path, parts_name: str, extra: Path | None, out: Path, timing: bool, moves: bool) -> list[list]:
    parts = load_parts(board / parts_name)
    reference = load_image(board / parts.reference).image
    t0 = time.perf_counter()
    cal = calibrate(reference, parts)
    t_cal = time.perf_counter() - t0
    insp = Inspector(reference, parts, cal)
    photos = labelled_photos(board, extra)
    run = photos + (moved_photos(photos) if moves else [])
    rows, results = run_photos(insp, parts, run)
    resize_rows, resize_results = (run_photos(resize_only(insp, reference), parts, moved_photos(photos))
                                   if moves else ([], []))
    md = report(board, parts_name, cal, t_cal, rows, results, resize_rows, resize_results,
                timing_at_12mp(reference, parts, photos) if timing else [])

    dest = out / board.name / Path(parts_name).stem
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    with (dest / "rows.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    print("\n".join(md))
    print(f"\nwrote {dest / 'summary.md'} and rows.csv ({len(rows)} rows)\n")
    return headline(board, parts_name, rows, results, rows[0]["k"])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", type=Path, nargs="*", help="board folders (default: every board in data/dev/)")
    ap.add_argument("--parts", nargs="+", default=list(DEFAULT_PARTS), help="part files to run (those present)")
    ap.add_argument("--extra", type=Path, default=DEFAULT_EXTRA, help="colour-matched images folder ('none' to skip)")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "eval")
    ap.add_argument("--timing", action="store_true", help="also time calibration + inspection at 12 MP")
    ap.add_argument("--no-moves", action="store_true", help="skip the synthetic camera-moved group")
    args = ap.parse_args()

    boards = args.board or sorted(p.parent for p in (ROOT / "data" / "dev").glob("*/labels.json"))
    extra = None if str(args.extra).lower() == "none" else args.extra
    lines = []
    for board in boards:
        for parts_name in args.parts:
            if (board / parts_name).exists():
                lines += evaluate(board, parts_name, extra, args.out, args.timing, not args.no_moves)
    if lines and args.board is None and args.out == ROOT / "results" / "eval":
        md = ["# Evaluation headline", "",
              f"k = {config.DROP_K}, spread floor {config.SPREAD_FLOOR}, alignment {config.ALIGN_METHOD} "
              f"({config.ALIGN_DETECTOR}). MISSING is the positive class. Only `dev` is the headline; "
              "`colour-matched` (fakes made by transplanting parts) and `camera-moved` (synthetic moves of the dev "
              "photos) are separate groups. One board only: leave-one-board-out was not possible, see the "
              "leave-one-part-out section in each board's summary.", ""]
        md += table(["board", "parts", "group", "photos", "part checks", "precision", "recall",
                     "photos fully correct", "wrong part verdicts", "false alarms on complete boards",
                     "zero-error k range", "k inside"], lines)
        md += ["", "A HIGH-flagged photo shows an amber banner telling the user to retake it (e.g. part of the board "
                   "left the frame), so its errors are reported, not hidden."]
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print("\n".join(md))


if __name__ == "__main__":
    main()
