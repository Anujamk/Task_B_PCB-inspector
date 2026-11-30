# Architecture

This document has four parts:
1. **[Overview](#overview):** the layers and the pipeline.
2. **[Trade-offs](#trade-offs):** what was chosen, what was given up, and why.
3. **[Data formats](#data-formats):** the exact file formats.
4. **[API](#api-agreed-at-cp5-all-paths-under-api):** the exact API contract.

The evidence behind each choice is in `results/` and [AI_COLLAB.md](AI_COLLAB.md).

## Overview

![PCB Inspector architecture: browser → FastAPI app/ → cv/ pipeline → profiles/ on disk](architecture/pcb-inspector.svg)

Diagram made with Archify from [architecture/candidate.json](architecture/candidate.json). Every box cites the source lines it was drawn from, at commit `8c18e5a`. `cv/deep.py` (dashed frame) is a planned fallback and does not exist yet.

### Layers

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Browser  static/   index.html · css · js (api, canvas, parts, inspect,       │
│                    results) · vendor/konva.min.js · fonts       no build step │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                │ HTTP: JSON + multipart, 127.0.0.1 only
┌───────────────────────────────▼──────────────────────────────────────────────┐
│ app/  FastAPI: transport only, no CV maths                                   │
│   main.py             routes, upload limits, error → HTTP status             │
│   schemas.py          Pydantic models; cv results → JSON                     │
│   storage.py          ProfileStore: profiles/<id>/, atomic writes            │
│   calibration_jobs.py thread pool, progress, staleness, Inspector cache      │
│   __main__.py         pick a free port, start uvicorn, open the browser      │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                │ plain Python calls: NumPy arrays, dataclasses
┌───────────────────────────────▼──────────────────────────────────────────────┐
│ cv/   OpenCV + NumPy only (no FastAPI imports); usable from tools/ and tests/│
│   io.py        decode, fix EXIF rotation, display copy                       │
│   regions.py   validate parts; per-part scale, search window, padded crop    │
│   align.py     SIFT → MAGSAC homography → sanity checks → warp | resize-only │
│   score.py     ZNCC match + core-vs-ring check                               │
│   calibrate.py 200 jittered copies per part → median + spread per check      │
│   inspect.py   align → score → drops → verdicts → photo caveats              │
│   config.py    every tunable number, in one place                            │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                ▼
          profiles/<id>/  reference.* · display.jpg · meta.json ·
                          parts.json · calibration.json
```

Each layer only calls the one below it. Because `cv/` has no web code, the evaluation (`tools/eval.py`) and most tests run the exact production pipeline without a server.

Test photos are never written to disk.

### Pipeline

```
 SET UP (once per board)                       INSPECT (each test photo, ~0.3 s at 12 MP)
 ───────────────────────                       ─────────────────────────────────────────
 reference photo + named boxes                 test photo (any size, EXIF-rotated)
          │                                              │
          ▼                                              ▼
 per part: scale s = min(1, 96 / short side)   1 ALIGN onto the reference grid
 padded crop of the reference                    SIFT keypoints (long side 1024) → ratio test 0.75
          │                                      → MAGSAC homography → sanity checks
          ▼                                        (≥ 30 inliers, zoom 0.5–2×, no mirror, no fold,
 200 jittered copies                                covers ≥ 50 % of the board, …)
 (shift, ±0.5° rotation, ±15 % gain,             fails → resize only + "couldn't line up" warning
  ±5 % tint, blur, noise)                        tiny move (≤ 0.75 % of long side) → resize only (no blur)
          │                                              │
          ▼                                              ▼
 score every copy with the two checks          2 SCORE each part (scaled by the same s)
 → per check: median + spread (std)              ZNCC in a ±1.5 % search window → best position
          │                                      core vs ring at that position
          ▼                                              │
 calibration.json ────────────────────────────►          ▼
                                               3 DECIDE  drop = (median − score) / max(spread, 0.01)
                                                 MISSING if ZNCC drop > 3.8 OR core drop > 3.8
                                                         │
                                                         ▼
                                               4 PHOTO   verdict OK / MISSING (never "not inspected")
                                                 caveats: camera moved / part out of view (HIGH),
                                                 alignment fallback, dark, bright, blurry,
                                                 many missing, stretched, unreliable part (WARNING)
                                                 boxes mapped back to test-photo pixels
```

### The two checks

**ZNCC** (`cv2.matchTemplate`, `TM_CCOEFF_NORMED`, greyscale) slides the reference crop of the part over a small search window in the test photo.
- It returns the best match position and a score from −1 to 1.
- Subtracting the mean and dividing by the standard deviation makes the score ignore overall brightness and contrast.
- Pins and pads dominate the texture, so ZNCC is good at **locating** a part.
- But a bare footprint with its pads can still match fairly well.

**Core vs ring** asks whether the **centre** of the box, at the matched position, still looks like a part.
- It compares the colour histogram of the box's core (the middle 60 %) with the ring of board just outside the box, in the same photo. Other annotated boxes are cut out of the ring.
- If the part is gone, the core shows bare board and its histogram moves towards the ring's.
- Both regions come from the same photo, so a lighting change hits both and largely cancels.
- Greyish pixels (max − min of B, G, R < 25) are binned by brightness relative to the median rather than by hue. On a green board, a grey chip and grey solder would otherwise be confused.

Hence the rule: **pins locate, centre decides.** Either check alone can flag a part.

### Why normalized drop

The raw scores of different parts live on different scales.
- A large chip (UP) scores ZNCC 0.93 ± 0.04 when present.
- A small diode (D3) scores 0.985 ± 0.005.

A single raw threshold would be too strict for one and too loose for the other. Calibration measures each part's own "present" median and spread on 200 jittered copies of the reference. Inspection then asks how many spreads the score fell. Two consequences:
- One k (3.8) works for every part.
- No missing examples are ever needed to set it up.

The spread floor (0.01) stops a part whose copies barely vary from turning tiny noise into a big drop.

## Trade-offs

| Area | Chosen | Given up | Why |
|---|---|---|---|
| Overall approach | Classical CV with one reference photo per board | A trained detector or anomaly model (e.g. PatchCore) | Only one board and a handful of photos exist; the board layout is fixed, which classical template checks exploit; every number can be explained. Deep features stay possible as a fallback behind the same scorer interface. |
| Shape check | ZNCC in greyscale | ZNCC in colour; SSIM; edge maps | Colour is the other check's job (colour ZNCC would count it twice) and grey is 2–3× faster. ZNCC ignores gain and offset, so brightness changes don't move it. |
| Colour check | Core vs ring in the **same** photo | Box vs reference colour histogram (built, then dropped) | The reference histogram compares across photos, so lighting changes hit it. It could only clear ZNCC false alarms, while the real failure was **missed** large chips. Core vs ring can flag a missing part and cancels lighting. Board #1 had zero errors without the histogram. |
| Decision rule | Normalized drop per part and check; MISSING if **either** drop > k | Fixed thresholds per check; a learned decider; requiring both checks | No missing examples are needed. One k fits every part type. A missed part is the expensive error, so either check may flag. |
| Spread | Standard deviation of 200 jittered copies, floor 0.01 | median − min, MAD, 50 copies | std was the most repeatable over 8 calibration seeds; 50 copies doubled the variation. In the floor sweep, values from none to 0.02 gave the identical zero-error range. |
| k | 3.8 | Re-tuning to the middle of the range (≈ 4.4) | Any k from 2.98 to 5.78 makes zero errors on board #1. Leave-one-part-out gave 0 errors for every part. Re-tuning on one board's fakes would only fit that board. |
| Working scale | Per part `s = min(1, 96 / short side)`, INTER_AREA | 32 / 48 / 64 px | It is fast (ZNCC 15 ms per 12 MP photo). At 48 px the UP chip's pins aliased. |
| Alignment | SIFT → MAGSAC homography → sanity checks → warp; resize-only fallback with a warning | ORB (faster, less precise); AKAZE (needs opencv-contrib, an extra dependency); ECC refinement; always warping | A homography is the exact model for a flat board seen from two positions. SIFT recovered known moves within 0.13 px (ORB 0.39). The per-part search absorbs the small error left over, so ECC is not needed. Warping a photo that hasn't moved only blurs it, hence the snap rule. |
| Bad photos | Soft caveats only: every photo still gets OK / MISSING with all part results | A "not inspected" verdict | A rule that throws a photo out would also throw away real MISSING results. The user sees every result, plus a plain-English reason and what to do. |
| Calibration time | Calibrate once when the board is saved (6–16 s) | Calibrating on every inspection; fewer copies | Inspection stays at about 0.3 s per photo. The result is stored in calibration.json and redone automatically if a setting changes. |
| Front end | FastAPI + plain HTML/CSS/JS + Konva | React / Node / a build step | Offline and simple: no toolchain to install, and every file ships in `static/`. |
| Storage | One folder per board (`profiles/<id>/`), JSON files, atomic writes | A database | A single user on one laptop. The files can be read and edited by hand. |
| Packaging | venv + `run.bat` | A single executable | Simpler to build and debug. It needs Python 3.14 installed once. |

## Data formats

Agreed at checkpoint CP1. The same `parts.json` format is used by the dev
boards (`data/dev/<board>/`) and by saved app profiles (`profiles/<id>/`).

### Profile folder (`profiles/<id>/`)

| File | Written by | Content |
|---|---|---|
| `reference.<jpg/png/webp>` | `POST /api/profiles` | the uploaded reference, byte for byte |
| `display.jpg` | `POST /api/profiles` | downscaled upright copy for the browser (long side 1600) |
| `meta.json` | `POST /api/profiles` | `id`, `name`, `created_at`, `reference` (file name), `image_size`, `display_size`, `display_scale` |
| `parts.json` | `PUT /api/profiles/{id}/parts` | the annotation (below), saved only after its calibration succeeds |
| `calibration.json` | calibration (PUT parts, or background recalibration) | below |

Every file is written to a `.tmp` file first and swapped in with `os.replace`.

### `parts.json`: the annotation (written by the user, never by calibration)

```json
{
  "reference": "reference.webp",
  "image_size": [1264, 848],
  "parts": [
    {"name": "UP", "box": [64, 186, 342, 348]},
    {"name": "U4", "box": [864, 20, 372, 264]}
  ]
}
```

| Field | Rule |
|---|---|
| `reference` | File name of the reference image in the same folder. In app profiles `reference.jpg`, `.png` or `.webp`: the uploaded bytes, unchanged (no re-compression; EXIF rotation is applied on every load). |
| `image_size` | `[width, height]` of the reference as stored, after EXIF rotation is fixed. Used to check (or rescale) test photos. |
| `parts[].name` | Required, unique within a board, case-sensitive, no surrounding spaces. |
| `parts[].box` | Whole-number `[x, y, w, h]` in **full-resolution, upright** reference pixels. `x, y` = top-left corner measured from the image's top-left; `w` goes right, `h` goes down. `w > 0`, `h > 0`, box fully inside `image_size`. |

No version field: the format is expected to stay stable. If it ever changes, a
`"version"` field will be added then.

### `calibration.json`: computed per-part cut-offs (written by calibration only)

Kept in a separate file next to `parts.json`, so recalibrating can never
modify the user's annotation. Written by `cv/calibrate.py` (step 2.5).

```json
{
  "settings": {"pipeline": "scaled-crop", "spread": "std", "n_jitter": 200, "seed": 0,
               "spread_floor": 0.01, "core_frac": 0.6,
               "ring_width_frac": 0.25, "ring_exclude_frac": 0.003,
               "target_short_side": 96, "search_tolerance_frac": 0.015,
               "jitter": {"shift_frac": 0.4, "rot_deg": 0.5, "brightness": 0.15,
                          "tint": 0.05, "blur_max": 1.0, "noise": 2.0}},
  "parts": {
    "UP": {"zncc": {"median": 0.926, "min": 0.814, "spread": 0.043},
           "core": {"median": 0.916, "min": 0.892, "spread": 0.0074},
           "ring_kept": 0.96, "too_small": false, "reliable": true, "warnings": []}
  }
}
```

| Field | Rule |
|---|---|
| `settings` | Everything the calibration depends on. If it differs from the current config, the board must be recalibrated (`is_current`). `pipeline` names the calibration method (`scaled-crop`: the padded crop is scaled by s once, jittered and scored small), and `spread` names the spread statistic, so a change of method also forces recalibration even when no config number changed. |
| `parts.<name>.zncc` / `.core` | "Present" statistics of each check over the jittered copies: `median`, `min`, `spread` = standard deviation (sample, ddof = 1). `min` is kept for display and debugging only. |
| `ring_kept` | Share of the part's ring (at the annotated position, in the scaled crop) left after other boxes are cut out. |
| `too_small`, `reliable`, `warnings` | Flags and the plain-language reasons shown in the UI. `reliable` = no warnings. |

k is **not** stored here: it is a global config value (`DROP_K` = 3.8, CP3) used at
inspection. Verdicts use normalized-drop fusion:
`drop = (median − score) / max(spread, SPREAD_FLOOR)`, MISSING if either
check's drop > k.

### Inspect result (per photo, `cv/inspect.py` → API)

Every photo gets a verdict `OK` or `MISSING` and every part's result; photo-quality
problems never change a verdict, they add caveats (DECISIONS #10).

| Field | Rule |
|---|---|
| `verdict` | `MISSING` if any part is MISSING, else `OK`. |
| `missing` | Names of the MISSING parts. |
| `display` | `ok_green` only for an OK with no caveat at all; `ok_amber` for an OK with any caveat; `missing` otherwise. |
| `results_trustworthy` | `false` when any `high` caveat fired. |
| `caveats[]` | `{code, severity, message}`; `severity` is `high` (`camera_moved`: a part outside the photo after alignment, named; or many parts at the edge of their search area) or `warning` (`alignment_fallback`, `too_dark`, `too_bright`, `blurry`, `many_missing`, `stretched`, `unreliable_part`). `message` is plain English and says what to do. At most one caveat per code. |
| `checks` | `{edge_count, edge_threshold, brightness_ratio, sharpness_ratio}`: the numbers behind the caveats. |
| `alignment` | `{method, status, message}`. `method` is `homography` (the photo was warped onto the reference) or `resize` (resized only: the fit showed it was already in place, the fit was rejected, or feature-based alignment is switched off). `status` is `warning` when the fit was rejected (caveat `alignment_fallback`) or the photo was stretched (caveat `stretched`). |
| `parts[]` | `name`, `verdict` (`PRESENT`/`MISSING`), `expected_box` and `matched_box` (`[x, y, w, h]` in **test-photo pixels**: the reference box through the inverse alignment transform), `offset` (matched − expected centre, test-photo px), `zncc`, `core`, `zncc_drop`, `core_drop`, `k`, `trigger` (`zncc`/`core`/`both`/null), `at_edge`, `reliable`, `warnings`. |

UI rules:
- Draw `expected_box` for a MISSING part (a missing part's match position means nothing) and `matched_box` for a PRESENT one.
- On a `high` caveat (`results_trustworthy = false`): a prominent amber banner with the caveat message, boxes drawn muted or dashed, and **never a green OK**.
- `warning` caveats are listed under the verdict; an OK with any caveat is amber, not green.

### `labels.json`: ground truth for dev boards only (never used by the app)

```json
{
  "complete_02.webp": {"missing": [], "source": "perturbed", "seed": 200, "rot": 0.15, "shift": [-3.8, -2.6]},
  "tp_07_U2_D3.webp": {"missing": ["U2", "D3"], "source": "transplant", "seed": 106, "rot": 0.48, "shift": [-3.0, -0.3]}
}
```

| Field | Rule |
|---|---|
| key | Test image file name in the same folder. |
| `missing` | Part names (from `parts.json`) that are missing in this image. `[]` = complete board. |
| `source` | How the image was made, so the eval can report each group separately: `gemini` (AI-edited with parts removed), `perturbed` (complete board, camera/lighting change only), `transplant` (Gemini missing-part crops pasted into the reference, colour-matched with soft edges, then perturbed). |
| `seed`, `rot`, `shift` | Optional, for reproducing generated images: random seed, rotation in degrees, `[dx, dy]` shift in pixels. Not used by the eval. |

## API (agreed at CP5; all paths under /api/)

Models in `app/schemas.py`; conversions from the `cv/` results live there too, so
`cv/` stays free of FastAPI and Pydantic. Errors use FastAPI's `{"detail": "..."}`
with a plain-English message: 400 bad input (e.g. a parts rule from "Data formats"),
404 unknown profile, 413 too many or too large files.

| Endpoint | Request | Response |
|---|---|---|
| `POST /api/profiles` | multipart: `reference` image, optional `name` (default: file name) | `Profile` (with its new `id`, a short random hex id) |
| `GET /api/profiles` | | `list[ProfileSummary]` |
| `GET /api/profiles/{id}` | | `Profile`, incl. `calibration` (`CalibrationReport`). Loading a profile whose calibration is out of date starts recalibration in the background: `state = "running"` with `progress`, then `notice = "Board recalibrated (settings changed)"`, shown once |
| `PUT /api/profiles/{id}/parts` | `PartsIn` `{parts: [{name, box}]}`, boxes in full-res reference px | `CalibrationReport` (calibrates, then saves `parts.json` + `calibration.json`) |
| `POST /api/profiles/{id}/inspect` | multipart: 1-3 `photos` | `InspectResponse` `{photos: [PhotoResultOut], notice}`, in upload order (`notice`: the one-time recalibration message, if not yet shown); waits if calibration is still running. Field rules: "Inspect result" above |
| `GET /api/profiles/{id}/display.jpg` | | the display copy of the reference (for the annotation screen) |

Errors (`{"detail": "..."}`, plain English):

| Status | When |
|---|---|
| 400 | not an image / unsupported format, a parts rule broken (same messages as `parts.json`), no test photo |
| 404 | unknown or malformed profile id |
| 409 | inspect before any parts are saved |
| 413 | file over 30 MB, image over 50 MP, more than 3 test photos |
| 500 | calibration crashed (`Calibration failed: ...`; the profile's calibration state becomes `failed`) |

A malformed body or form (e.g. a box with 3 numbers, no `photos` field) is also a 400 with a readable message (FastAPI's default would be a 422 with a technical list).

`/docs` and `/redoc` are off by default: they load Swagger UI / ReDoc from a CDN, which breaks the offline rule. Set `PCB_DEV_DOCS=1` (development, with a network) to switch them on.

Test photos are not stored or sent back: the UI shows the file the user picked
(the browser applies EXIF rotation like `cv/io.py`) and scales boxes with the
returned `image_size`.

### Examples (real results, board #1)

#### PUT /api/profiles/{id}/parts -> CalibrationReport (2 of 6 parts shown)

```json
{
  "status": {
    "state": "ready",
    "progress": null,
    "notice": null,
    "error": null,
    "elapsed_s": 6.4
  },
  "all_reliable": true,
  "parts": [
    {
      "name": "UP",
      "reliable": true,
      "too_small": false,
      "warnings": [],
      "ring_kept": 0.9581,
      "zncc": {"median": 0.9255, "spread": 0.043},
      "core": {"median": 0.9164, "spread": 0.0074}
    },
    {
      "name": "U4",
      "reliable": true,
      "too_small": false,
      "warnings": [],
      "ring_kept": 0.9288,
      "zncc": {"median": 0.9532, "spread": 0.0258},
      "core": {"median": 0.9299, "spread": 0.0073}
    }
  ]
}
```

#### Calibration running (inside GET /api/profiles/{id})

```json
{
  "state": "running",
  "progress": {"done": 4, "total": 6},
  "notice": null,
  "error": null,
  "elapsed_s": null
}
```

#### Recalibrated after a settings change (shown once)

```json
{
  "state": "ready",
  "progress": null,
  "notice": "Board recalibrated (settings changed)",
  "error": null,
  "elapsed_s": 6.4
}
```

#### GET /api/profiles/{id} -> Profile (calibration omitted here, see above; 2 of 6 parts shown)

```json
{
  "id": "3f9a1c2e",
  "name": "test_board_1",
  "created_at": "2026-11-28T21:00:00",
  "n_parts": 6,
  "calibration_state": "ready",
  "image_size": [1264, 848],
  "display_size": [1264, 848],
  "display_scale": 1.0,
  "display_url": "/api/profiles/3f9a1c2e/display.jpg",
  "parts": [
    {
      "name": "UP",
      "box": [64, 186, 342, 348]
    },
    {
      "name": "U4",
      "box": [864, 20, 372, 264]
    }
  ],
  "calibration": null
}
```

#### GET /api/profiles -> list[ProfileSummary]

```json
[
  {
    "id": "3f9a1c2e",
    "name": "test_board_1",
    "created_at": "2026-11-28T21:00:00",
    "n_parts": 6,
    "calibration_state": "ready"
  }
]
```

#### POST /api/profiles/{id}/inspect -> InspectResponse: an OK photo, a MISSING photo, a HIGH caveat (2 of 6 parts shown per photo)

```json
{
  "photos": [
    {
      "filename": "complete_02.jpg",
      "image_size": [1264, 848],
      "verdict": "OK",
      "display": "ok_green",
      "results_trustworthy": true,
      "missing": [],
      "caveats": [],
      "checks": {
        "edge_count": 0,
        "edge_threshold": 2,
        "brightness_ratio": 0.9375,
        "sharpness_ratio": 0.2913
      },
      "alignment": {
        "method": "resize",
        "status": "ok",
        "message": ""
      },
      "parts": [
        {
          "name": "UP",
          "verdict": "PRESENT",
          "expected_box": [64, 186, 342, 348],
          "matched_box": [60, 186, 342, 348],
          "offset": [-4.0, 0.0],
          "zncc": 0.8578,
          "core": 0.9215,
          "zncc_drop": 1.5733,
          "core_drop": -0.5101,
          "k": 3.8,
          "trigger": null,
          "at_edge": false,
          "reliable": true,
          "warnings": []
        },
        {
          "name": "U4",
          "verdict": "PRESENT",
          "expected_box": [864, 20, 372, 264],
          "matched_box": [861, 17, 372, 264],
          "offset": [-3.0, -3.0],
          "zncc": 0.9157,
          "core": 0.9296,
          "zncc_drop": 1.4501,
          "core_drop": 0.0295,
          "k": 3.8,
          "trigger": null,
          "at_edge": false,
          "reliable": true,
          "warnings": []
        }
      ],
      "elapsed_ms": 37.5
    },
    {
      "filename": "tp_06_UP_L1.jpg",
      "image_size": [1264, 848],
      "verdict": "MISSING",
      "display": "missing",
      "results_trustworthy": true,
      "missing": [
        "UP",
        "L1"
      ],
      "caveats": [],
      "checks": {
        "edge_count": 0,
        "edge_threshold": 2,
        "brightness_ratio": 0.9271,
        "sharpness_ratio": 0.5049
      },
      "alignment": {
        "method": "resize",
        "status": "ok",
        "message": ""
      },
      "parts": [
        {
          "name": "UP",
          "verdict": "MISSING",
          "expected_box": [64, 186, 342, 348],
          "matched_box": [60, 186, 342, 348],
          "offset": [-4.0, 0.0],
          "zncc": 0.685,
          "core": 0.3629,
          "zncc_drop": 5.5886,
          "core_drop": 55.3537,
          "k": 3.8,
          "trigger": "both",
          "at_edge": false,
          "reliable": true,
          "warnings": []
        },
        {
          "name": "U4",
          "verdict": "PRESENT",
          "expected_box": [864, 20, 372, 264],
          "matched_box": [861, 17, 372, 264],
          "offset": [-3.0, -3.0],
          "zncc": 0.9649,
          "core": 0.9302,
          "zncc_drop": -0.4554,
          "core_drop": -0.0295,
          "k": 3.8,
          "trigger": null,
          "at_edge": false,
          "reliable": true,
          "warnings": []
        }
      ],
      "elapsed_ms": 36.0
    },
    {
      "filename": "moved_35px.jpg",
      "image_size": [1264, 848],
      "verdict": "MISSING",
      "display": "missing",
      "results_trustworthy": false,
      "missing": [
        "UP",
        "U2",
        "L1",
        "Y1",
        "D3"
      ],
      "caveats": [
        {
          "code": "camera_moved",
          "severity": "high",
          "message": "Camera position changed (3 of 6 parts at the edge of their search area). These results may be wrong. Retake the photo from the reference position."
        },
        {
          "code": "many_missing",
          "severity": "warning",
          "message": "Many parts are missing. If that's unexpected, check it's the same board under similar light and retake."
        }
      ],
      "checks": {
        "edge_count": 3,
        "edge_threshold": 2,
        "brightness_ratio": 1.0,
        "sharpness_ratio": 0.9823
      },
      "alignment": {
        "method": "resize",
        "status": "ok",
        "message": ""
      },
      "parts": [
        {
          "name": "UP",
          "verdict": "MISSING",
          "expected_box": [64, 186, 342, 348],
          "matched_box": [85, 186, 342, 348],
          "offset": [21.0, 0.0],
          "zncc": 0.7447,
          "core": 0.9234,
          "zncc_drop": 4.2033,
          "core_drop": -0.7035,
          "k": 3.8,
          "trigger": "zncc",
          "at_edge": true,
          "reliable": true,
          "warnings": []
        },
        {
          "name": "U4",
          "verdict": "PRESENT",
          "expected_box": [864, 20, 372, 264],
          "matched_box": [880, 20, 372, 264],
          "offset": [16.0, 0.0],
          "zncc": 0.8625,
          "core": 0.9223,
          "zncc_drop": 3.5089,
          "core_drop": 0.7583,
          "k": 3.8,
          "trigger": null,
          "at_edge": false,
          "reliable": true,
          "warnings": []
        }
      ],
      "elapsed_ms": 36.1
    }
  ]
}
```
