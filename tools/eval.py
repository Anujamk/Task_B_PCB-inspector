"""Evaluate the production pipeline on every labelled dev photo (CP4 evidence).

    python tools/eval.py                                   # every board in data/dev/, both part files
    python tools/eval.py --board data/dev/test_board_1 --parts parts.json
    python tools/eval.py --timing                          # also time calibration + inspection at 12 MP

Per board and part file: calibrate (cv/calibrate.py) -> inspect every photo in
labels.json, plus the colour-matched fakes from tools/make_colour_matched.py
(reported as a separate group, never in the headline) with cv/inspect.py.

Reports: calibration, accuracy with MISSING as the positive class (overall,
per part, per set), photos fully correct, false-alarm rate on complete boards,
separation margins to k per part, photo verdicts/display/caveats, timing.
Writes results/eval/<board>/<parts file>/rows.csv and summary.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # run as a plain script

from cv.calibrate import Calibration, calibrate  # noqa: E402
from cv.inspect import MISSING, Inspector, PhotoResult  # noqa: E402
from cv.io import load_image  # noqa: E402
from cv.regions import PartsFile, load_parts  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PARTS = ("parts.json", "parts_experiment.json")
DEFAULT_EXTRA = ROOT / "results" / "normalized_drop" / "images"
DEV, CM = "dev", "colour-matched"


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


def fmt(v) -> str:
    if v is None:
        return "-"
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def table(header: list[str], rows: list[list]) -> list[str]:
    return ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)] + \
           ["| " + " | ".join(fmt(v) for v in r) + " |" for r in rows]


# --- Running ---------------------------------------------------------------------------------

def labelled_photos(board: Path, extra: Path | None) -> list[tuple[str, Path, dict, str]]:
    """(file name, path, label entry, group) for labels.json and the optional colour-matched set."""
    out = [(f, board / f, lab, DEV) for f, lab in json.loads((board / "labels.json").read_text(encoding="utf-8")).items()]
    if extra is not None and (extra / "labels_colour_matched.json").exists():
        cm = json.loads((extra / "labels_colour_matched.json").read_text(encoding="utf-8"))
        out += [(f, extra / f, lab, CM) for f, lab in cm.items()]
    return out


def run_photos(insp: Inspector, parts: PartsFile, photos) -> tuple[list[dict], list[tuple[str, str, PhotoResult]]]:
    names = {p.name for p in parts.parts}
    rows, results = [], []
    for fname, path, lab, group in photos:
        res = insp.inspect(load_image(path).image)
        results.append((fname, group, res))
        truth = {n for n in lab["missing"] if n in names}  # labels may name parts not in this part file
        for p in res.parts:
            rows.append({"photo": fname, "group": group, "set": lab["source"], "part": p.name,
                         "label": MISSING if p.name in truth else "PRESENT", "verdict": p.verdict,
                         "zncc": p.zncc, "core": p.core, "zncc_drop": p.zncc_drop, "core_drop": p.core_drop,
                         "max_drop": max(p.zncc_drop, p.core_drop), "k": p.k, "trigger": p.trigger or "",
                         "correct": p.verdict == (MISSING if p.name in truth else "PRESENT"),
                         "elapsed_ms": res.elapsed_ms})
    return rows, results


def report(board: Path, parts_name: str, cal: Calibration, t_cal: float, rows: list[dict],
           results, timing_12mp: list[str]) -> list[str]:
    dev = [r for r in rows if r["group"] == DEV]
    k = rows[0]["k"]
    md = [f"# Evaluation: {board.name}, {parts_name}", "",
          f"k = {k}; {len(cal.parts)} parts; {len({r['photo'] for r in dev})} dev photos"
          + (f" + {len({r['photo'] for r in rows if r['group'] == CM})} colour-matched fakes (separate group)"
             if any(r["group"] == CM for r in rows) else "") + ".", ""]

    md += ["## 1. Calibration", "", f"{t_cal:.1f} s for {len(cal.parts)} parts.", ""]
    md += table(["part", "zncc median", "zncc spread", "core median", "core spread", "ring kept", "reliable", "warnings"],
                [[n, p.zncc.median, p.zncc.spread, p.core.median, p.core.spread, f"{100 * p.ring_kept:.0f}%",
                  "yes" if p.reliable else "NO", "; ".join(p.warnings) or "-"] for n, p in cal.parts.items()])

    md += ["", "## 2. Accuracy (MISSING = positive)", ""]
    groups = [("dev photos (headline)", dev)] + ([("colour-matched fakes", [r for r in rows if r["group"] == CM])]
                                                  if any(r["group"] == CM for r in rows) else [])
    acc = []
    for gname, rs in groups:
        m = metrics(rs)
        ok, n = photos_fully_correct(rs)
        acc.append([gname, m["n"], m["tp"], m["fp"], m["fn"], m["tn"], m["precision"], m["recall"], f"{ok}/{n}"])
    md += table(["group", "part checks", "TP", "FP", "FN", "TN", "precision", "recall", "photos fully correct"], acc)
    complete = [r for r in dev if r["set"] == "perturbed"]
    if complete:
        fa = sum(r["verdict"] == MISSING for r in complete)
        md += ["", f"False alarms on complete boards (perturbed controls): {fa} of {len(complete)} part checks "
                   f"on {len({r['photo'] for r in complete})} photos."]

    md += ["", "### Per set (all groups)", ""]
    md += table(["set", "group", "part checks", "TP", "FP", "FN", "precision", "recall"],
                [[s, g, m["n"], m["tp"], m["fp"], m["fn"], m["precision"], m["recall"]]
                 for (s, g) in sorted({(r["set"], r["group"]) for r in rows})
                 for m in [metrics([r for r in rows if r["set"] == s and r["group"] == g])]])

    md += ["", "### Per part (dev photos)", ""]
    md += table(["part", "missing cases", "TP", "FP", "FN", "precision", "recall"],
                [[n, m["tp"] + m["fn"], m["tp"], m["fp"], m["fn"], m["precision"], m["recall"]]
                 for n in cal.parts for m in [metrics([r for r in dev if r["part"] == n])]])

    md += ["", "## 3. Separation per part (all groups)", "",
           "Drop = max of the two checks' normalized drops. A present part needs drop <= k, a missing one drop > k.", ""]
    sep = []
    for n in cal.parts:
        pres = [r["max_drop"] for r in rows if r["part"] == n and r["label"] != MISSING]
        miss = [r["max_drop"] for r in rows if r["part"] == n and r["label"] == MISSING]
        hp, lm = max(pres) if pres else None, min(miss) if miss else None
        sep.append([n, hp, None if hp is None else k - hp, lm, None if lm is None else lm - k, len(miss)])
    md += table(["part", "worst present drop", "room below k", "smallest missing drop", "room above k", "missing cases"], sep)

    wrong = [r for r in rows if not r["correct"]]
    md += ["", f"Wrong part verdicts: {len(wrong)}" + ("" if not wrong else ":"), ""]
    md += [f"- {r['part']} in {r['photo']} ({r['group']}): label {r['label']}, verdict {r['verdict']}, "
           f"zncc drop {r['zncc_drop']:.1f}, core drop {r['core_drop']:.1f}" for r in wrong]

    md += ["", "## 4. Photos", ""]
    md += table(["photo", "group", "verdict", "display", "missing", "caveats"],
                [[f, g, r.verdict, r.display, ", ".join(r.missing) or "-",
                  ", ".join(f"{c.code}{' (HIGH)' if c.severity == 'high' else ''}" for c in r.caveats) or "-"]
                 for f, g, r in results])
    counts = Counter(c.code for _, _, r in results for c in r.caveats)
    md += ["", "Caveat counts: " + (", ".join(f"{c} {n}" for c, n in counts.most_common()) or "none")]

    ms = [r.elapsed_ms for _, _, r in results]
    md += ["", "## 5. Timing", "",
           f"- Calibration: {t_cal:.1f} s ({len(cal.parts)} parts).",
           f"- Inspection per photo: median {statistics.median(ms):.0f} ms, max {max(ms):.0f} ms."]
    md += timing_12mp
    return md


def timing_at_12mp(reference: np.ndarray, parts: PartsFile, photos, n_photos: int = 5) -> list[str]:
    """Calibration + inspection time with reference and photos upscaled to a 4000 px long side."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from score_dump import scaled_board  # same upscaling as the earlier timing tables
    ref_s, _, parts_s = scaled_board(reference, reference, parts, 4000)
    t0 = time.perf_counter()
    cal = calibrate(ref_s, parts_s)
    t_cal = time.perf_counter() - t0
    insp = Inspector(ref_s, parts_s, cal)
    ms = []
    for _, path, _, _ in photos[:n_photos]:
        _, img, _ = scaled_board(reference, load_image(path).image, parts, 4000)
        ms.append(insp.inspect(img).elapsed_ms)
    return [f"- At {parts_s.image_size[0]}x{parts_s.image_size[1]} (upscaled): calibration {t_cal:.1f} s; "
            f"inspection median {statistics.median(ms):.0f} ms over {len(ms)} photos."]


