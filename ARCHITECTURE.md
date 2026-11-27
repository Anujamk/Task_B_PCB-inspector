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
modify the user's annotation. Exact layout defined in step 2.5; it will hold,
per part name, for each check (ZNCC and core-vs-ring) the "present" median and
spread (median − min) from the jittered copies, plus the `reliable` and
`too_small` flags; and the settings it was made with (number of copies, seed,
spread floor, k), so a config change can be detected. Verdicts use
normalized-drop fusion: `drop = (median − score) / max(spread, floor)`,
MISSING if either check's drop > k.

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
