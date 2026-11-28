# Architecture

## Data formats

Agreed at checkpoint CP1. The same `parts.json` format is used by the dev
boards (`data/dev/<board>/`) and by saved app profiles (`profiles/<id>/`).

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
| `reference` | File name of the reference image in the same folder. Always `reference.jpg` in app profiles; kept anyway so dev boards and profiles share one format. |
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