def evaluate(board: Path, parts_name: str, extra: Path | None, out: Path, timing: bool) -> list[dict]:
    parts = load_parts(board / parts_name)
    reference = load_image(board / parts.reference).image
    t0 = time.perf_counter()
    cal = calibrate(reference, parts)
    t_cal = time.perf_counter() - t0
    photos = labelled_photos(board, extra)
    rows, results = run_photos(Inspector(reference, parts, cal), parts, photos)
    md = report(board, parts_name, cal, t_cal, rows, results,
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
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--board", type=Path, nargs="*", help="board folders (default: every board in data/dev/)")
    ap.add_argument("--parts", nargs="+", default=list(DEFAULT_PARTS), help="part files to run (those present)")
    ap.add_argument("--extra", type=Path, default=DEFAULT_EXTRA, help="colour-matched images folder ('none' to skip)")
    ap.add_argument("--out", type=Path, default=ROOT / "results" / "eval")
    ap.add_argument("--timing", action="store_true", help="also time calibration + inspection at 12 MP")
    args = ap.parse_args()

    boards = args.board or sorted(p.parent for p in (ROOT / "data" / "dev").glob("*/labels.json"))
    extra = None if str(args.extra).lower() == "none" else args.extra
    for board in boards:
        for parts_name in args.parts:
            if (board / parts_name).exists():
                evaluate(board, parts_name, extra, args.out, args.timing)


if __name__ == "__main__":
    main()
