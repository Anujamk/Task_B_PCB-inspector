# CLAUDE.md — instructions for Claude Code

## Project
Offline web app that finds missing parts on a PCB. User uploads a reference photo of a good board, draws and names a box per part once, then uploads up to 3 test photos (same board, same camera position). The app says which named parts are missing and shows where; if none, a green "OK".
Take-home Task B for a Data Analytics / ML internship. Live demo on unseen data + interview about decisions.

## Working rules (follow strictly)
- **Follow `ROADMAP.md`.** Work on one step at a time, only the step I name.
- **Plan before code.** For each step, post a short plan (files, approach, open questions) and wait for my OK.
- **Stop at every ⛔ checkpoint.** Show results/numbers and wait for my decision. Don't pick on my behalf.
- **Ask before:** adding a dependency, changing a locked decision, changing the API contract, or changing folder structure.
- After each step report: what changed, any choices you made yourself, how you checked it, the next step.
- Suggest a commit message `step X.Y: <summary>`; keep commits small.
- If something in a locked decision looks wrong, say so with evidence — don't silently work around it.

## Hard constraints
- **Fully offline at runtime.** No network calls, no CDNs, no telemetry. All JS/CSS/fonts in `static/` (Konva in `static/vendor/`).
- Python 3.14, Windows dev machine (app runs on my own laptop only) (use `pathlib`, no POSIX-only assumptions).
- Server binds `127.0.0.1` only.
- `cv/` is pure Python (OpenCV + NumPy). **No FastAPI imports in `cv/`.** The API layer calls `cv/`.
- Use `opencv-python-headless`. Don't add scikit-image, torch or similar without asking.
- Pin every dependency version in `requirements.txt`.

## Locked decisions (details in DECISIONS.md)
1. Classical CV core; deep features (PatchCore-style) only as a later fallback behind the scorer interface.
2. Alignment: **resize-only alignment** now (resize to reference size + per-region local search) behind `align(ref, test) -> (img, info)`; **feature-based alignment** (keypoints → homography → ECC, resize-only fallback) later in Phase 5. Terms defined in ROADMAP.md "Terms used below".
3. Scoring, two checks per part, both "higher = present": **ZNCC** (`matchTemplate` TM_CCOEFF_NORMED, grayscale, over a local search window; gives the match position) and **core-vs-ring** (at the match position, HSV histogram of the box's core, middle 60%, vs the ring of board just outside the box in the same photo, other annotated boxes +4 px cut out of the ring; low-colourfulness pixels, max−min of B,G,R < 25, binned by brightness relative to the median; Bhattacharyya). "Pins locate, centre decides." The box-vs-reference HSV histogram score is dropped (DECISIONS #8); its colour gains and `colour_distinct` are parked in `cv/parked/`. No SSIM/heatmap in main UI.
4. **Normalized-drop fusion** (no decider): per part and check, `drop = (jitter median − score) / max(std, spread floor)`; MISSING if either check's drop > k, else PRESENT. Either check can flag a part.
5. Thresholds: per part, calibrated at annotation time from 200 jittered copies of the padded crop, scaled by s first (median + std spread per check; spread floor 0.01; deterministic per-part seed); one global k = 3.8, chosen at CP3 (spread experiment: zero errors on board #1 for all 8 seeds with k between 3.01 and 4.92); `reliable` (definition at step 2.5) and `too_small` flags; board-level quality warning.
6. FastAPI + plain HTML/CSS/JS + Konva. No React/Node/build step.
7. On-disk profiles (`profiles/<id>/reference.<jpg|png|webp>` (uploaded bytes unchanged), `display.jpg`, `meta.json`, `parts.json`, `calibration.json`). Formats in ARCHITECTURE.md "Data formats". Boxes in **full-res reference pixels**. Per-part scale `s = min(1, 96 / short_side)` (96 chosen over 48, AI_COLLAB decision 7), same `s` for reference/calibration/test crops, `INTER_AREA`. Search tolerance in full-res px × s. Fix EXIF rotation on load.
8. Packaging: venv + `run.bat`. No executable.

## API contract (change only with my approval)
- `POST /api/profiles` (reference upload) → profile id
- `GET /api/profiles`, `GET /api/profiles/{id}`
- `PUT /api/profiles/{id}/parts` (boxes + names) → runs calibration, returns per-part warnings
- `POST /api/profiles/{id}/inspect` (≤3 photos) → per photo: overall verdict (OK/MISSING, never "not inspected"), display (ok_green/ok_amber/missing), results_trustworthy, caveats [{code, severity high|warning, message}], checks (edge count/threshold, brightness, sharpness ratios), alignment status, per part: name, expected_box + matched_box + offset (test-photo px), verdict, zncc, core-vs-ring, both drops, k (and which check triggered). Details: ARCHITECTURE.md "Inspect result".

## Code style
- Type hints, small functions, docstrings explaining the *why* of CV choices (I must explain them in an interview).
- Tunable numbers live in one `cv/config.py`, not scattered in code.
- Tests in `tests/` with pytest; dev images in `data/dev/`.