# Phase 2 - Claude Code session (CV core: steps 2.1-2.7, CP2-CP4)

_Exported from the Claude Code session log. Internal reasoning, system context and long tool outputs are trimmed; personal identifiers are redacted._

---

## 🧑 User

i have updated the roadmap.md file once go through and then we start with 2.1

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
1	# ROADMAP — PCB Missing-Component Inspector (Task B)
2	
3	Deadline: **Monday 30 Nov 2026** (exact time per placement team — plan to be done **Sunday night**).
4	Legend: `[ ]` todo · `[x]` done · ⛔ **CHECKPOINT** = Claude Code stops, shows results, waits for my decision.
5	
6	## How each step runs (protocol)
7	
8	1. I tell Claude Code: "Do step X.Y".
9	2. Claude Code posts a **short plan** (files touched, approach, anything uncertain) → I approve or change it.
10	3. Claude Code implements, runs the step's **check**, and reports: what changed, what it decided on its own, what's next.
11	4. I review → commit: `step X.Y: <summary>` (small commits — GitHub history is graded).
12	5. At ⛔ checkpoints: decision goes into `DECISIONS.md` (DECISION | WHY | REJECTED).
13	6. After each phase: export the Claude Code session log into `chat_history/` (AI_COLLAB needs full history).
14	
15	## Terms used below
16	
17	- **Resize-only alignment** — resize the test photo to the reference size; small camera drift is absorbed by searching a small window around each part. No global warp.
18	- **Feature-based alignment** — match keypoints between test and reference → fit a homography → refine with ECC; falls back to resize-only if the fit looks wrong.
19	- **ZNCC-first fusion** — ZNCC (pattern match) decides each part. ZNCC high → PRESENT. ZNCC low + colour histogram changed → MISSING. ZNCC low + histogram unchanged → PRESENT only if the part's colour stands out from the surrounding board, otherwise MISSING. The histogram can only clear a part, never flag one.
20	
21	---
22	
23	## Phase 0 — Setup (Thu 26, ~1.5 h)
24	
25	- [x] **0.1 Repo skeleton**
... (79 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Fixed the note in item 1. Before planning step 2.1, I'll quickly test the open question from CP0: does OpenCV's `imdecode` apply EXIF rotation? The answer shapes the plan.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\exif_probe.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\exif_probe.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe -I "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\exif_probe.py" "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\exif6.jpg"
```

<details><summary>result</summary>

```
OpenCV 5.1.0
raw pixels          w x h = 200 x 100
imdecode            w x h = 100 x 200
imread              w x h = 100 x 200
imdecode   red block centre at x=85, y=29
imread     red block centre at x=85, y=29
```

</details>

### 🤖 Claude

**Result: both `imdecode` and `imread` apply EXIF rotation in OpenCV 5.1.** I made a 200×100 JPEG tagged "rotate 90° clockwise". Both decoded it as 100×200, with the red top-left block moved to the top-right, as it should. **So we don't need Pillow.**

# Plan for step 2.1: `cv/io.py`

## Files
| File | Contents |
|---|---|
| `cv/config.py` (new) | Starts the single home for tunable numbers: `DISPLAY_MAX_SIDE = 1600` and `DISPLAY_JPEG_QUALITY = 90`. |
| `cv/io.py` | `load_image(source: Path \| bytes) -> LoadedImage`, `make_display_copy(img) -> (display, scale)`, `encode_jpeg(img) -> bytes`, and an `ImageLoadError` exception. |
| `tests/test_io.py` | pytest tests, described below. |

## Approach
- **Decode everything through `cv2.imdecode`:**
  - Files are read as bytes with `pathlib` and decoded with `cv2.imdecode`. OpenCV's `imread` can fail on Windows paths with non-ASCII characters, and uploads arrive as bytes anyway, so this gives one code path for both.
  - It uses `IMREAD_COLOR`, which always returns 3-channel BGR. Grayscale is expanded and the alpha channel of a PNG is dropped.
  - EXIF rotation is applied by OpenCV, as the test showed.
- **`LoadedImage` dataclass:** `image` (upright BGR), `width`, `height`, `format` (`jpeg`, `png` or `webp`, detected from the file's magic bytes rather than its name), `orientation` (the EXIF tag value, 1 if none) and `byte_size`.
- **Errors:** bytes OpenCV can't decode, empty input, or an unsupported format raise `ImageLoadError` with a clear message. The API will later turn that into a 400 response.
- **Display copy:** if the long side exceeds 1600 px, shrink it with `INTER_AREA` (best for downscaling: it averages pixels instead of aliasing). It returns the scale factor so the UI can map canvas coordinates back to full-resolution pixels. Images that are already small aren't enlarged.

## Check
- `tests/test_io.py`:
  - JPEGs tagged with EXIF orientations 3, 6 and 8 (180°, 90° clockwise, 90° counter-clockwise), built inside the test, load upright with a marker block in the right corner. **That's the roadmap's check.**
  - PNG and WebP load.
  - The display copy has a long side of at most 1600, with the correct scale factor.
  - Junk bytes raise `ImageLoadError`.
  - All dev images load at 1264×848.
- A real rotated phone photo would be the strongest test. If you can drop one portrait phone photo into `data/dev/`, I'll add it; otherwise the built test images cover it.

## Questions
1. **How to record the EXIF orientation:** OpenCV rotates the image but doesn't report the original tag. Options:
   - **(a)** A ~25-line reader for the JPEG EXIF orientation tag, no new dependency.
   - **(b)** Drop `orientation` from the metadata.

   I'd pick **(a)**. It lets the eval and the UI say "photo was rotated" when the picture looks turned.
2. **Display copy size:** is a 1600 px long side OK? It keeps the Konva canvas sharp on a laptop screen without sending a 12 MP image to the browser.
3. **CLAUDE.md wording:** update it to the new roadmap terms (item 3 above)?

---

## 🧑 User

1.a 2. yes 3. update it

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

<details><summary>result</summary>

```
24	## Locked decisions (details in DECISIONS.md)
25	1. Classical CV core; deep features (PatchCore-style) only as a later fallback behind the scorer interface.
26	2. Alignment: B now (resize to reference size + per-region local search) behind `align(ref, test) -> (img, info)`; C (homography + ECC) later in Phase 5.
27	3. Scoring: ZNCC (`matchTemplate` TM_CCOEFF_NORMED over a local search window) main; HSV histogram (low-saturation pixels binned by brightness, Bhattacharyya) second. No SSIM/heatmap in main UI.
28	4. Fusion rule E: ZNCC high → PRESENT; ZNCC low + hist changed → MISSING; ZNCC low + hist unchanged → PRESENT only if part is `colour_distinct`, else MISSING.
29	5. Thresholds: per part, calibrated at annotation time from ~20 jittered copies of the padded crop; clamped by global floor/ceiling in config; `reliable` and `too_small` flags; board-level quality warning.
30	6. FastAPI + plain HTML/CSS/JS + Konva. No React/Node/build step.
31	7. On-disk profiles (`profiles/<id>/reference.jpg`, `display.jpg`, `parts.json`, `calibration.json`). Formats in ARCHITECTURE.md "Data formats". Boxes in **full-res reference pixels**. Per-part scale `s = min(1, 48 / short_side)`, same `s` for reference/calibration/test crops, `INTER_AREA`. Search tolerance in full-res px × s. Fix EXIF rotation on load.
32	8. Packaging: venv + `run.bat`. No executable.
33
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

### 🤖 Claude

Updated CLAUDE.md to the new terms. I also added "the histogram can only clear a part, never flag one" to the fusion decision, matching the roadmap. Now the code:

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\io.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_io.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\pytest.ini`

**🔧 PowerShell**

```
Remove-Item tests\.gitkeep -Confirm:$false; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 25
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\config.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\io.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_io.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\pytest.ini (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
......................                                                   [100%]
22 passed in 1.48s
```

</details>

### 🤖 Claude

Step 2.1 is done: all 22 tests pass (`pytest -q`, 1.5 s). We don't need Pillow, because OpenCV fixes EXIF rotation itself.

**What changed**
- **[cv/config.py](cv/config.py):** new file, the start of the one home for tunable numbers. It holds `DISPLAY_MAX_SIDE = 1600` and `DISPLAY_JPEG_QUALITY = 90`, each with a comment on why.
- **[cv/io.py](cv/io.py):**
  - `load_image(path | bytes)` returns a `LoadedImage`: an upright BGR image plus `format`, `orientation`, `was_rotated`, `width`, `height` and `byte_size`.
  - `read_jpeg_orientation`: your option (a), a small EXIF reader with no new dependency. If the EXIF data is damaged it just reports "upright" and never blocks loading.
  - `make_display_copy`: shrinks large images with `INTER_AREA` and returns the scale factor.
  - `encode_jpeg`, and an `ImageLoadError` with clear messages. Unsupported files get a hint that iPhone HEIC photos must be converted to JPG first.
  - The docstrings explain each choice: why everything decodes from bytes, why EXIF rotation matters for the boxes, and why `INTER_AREA`.
- **[tests/test_io.py](tests/test_io.py):** 22 tests. I deleted `tests/.gitkeep`.
- **[CLAUDE.md](CLAUDE.md):** uses the new roadmap terms. I also added "the histogram can only clear a part, never flag one" to the fusion decision, matching the roadmap.
- **ROADMAP.md:** corrected my CP2 note: `tp_12_U4` is `transplant`, not `handmade`.

**Choices I made myself**
- **New file [pytest.ini](pytest.ini) at the repo root.** It makes plain `pytest` find the `cv` package and points it at `tests/`. It's a small config file, not a new folder.
- **Format detection uses the file's first bytes**, not the file name or extension.
- **EXIF orientation is read only for JPEG.** OpenCV doesn't apply EXIF rotation to PNG or WebP files, and phones save photos as JPEG anyway.

**How I checked it**
- **EXIF rotation (the roadmap check):** I built JPEGs tagged with orientations 1, 3, 6 and 8, in both byte orders that EXIF data can use. Each loads at the right size, with the corner marker in the right place.
- **Other tests:**
  - PNG, WebP and JPEG all load as 3-channel images.
  - Grayscale and transparent PNGs are converted to 3 channels.
  - A file path with a non-ASCII character (`bild_ä.png`) loads.
  - Empty, junk and truncated input each raise the right error.
  - A 4000×3000 image's display copy is 1600×1200, at scale 0.4.
  - All 21 dev images load at 1264×848.
- **Not yet tested on a real phone photo.** The tagged test images use the same mechanism a phone does, but if you drop one portrait phone JPEG into `data/dev/`, I'll add it as a test.

**Suggested commit:** `step 2.1: cv/io.py with EXIF-aware loading, display copy, tests`. CLAUDE.md can go in the same commit or separately.

**Next:** step 2.2, `cv/align.py` (resize-only alignment).

---

## 🧑 User

commit and push

**🔧 PowerShell**

```
git status --short --untracked-files=all
```

<details><summary>result</summary>

```
M CLAUDE.md
 D tests/.gitkeep
?? chat_history/phase1_claude_code.md
?? cv/config.py
?? cv/io.py
?? pytest.ini
?? tests/test_io.py
```

</details>

### 🤖 Claude

The Phase 1 chat log is still uncommitted too, so I'll make three small commits: the log, the CLAUDE.md wording, and step 2.1.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_a.txt`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_a.txt (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_b.txt`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_b.txt (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell**

```
$sp='C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad'; git add chat_history/phase1_claude_code.md; git commit -q -F "$sp\msg_a.txt"; git add CLAUDE.md; git commit -q -F "$sp\msg_b.txt"; git add cv/config.py cv/io.py pytest.ini tests; git commit -q -F "$sp\msg_c.txt"; git push origin main; git log --oneline -4; git status --short
```

<details><summary>result</summary>

```
warning: in the working copy of 'chat_history/phase1_claude_code.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/io.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'pytest.ini', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_io.py', LF will be replaced by CRLF the next time Git touches it
To https://github.com/Anujamk/Task_B_PCB-inspector.git
   6f85a8c..4a504cd  main -> main
4a504cd step 2.1: cv/io.py with EXIF-aware loading, display copy, tests
a7f279e docs: CLAUDE.md uses the roadmap's alignment and fusion terms
a16afcc phase 1: chat log
6f85a8c CP1: document data formats (parts, calibration, labels)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

I made three commits and pushed them to `main`. The working tree is clean.

```
4a504cd step 2.1: cv/io.py with EXIF-aware loading, display copy, tests
a7f279e docs: CLAUDE.md uses the roadmap's alignment and fusion terms
a16afcc phase 1: chat log
```

The Phase 1 chat log was still uncommitted, so I included it as its own commit; you hadn't confirmed that one explicitly. I also ticked off step 2.1 in ROADMAP.md.

**Next:** step 2.2, `cv/align.py` (resize-only alignment). Say go and I'll post the plan.

---

## 🧑 User

go

### 🤖 Claude

# Plan for step 2.2: `cv/align.py` (resize-only alignment)

## Files
| File | Contents |
|---|---|
| `cv/align.py` | `align(ref, test) -> (aligned_img, AlignInfo)`, the signature locked in CLAUDE.md. |
| `cv/config.py` | Adds `ASPECT_TOLERANCE = 0.02`. |
| `tests/test_align.py` | pytest tests. |

## Approach
- **Same size as the reference:** return the image unchanged, as a copy, with status `ok`.
- **Different size:** resize to the reference size.
  - Shrinking uses `INTER_AREA`, which averages pixels with no aliasing.
  - Enlarging uses `INTER_LINEAR`. `INTER_AREA` is meant only for shrinking.
  - Small camera drift isn't corrected here. The local search window in step 2.4 absorbs it, which is the point of resize-only alignment.
- **`AlignInfo` dataclass:**
  - `method`: `"resize"`. Feature-based alignment fills in `"homography"` later.
  - `status`: `"ok"`, `"warning"` or `"failed"`, plus a `message` written for people.
  - `test_size` and `ref_size`.
  - `matrix`: a 3×3 matrix mapping test pixels to reference pixels. For resize-only it's just the two scale factors. Feature-based alignment in Phase 5 returns a full homography in the same field, so nothing downstream changes.
- **Sanity checks:**
  - Aspect ratios differ by up to 2%: resize silently, since phones and editors round sizes.
  - They differ by more than 2%: status `warning` ("photo has a different shape than the reference; results may be off"). It still resizes, but stretching distorts the parts, so the board-level quality warning (step 2.6) should mention it.
  - One image portrait and the other landscape: status `failed` ("photo is rotated relative to the reference"). Stretching a portrait photo into landscape is meaningless.

## Check
- **Unit tests:**
  - same size → identity, `ok`;
  - 2× and 0.5× size → correct output size and matrix, `ok`;
  - 5% aspect difference → `warning`;
  - portrait vs landscape → `failed`;
  - mapping a point through `matrix` lands on the right reference pixel.
- **Dev data:** all dev images give `ok` with the identity matrix, since they're already 1264×848.

## Questions
1. **Aspect mismatch above 2%:** warn and stretch, as planned, or refuse outright? I'd warn. Refusing blocks a usable result over what might be a small crop.
2. **Portrait vs landscape:** fail, as planned, or try rotating the test image 90° to match? I'd fail. A guessed rotation could be the wrong direction, and a clear message ("retake in the same orientation") is safer for a demo.

---

## 🧑 User

1. warn 2. fail

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_align.py`

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\align.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_align.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
................................                                         [100%]
32 passed in 1.39s
```

</details>

### 🤖 Claude

Step 2.2 is done: all 32 tests pass (10 new for alignment, plus the 22 from step 2.1).

**What changed**
- **[cv/align.py](cv/align.py):**
  - `align(ref, test) -> (aligned, AlignInfo)`: resize-only alignment with your two decisions.
    - Aspect ratios more than 2% apart: status `warning` with a readable message, but it still resizes.
    - Portrait vs landscape: status `failed`, it returns `None`, and the message says to retake the photo in the reference's orientation.
  - `AlignInfo` fields: `method`, `status`, `message`, `test_size`, `ref_size`, and `matrix` (3×3, test pixels → reference pixels).
  - `map_points(matrix, points)`: converts points from test pixels to reference pixels.
  - The module docstring explains why resize-only alignment is enough for now and why the 3×3 matrix makes feature-based alignment a drop-in replacement later.
- **[cv/config.py](cv/config.py):** adds `ASPECT_TOLERANCE = 0.02`, with the reason.
- **[tests/test_align.py](tests/test_align.py):** 10 new tests.

**Choices I made myself**
- **Interpolation:** shrinking uses `INTER_AREA`, enlarging uses `INTER_LINEAR`.
- **Square images skip the portrait/landscape check**, since a square image has no orientation to compare.
- **On `failed`, `align` returns `None`** rather than raising an error. One rotated photo out of three shouldn't stop the other two from being inspected.

**How I checked it**
- **Unit tests:**
  - A same-size photo comes back unchanged, as a copy, with the identity matrix.
  - Photos at 2×, 0.5× and 3× the reference size are resized to it, with the correct scale factors in the matrix.
  - Mapping points through the matrix lands on the right reference pixels.
  - A marker block ends up within 1.5 px of where it is in the reference.
  - A 0.5% aspect difference passes silently, and 5% gives a warning.
  - Portrait vs landscape fails.
- **Dev data:** all 20 dev test images align `ok` with the identity matrix.

**Suggested commit:** `step 2.2: cv/align.py resize-only alignment with sanity checks`

**Next:** step 2.3, `cv/regions.py`: the per-part scale, padded crops, and coordinate maps between full resolution and the scaled crops.

---

## 🧑 User

2 things:
1. does the portrait/landscape check based on the reference picture, or did you hardcode either landscape or portrait? since the test photos are taken in the same way from the same view i dont see the necessity for this step right now.
2. you said "On failed, align returns None rather than raising an error. One rotated photo out of three shouldn't stop the other two from being inspected." but if the alignment failed shouldnt it be flagged?

### 🤖 Claude

**1. It's not hardcoded.** The check compares the test photo with the reference: [align.py:73](cv/align.py#L73) fails only when one is portrait and the other is landscape. A portrait reference with portrait tests passes, and so does landscape with landscape.

You're right that it isn't needed now. The **aspect-ratio warning already catches the same case**: a 1264×848 reference with an 848×1264 photo is about 120% off in aspect ratio, far beyond the 2% tolerance, so it gets flagged anyway. Removing the check only changes such a photo from `failed` to `warning`, stretched to fit. My suggestion: **remove it** and rely on the aspect warning. That's one branch fewer to explain in the interview. If wrong-orientation photos ever become a real problem, it's a three-line check to add back.

**2. It is flagged; my wording was misleading.** On failure, `align` returns:
- `aligned = None`, because there's no usable image to score;
- `info.status = "failed"`, with the reason in `info.message`.

So the failure is recorded in `AlignInfo`, which travels with that photo's result. In step 2.6, `inspect` will see `status == "failed"`, skip scoring for that photo, and report it as **"could not inspect: <message>"**. That's neither "OK" nor "N missing", and the UI would show it as an error card. A failed photo can never pass silently.

What I meant by "not raising an error" was only *how* the failure travels: as a status inside the result, not as a Python exception that crashes the whole request. With up to 3 photos in one request, an exception would lose the results for the other two. The failure is still reported either way.

The question goes away if you take my suggestion for #1: no code path in `align` would return `failed`, so it would always return an image, with status `ok` or `warning`. I'd keep the `failed` status in `AlignInfo` anyway, because feature-based alignment (Phase 5) needs it when a homography fit is rejected.

Should I remove the portrait/landscape check?

---

## 🧑 User

yes remove it, then commit and push

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_align.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_align.py`

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 5; git status --short
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\align.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\align.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_align.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_align.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
................................                                         [100%]
32 passed in 1.53s
 M cv/config.py
?? cv/align.py
?? tests/test_align.py
```

</details>

### 🤖 Claude

All 32 tests pass. Removing the check overrides my original plan, so it's your own decision; adding it to AI_COLLAB in your format:

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

<details><summary>result</summary>

```
50	
51	## DECISION 5:
52	AI suggested: build `tools/paint_out.py` to make extra "missing" test images by inpainting part boxes with OpenCV (Telea).
53	I decided: to drop inpainting and make the extra test images myself by pasting each missing part's crop from the Gemini images into the reference (colour-matched, soft edges), then applying the perturbation with a new random seed for each image.
54	Why: the inpainted boxes came out as an obvious smooth "X" smear and also wiped out the solder pads and silkscreen, which stay on a real board when a part is removed. That makes missing parts far too easy to detect and would make the results look better than they are. Inpainting is also partly circular evidence, because calibration uses inpainted fakes too.
55	Evidence: Chat excerpt 5
56	
57	
58	## CHAT EXCERPT 5:
59	AI: Telea fills each box with an "X" streak pattern. It also wipes the solder pads and silkscreen outline, which stay on a real board after a part is removed. These cases are much easier to catch than a real missing part, so they'll make recall look better than it is.
60	Me: i got the test pictures generated with AI, paste each missing part's crop from your Gemini images into the reference (colour-matched, with soft edges), then apply the perturbation with a new random seed for each image. so you can remove the inpainting step
61	
62	
63
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt`

**🔧 PowerShell**

```
git add cv/align.py cv/config.py tests/test_align.py AI_COLLAB.md; git commit -q -F "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt"; git push origin main; git log --oneline -2; git status --short
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/align.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_align.py', LF will be replaced by CRLF the next time Git touches it
To https://github.com/Anujamk/Task_B_PCB-inspector.git
   4a504cd..204a576  main -> main
204a576 step 2.2: cv/align.py resize-only alignment with sanity checks
4a504cd step 2.1: cv/io.py with EXIF-aware loading, display copy, tests
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

I removed the portrait/landscape check, then committed and pushed step 2.2 as `204a576`. All 32 tests pass and the working tree is clean.

- **[cv/align.py](cv/align.py):** with the check gone, resize-only alignment never fails. A wrongly shaped photo, portrait vs landscape included, is stretched to fit and gets a `warning`. The `failed` status stays in `AlignInfo`, marked as reserved for feature-based alignment in Phase 5.
- **[tests/test_align.py](tests/test_align.py):** the portrait-vs-landscape test now checks that the aspect-ratio warning catches that case.
- **[AI_COLLAB.md](AI_COLLAB.md):** added Decision 6 and Chat excerpt 6. I suggested failing such photos; you removed the check because test photos are always taken the same way, and the aspect warning covers that case anyway.
- **ROADMAP.md:** 2.2 is ticked off.

**Next:** step 2.3, `cv/regions.py`, covering the per-part scale `s = min(1, 48 / short_side)`, padded crops and coordinate maps. Say go and I'll post the plan.

---

## 🧑 User

go

### 🤖 Claude

# Plan for step 2.3: `cv/regions.py`

## Concepts
For each part, two regions are cut out, both in **full-resolution reference pixels**:
- **Template:** exactly the part's box `[x, y, w, h]`.
- **Search window:** the box grown by the search tolerance on every side and clipped to the image. ZNCC slides the template around inside it in step 2.4, which absorbs camera drift. Calibration jitter in step 2.5 shifts within the same padded region, so the "padded crop" and the search window are one thing.

Both are shrunk by the part's scale **`s = min(1, 48 / short_side)`**, using `INTER_AREA` and the same `s` for both. Small parts stay at full resolution, and large ones shrink until their short side is 48 px. With your boxes:

| Part | Box w×h | s | Scaled template |
|---|---|---|---|
| UP | 342×348 | 0.140 | 48×49 |
| U4 | 372×264 | 0.182 | 68×48 |
| U2 | 194×200 | 0.247 | 48×49 |
| L1 | 178×164 | 0.293 | 52×48 |
| Y1 | 226×98 | 0.490 | 111×48 |
| D3 | 196×84 | 0.571 | 112×48 |

## Files
| File | Contents |
|---|---|
| `cv/config.py` | Adds `TARGET_SHORT_SIDE = 48` (CP2 decides between 32, 48 and 64), the search tolerance (question 1) and `TOO_SMALL_PX = 16`. |
| `cv/regions.py` | Described below. |
| `tests/test_regions.py` | Coordinate round-trips (the roadmap check) and edge cases. |

**Contents of `cv/regions.py`:**
- `Part(name, box)` and `load_parts(parts.json)`, which checks the CP1 rules: unique names, whole-number boxes inside `image_size`, width and height above 0.
- `part_scale(box)`.
- A `Region` dataclass: part, `s`, window rectangle (full-res), the template's offset inside the window, the actual x and y scales after rounding, and a `too_small` flag.
- `make_region(part, image_size)`, `crop_template(img, region)` and `crop_window(img, region)`. The two crop functions return scaled crops.
- `to_scaled(region, pts)` and `to_full(region, pts)`, the coordinate maps. Plus `match_to_box(region, match_xy)`, which turns a `matchTemplate` hit (scaled window coordinates) back into a full-res box and its `(dx, dy)` shift from where it was expected.

**Rounding detail:** a 342 px side × 0.140 isn't a whole number. So the coordinate maps use the *actual* x and y scale (`new_size / old_size`) rather than `s` itself, which keeps round-trips exact instead of drifting by a pixel.

## Check
- **Round-trips:** full → scaled → full returns the same point within half a scaled pixel, for every part.
- **Clipping:** U4's box starts at y = 20, so its window clips at the top edge. The template offset and coordinate maps must still be right there.
- **Small parts:** a box with a short side under 48 px gets s = 1, and one under 16 px gets `too_small`.
- **Bad `parts.json`:** a duplicate name, a box outside the image, or a zero width each raise a clear error.
- **Shift recovery:** cut a dev image's part, shift it by a known (dx, dy), and `match_to_box` must recover that shift.

## Questions
1. **Search tolerance.** How far a part may have moved and still be found.
   - **Evidence:** your transplants shift by up to about 4 px and rotate up to 0.5°. Near the board edge, 0.5° moves a part about 6–7 px more, so up to roughly 11 px of drift.
   - **(a) Fixed 16 px.** Simple, but on a 12 MP phone photo (4000 px wide) the same camera wobble covers about 3× as many pixels.
   - **(b) 1.5% of the reference's long side.** That's 19 px here and 60 px at 4000 px, so it scales with the photo.

   I'd pick **(b)**. CP2 will show whether it's large enough.
2. **Template = the box only, with no surrounding board?** If the template included surrounding board, an empty footprint would still partly match, so missing parts would score higher. I'd keep it to the box only. The surrounding ring is used separately for `colour_distinct` in step 2.4.
3. **Where `parts.json` loading lives:** in `regions.py` as planned, or a new `cv/parts.py`? I'd use `regions.py`. It's about 30 lines and only regions use it. The roadmap's file list for `cv/` stays unchanged.

---

## 🧑 User

1. b 2. yes 3. regions.py

### 🤖 Claude

All three decisions are in. Before writing the code: if the reference window and the template were resized separately, rounding could give them slightly different scales. So the template is cut *from the scaled reference window*, which guarantees both use exactly the same scale.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\regions.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\regions.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 30
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_regions.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
        [120, 160,  82],
     ...   ...,
        [ 76,  99,  31],
        [ 75,  99,  34],
        [ 83, 107,  43]]], shape=(848, 1264, 3), dtype=uint8)
shift = (18, 18)

    @pytest.mark.parametrize("shift", [(0, 0), (10, -8), (-15, 12), (18, 18)])
    def test_known_shift_is_recovered(parts, reference, shift) -> None:
        dx, dy = shift
        moved = cv2.warpAffine(reference, np.float32([[1, 0, dx], [0, 1, dy]]), SIZE, borderMode=cv2.BORDER_REPLICATE)
        for region in make_regions(parts):
            scores = cv2.matchTemplate(crop_window(moved, region), crop_template(reference, region), cv2.TM_CCOEFF_NORMED)
            _, best, _, loc = cv2.minMaxLoc(scores)
            _, (fdx, fdy) = match_to_box(region, loc)
            # resolution of the search is one scaled pixel = 1/s full-res px
            assert abs(fdx - dx) <= 1 / region.sx + 1e-6, (region.name, fdx, dx)
>           assert abs(fdy - dy) <= 1 / region.sy + 1e-6, (region.name, fdy, dy)
E           AssertionError: ('UP', 7.148148148148148, 18)
E           assert 10.851851851851851 <= ((1 / 0.13989637305699482) + 1e-06)
E            +  where 10.851851851851851 = abs((7.148148148148148 - 18))
E            +  and   0.13989637305699482 = Region(part=Part(name='UP', box=(64, 186, 342, 348)), s=0.14035087719298245, window=(45, 167, 425, 553), scaled_size=(53, 54), sx=0.1394736842105263, sy=0.13989637305699482, template_rect=(3, 3, 48, 49), tolerance_px=19, too_small=False).sy

tests\test_regions.py:138: AssertionError
... (6 more lines)
```

</details>

### 🤖 Claude

Four failures. The clip test is probably my test's expectation, but the shift failures matter. UP (s = 0.14) recovered an 18 px shift as 7 px. Investigating before changing anything:

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\debug_shift.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\debug_shift.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\debug_shift.py"
```

<details><summary>result</summary>

```
corner region: Region(part=Part(name='corner', box=(5, 3, 60, 50)), s=0.96, window=(0, 0, 84, 72), scaled_size=(81, 69), sx=0.9642857142857143, sy=0.9583333333333334, template_rect=(5, 3, 58, 48), tolerance_px=19, too_small=False)

shift (10,-8)
  UP: s=0.140 pad_scaled=(3, 3) score_map=(6, 6) best=0.855 at (4, 2) -> shift (+7.2,-7.1)  1px=7.2
  U4: s=0.182 pad_scaled=(3, 3) score_map=(8, 8) best=0.923 at (5, 2) -> shift (+10.9,-5.5)  1px=5.5
  U2: s=0.247 pad_scaled=(5, 5) score_map=(10, 10) best=0.948 at (7, 3) -> shift (+8.1,-8.1)  1px=4.1
  L1: s=0.293 pad_scaled=(6, 6) score_map=(12, 12) best=0.974 at (9, 4) -> shift (+10.3,-6.8)  1px=3.4
  Y1: s=0.490 pad_scaled=(9, 9) score_map=(20, 20) best=0.996 at (14, 5) -> shift (+10.2,-8.1)  1px=2.0
  D3: s=0.571 pad_scaled=(11, 11) score_map=(23, 23) best=0.988 at (17, 6) -> shift (+10.5,-8.7)  1px=1.7

shift (-15,12)
  UP: s=0.140 pad_scaled=(3, 3) score_map=(6, 6) best=0.886 at (1, 5) -> shift (-14.3,+14.3)  1px=7.2
  U4: s=0.182 pad_scaled=(3, 3) score_map=(8, 8) best=0.930 at (0, 5) -> shift (-16.4,+11.0)  1px=5.5
  U2: s=0.247 pad_scaled=(5, 5) score_map=(10, 10) best=0.974 at (1, 8) -> shift (-16.3,+12.1)  1px=4.1
  L1: s=0.293 pad_scaled=(6, 6) score_map=(12, 12) best=0.892 at (2, 10) -> shift (-13.7,+13.7)  1px=3.4
  Y1: s=0.490 pad_scaled=(9, 9) score_map=(20, 20) best=0.973 at (2, 15) -> shift (-14.3,+12.2)  1px=2.0
  D3: s=0.571 pad_scaled=(11, 11) score_map=(23, 23) best=0.988 at (2, 18) -> shift (-15.7,+12.2)  1px=1.7

shift (18,18)
  UP: s=0.140 pad_scaled=(3, 3) score_map=(6, 6) best=0.571 at (5, 4) -> shift (+14.3,+7.1)  1px=7.2
  U4: s=0.182 pad_scaled=(3, 3) score_map=(8, 8) best=0.904 at (6, 6) -> shift (+16.4,+16.5)  1px=5.5
  U2: s=0.247 pad_scaled=(5, 5) score_map=(10, 10) best=0.887 at (9, 9) -> shift (+16.3,+16.1)  1px=4.1
  L1: s=0.293 pad_scaled=(6, 6) score_map=(12, 12) best=0.953 at (11, 11) -> shift (+17.1,+17.1)  1px=3.4
  Y1: s=0.490 pad_scaled=(9, 9) score_map=(20, 20) best=0.986 at (18, 18) -> shift (+18.4,+18.3)  1px=2.0
  D3: s=0.571 pad_scaled=(11, 11) score_map=(23, 23) best=0.988 at (21, 21) -> shift (+17.5,+17.4)  1px=1.7
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\scale_sweep.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\scale_sweep.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\scale_sweep.py"
```

<details><summary>result</summary>

```
target  32: worst present-part ZNCC over 5 shifts: UP=0.85  U4=0.79  U2=0.86  L1=0.78  Y1=0.93  D3=0.98
target  48: worst present-part ZNCC over 5 shifts: UP=0.57  U4=0.90  U2=0.89  L1=0.89  Y1=0.92  D3=0.99
target  64: worst present-part ZNCC over 5 shifts: UP=0.79  U4=0.89  U2=0.96  L1=0.96  Y1=0.96  D3=0.99
target  96: worst present-part ZNCC over 5 shifts: UP=0.91  U4=0.90  U2=0.94  L1=0.93  Y1=0.97  D3=1.00
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
...............................................................          [100%]
63 passed in 1.44s
```

</details>

### 🤖 Claude

Now recording the scale evidence under CP2:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Step 2.3 is done: all 63 tests pass. Along the way it turned up something important for CP2: at the planned 48 px scale, ZNCC alone could wrongly flag UP as missing.

**What changed**
- **[cv/config.py](cv/config.py):** adds `TARGET_SHORT_SIDE = 48`, `SEARCH_TOLERANCE_FRAC = 0.015` (your option b) and `TOO_SMALL_PX = 16`, each with its reasoning.
- **[cv/regions.py](cv/regions.py):**
  - Loading and validating `parts.json`, with the CP1 rules and clear error messages.
  - `part_scale`, and the search tolerance in pixels: 19 px at this reference size, 60 px at 4000 px.
  - The `Region` geometry: the template is the box only (your answer to question 2), and the search window is the box plus the tolerance, clipped at the image edges.
  - Scaled crops, coordinate maps both ways, and `match_to_box`, which turns a match position into a full-res box plus its (dx, dy) shift.
- **[tests/test_regions.py](tests/test_regions.py):** 31 new tests.

**Choices I made myself**
- **The template is cut from the scaled reference window** rather than resized on its own, so template and window always share exactly the same scale.
- **The coordinate maps use the actual x and y scales after rounding** rather than `s`, so round-trips are exact.
- **The shift is measured from the template's own rounded position**, so the reference matched against itself always gives exactly (0, 0).

**How I checked it**
- **Round-trips (the roadmap check):** exact to within 1e-9 in floating point, and within half a scaled pixel through whole pixels, for every part. This includes the window clipped at the image edge.
- **Crop sizes:** each crop has the promised size, and the template always fits inside its window.
- **Shift recovery:** known shifts up to 18 px are recovered to within one scaled pixel.
- **Self-match:** the reference matched against itself scores 1.0 with zero shift.
- **`parts.json`:** 10 kinds of broken file are each rejected with the right message.
- **I fixed two mistakes in my own tests:**
  - The clip test assumed s = 1 for a box whose short side is 50.
  - The first shift test used the real board, which mixed geometry with scoring behaviour. It now uses a smooth synthetic image, so it tests geometry only.

**Finding for ⛔ CP2 (now in the ROADMAP notes):** a *present* part that is only shifted, with nothing missing, scores this low at worst (5 shifts up to 18 px):

| Target short side | UP | U4 | U2 | L1 | Y1 | D3 |
|---|---|---|---|---|---|---|
| 32 | .85 | .79 | .86 | .78 | .93 | .98 |
| **48 (planned)** | **.57** | .90 | .89 | .89 | .92 | .99 |
| 64 | .79 | .89 | .96 | .96 | .96 | .99 |
| 96 | .91 | .90 | .94 | .93 | .97 | 1.00 |

At 48 px, UP, the large chip with many pins, scores 0.57 with nothing missing. Its pin spacing is close to one shrunk pixel, so a fractional-pixel shift changes how the pins blur together. That's close enough to the ~0.3 expected for missing parts to risk false alarms. Possible fixes are a larger target size, a light blur before matching, or sub-pixel search. That decision is yours at CP2; I left the target at 48.

**Suggested commit:** `step 2.3: cv/regions.py part scale, search windows, coordinate maps`

**Next:** step 2.4, `cv/score.py` (ZNCC, the HSV histogram and `colour_distinct`) and `tools/score_dump.py`. That produces the full present-vs-missing numbers for CP2.

---

## 🧑 User

what does target short side mean here?

### 🤖 Claude

**Target short side** is how many pixels the *shorter* edge of a part's box gets shrunk to before matching.

Every part is resized by its own scale factor:

```
s = min(1, TARGET_SHORT_SIDE / short side of the box)
```

**Example with the default of 48:**
- **UP** is 342×348 px. Its short side is 342, so s = 48/342 = 0.14, and UP is matched as a **48×49** thumbnail.
- **D3** is 196×84 px. Its short side is 84, so s = 48/84 = 0.57, and D3 becomes **112×48**.
- A small part of 40×30 px has a short side of 30, which is already under 48. So s = 1 and it isn't resized; small parts are never enlarged.

Whatever their size, all parts end up with about the same amount of detail: a short side of roughly 48 pixels.

**Why shrink at all**
- **Speed:** ZNCC slides the template across the search window, so fewer pixels means a faster match.
- **Robustness:** shrinking averages away camera noise, compression artefacts and tiny lighting differences, which shouldn't count as "different".
- **Consistency:** every part is judged at similar detail, so the cut-offs behave alike for a huge chip and a tiny diode.

**The trade-off in the CP2 table**
- **Too small a target (32):** fine detail that tells a part from empty board is averaged away. Present parts start looking like anything else, so U4 and L1 dropped to about 0.78.
- **48 for UP:** UP's pins are about one shrunk pixel apart. When the board shifts by a fraction of a pixel, the pins blur differently, and the thumbnail no longer matches the reference one (0.57).
- **Larger target (64–96):** more detail is kept, so shifts hurt less, but matching is slower and more sensitive to noise.

So the 32, 48, 64 and 96 rows show how well a part that's present, just shifted a little, still matches at each thumbnail size. Higher is better, since all those parts are present. CP2 picks the size, or a blur or other fix, that keeps present parts high while missing ones still score low.

---

## 🧑 User

how much time does it takes for ZNCC to process each target short side

### 🤖 Claude

I'll measure it rather than guess. Per photo, the work for each part is: crop its search window, shrink it, and run `matchTemplate` with the reference template (which is prepared once in advance). I'll time that for all 6 parts at each target size, plus full resolution (no shrinking) as a baseline.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\time_zncc.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\time_zncc.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\time_zncc.py"
```

<details><summary>result</summary>

```
OpenCV 5.1.0, 8 threads; median / p95 over 200 runs, all 6 parts

  target |        1264x848 (dev images) |        4000x2683 (12 MP photo)
      32 |    2.02 ms  (p95   2.89)     9408 px |    14.23 ms  (p95   15.32)      9408 px
      48 |    2.83 ms  (p95   3.62)    21168 px |    14.28 ms  (p95   16.18)     21168 px
      64 |    4.15 ms  (p95   4.97)    37504 px |    14.73 ms  (p95   16.13)     37504 px
      96 |    7.20 ms  (p95   7.91)    79536 px |    19.06 ms  (p95   26.31)     84576 px
full-res |   21.58 ms  (p95  30.99)   323828 px |   202.46 ms  (p95  276.68)   3241506 px

px = total template pixels over the 6 parts
```

</details>

### 🤖 Claude

ZNCC takes **about 3–20 ms per photo for all 6 parts at every target size from 32 to 96.** Speed won't decide the target size; accuracy will.

I timed it on your laptop: median of 200 runs, all 6 parts per photo. Each part's search window is cut from the test photo, shrunk, and matched against the reference template, which is prepared once at calibration. I ran it on the dev images and on a simulated 12 MP phone photo.

| Target short side | 1264×848 (dev images) | 4000×2683 (12 MP photo) |
|---|---|---|
| 32 | **2.0 ms** | 14.2 ms |
| 48 | **2.8 ms** | 14.3 ms |
| 64 | **4.2 ms** | 14.7 ms |
| 96 | **7.2 ms** | 19.1 ms |
| full-res (no shrinking) | 21.6 ms | **202 ms** |

**What the numbers say**
- **Going from 48 to 64 or 96 costs only a few milliseconds.** On the dev images 96 takes about 2.5× as long as 48, but that's still only 7 ms.
- **On a 12 MP photo, 32–64 all take about 14 ms.** At that size the time is mostly spent shrinking the large search windows, not matching.
- **Shrinking is worth it.** Matching at full resolution takes 202 ms per photo on a 12 MP image, 10–14× slower. With 3 photos and calibration's ~20 jittered copies per part, that would add up.
- **For scale:** just decoding one 12 MP JPEG usually takes around 100–200 ms. ZNCC at any target size is a small share of the total time per photo.

**For CP2:** you can choose 64 or 96 if the accuracy numbers favour them; the cost is a few milliseconds. The earlier table pointed that way, since UP scored 0.57 at 48 but 0.79 at 64 and 0.91 at 96. The full present-vs-missing numbers from step 2.4 will settle it.

The script is at `C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\time_zncc.py`. If you want this timing as evidence in the repo, I can fold it into `tools/score_dump.py` in step 2.4.

---

## 🧑 User

96 works as 19 ms is not much, and it saves the most details for more accurate ZNCC scores.

yes put the timing as evidence in the repo, I can fold it into tools/score_dump.py in step 2.4.

### 🤖 Claude

You've chosen 96. It replaces the 48 in locked decision 7, so I'll update the config, CLAUDE.md and the tests that assumed 48. The timing will go into `tools/score_dump.py` in step 2.4.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
Exit code 1
__________________ test_scaled_template_short_side_is_target __________________

parts = PartsFile(reference='reference.webp', image_size=(1264, 848), parts=(Part(name='UP', box=(64, 186, 342, 348)), Part(na...me='L1', box=(592, 42, 178, 164)), Part(name='Y1', box=(619, 268, 226, 98)), Part(name='D3', box=(630, 646, 196, 84))))

    def test_scaled_template_short_side_is_target(parts) -> None:
        for region in make_regions(parts):
            _, _, tw, th = region.template_rect
>           assert min(tw, th) in (config.TARGET_SHORT_SIDE - 1, config.TARGET_SHORT_SIDE, config.TARGET_SHORT_SIDE + 1)
E           assert 84 in (95, 96, 97)
E            +  where 84 = min(196, 84)

tests\test_regions.py:67: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_regions.py::test_scaled_template_short_side_is_target - ass...
1 failed, 62 passed in 1.72s
```

</details>

### 🤖 Claude

That failure is correct behaviour: D3's short side is 84 px, under 96, so it isn't shrunk (s = 1). The test should expect `min(target, short side)`:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

**🔧 PowerShell**

```
.\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 5
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
...............................................................          [100%]
63 passed in 1.37s
```

</details>

### 🤖 Claude

All 63 tests pass. Logging your choice as Decision 7 in AI_COLLAB, with both tables as evidence:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 PowerShell**

```
git status --short
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
M AI_COLLAB.md
 M CLAUDE.md
 M cv/config.py
?? cv/regions.py
?? tests/test_regions.py
```

</details>

### 🤖 Claude

The target short side is now **96**, and all 63 tests pass. Nothing is committed yet.

**What changed**
- **[cv/config.py](cv/config.py):** `TARGET_SHORT_SIDE = 96`. The comment explains why: UP scored 0.57 at 48, every present part stays at 0.90 or above at 96, and ZNCC takes about 19 ms per 12 MP photo.
- **[CLAUDE.md](CLAUDE.md):** locked decision 7 now says `s = min(1, 96 / short_side)` and points to AI_COLLAB decision 7. You approved changing this locked number.
- **[tests/test_regions.py](tests/test_regions.py):** the tests read the target from the config instead of hardcoding 48. One test failure caught real behaviour I'd missed: D3's short side is 84 px, under 96, so at this target **D3 isn't shrunk at all**. The test now expects `min(target, short side)`.
- **[AI_COLLAB.md](AI_COLLAB.md):** added Decision 7. I'd planned 48; you chose 96. It includes both evidence tables (present-part ZNCC per target size, and timing) and Chat excerpt 7.
- **ROADMAP.md:**
  - 2.3 is ticked off and shows the new formula.
  - The 2.4 check now includes timing per target size at dev and 12 MP size, so `tools/score_dump.py` re-measures it in the repo.
  - The CP2 note records that the scale was chosen early, and that CP2 still confirms it against the present-vs-missing numbers.

**Effect of 96 on your parts**
- **UP, U4, U2, L1 and Y1** still shrink; UP, for example, becomes a 96×98 thumbnail.
- **D3 (84 px short side)** now runs at full resolution.

**Suggested commits:**
1. `step 2.3: cv/regions.py part scale, search windows, coordinate maps`
2. `decision 7: target short side 96 (UP aliased at 48)`

The second covers config, CLAUDE.md and AI_COLLAB. Or put both in one commit, since the 96 change is small.

**Next:** step 2.4, `cv/score.py` and `tools/score_dump.py`, including the timing table.

---

## 🧑 User

put both in one commit and push

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell**

```
git add AI_COLLAB.md CLAUDE.md cv/config.py cv/regions.py tests/test_regions.py; git commit -q -F "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt"; git push origin main; git log --oneline -2; git status --short
```

<details><summary>result</summary>

```
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/regions.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_regions.py', LF will be replaced by CRLF the next time Git touches it
To https://github.com/Anujamk/Task_B_PCB-inspector.git
   204a576..8de5fae  main -> main
8de5fae step 2.3: cv/regions.py part scale, search windows, coordinate maps
204a576 step 2.2: cv/align.py resize-only alignment with sanity checks
```

</details>

### 🤖 Claude

I committed step 2.3 and the switch to a 96 px target in one commit, `8de5fae`, and pushed it to `main`. The working tree is clean.

The commit has:
- `cv/regions.py` and its 31 tests in `tests/test_regions.py`;
- `TARGET_SHORT_SIDE = 96` in `cv/config.py`;
- the updated CLAUDE.md decision 7;
- AI_COLLAB Decision 7 with both evidence tables.

**Next:** step 2.4, `cv/score.py` (ZNCC, the HSV histogram and `colour_distinct`) and `tools/score_dump.py` (present-vs-missing numbers plus the timing table). Say go and I'll post the plan.

---

## 🧑 User

go

### 🤖 Claude

# Plan for step 2.4: `cv/score.py` + `tools/score_dump.py`

## `cv/score.py`
Scoring is split into a one-time **prepare** step from the reference and a fast **score** step per test photo. That way the reference work happens once, and calibration in step 2.5 can reuse it.

**`prepare_part(reference, region) -> PartModel`** (once per part):
- the template crop, from `regions.crop_template`;
- the reference histogram of the box;
- `colour_distinct` (explained below).

**`score_part(model, aligned_test) -> PartScore`** (per part, per photo):
- **ZNCC:** `matchTemplate(TM_CCOEFF_NORMED)` of the template inside the part's scaled search window. It reports:
  - the best score;
  - the `(dx, dy)` shift in full-res pixels, via `match_to_box`;
  - **`at_edge`:** whether the best match sits on the border of the search range. That means the part may have drifted further than the tolerance, and it feeds the board quality warning in step 2.6.
- **Histogram:** HSV histogram of the test box at the **expected position** (locked decision 3), compared with the reference using the Bhattacharyya distance: 0 = same, 1 = completely different.
  - **Strongly coloured pixels** (saturation ≥ 40/255): a 2D hue × saturation histogram, 18 × 4 bins.
  - **Greyish pixels** (black chip bodies, silver solder, white silkscreen): hue is meaningless for these, so they're binned by brightness (V) into 8 bins.
  - Both parts go in one vector, normalised to sum to 1.
- **`colour_distinct`** (computed once, from the reference): the histogram of the box compared with a **ring around it** (width = 25% of the box's short side, clipped to the image). If the distance is above 0.5, the part's colours differ from the surrounding board. Fusion needs this: when a colour-distinct part is missing, its colour histogram has to change.

`score_image(models, test)` scores all parts of one photo. All thresholds and bin counts go in `cv/config.py`.

## `tools/score_dump.py`
```
python tools/score_dump.py data/dev/test_board_1 [--timing] [--csv out.csv]
```
1. **Per image:** one row per part with `zncc`, `hist`, the label (P/M) and `at_edge`.
2. **Separation summary per part:** the lowest ZNCC among photos where the part is present vs the highest where it's missing, so the gap is visible at a glance. Split by source (`gemini`, `perturbed`, `transplant`), with the same for the histogram, plus each part's `colour_distinct`.
3. **`--timing`:** the ZNCC timing table for target sizes 32, 48, 64, 96 and full resolution, at dev size and 12 MP. This is the evidence for decision 7.

## Check
- **`tests/test_score.py`:**
  - The reference against itself gives ZNCC 1 and histogram 0.
  - A shifted reference gives high ZNCC and the right shift.
  - A part painted over with board colour gives low ZNCC and a changed histogram.
  - A red block on green board is `colour_distinct`; a green block on green board isn't.
  - A shift beyond the tolerance sets `at_edge`.
  - Histogram vectors sum to 1.
- **The roadmap check:** run `tools/score_dump.py` on board #1 → ⛔ **CP2**.

## Questions
1. **ZNCC in grayscale or colour?** I'd use **grayscale**. ZNCC should judge shape and structure, and colour is the histogram's job, so mixing it in would count the same evidence twice. Grayscale is also about 3× faster.
2. **Starting values:** histogram bins (18 × 4 for coloured pixels, 8 brightness bins for greyish ones, greyish meaning saturation < 40), ring width (25% of the short side) and the `colour_distinct` threshold (0.5). Are these OK as starting points? CP2 and CP3 tune them against the numbers.

---

## 🧑 User

1. grayscale 2. yes use them as starting values and we'll tune them based on the results

---

_[Context compacted here: the automatic summary is omitted.]_

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
1	"""All tunable numbers for the CV core live here, so they can be found, explained
2	and changed in one place instead of being scattered through the code."""
3	
4	# --- Image loading / display (cv/io.py) ---------------------------------------
5	
6	# Long side of the browser display copy. Keeps the annotation canvas sharp on a
7	# laptop screen without sending a 12 MP photo to the browser. Boxes are always
8	# stored in full-resolution pixels; the display scale maps between the two.
9	DISPLAY_MAX_SIDE = 1600
10	
11	# JPEG quality of the display copy (display.jpg). Only for viewing, never scored.
12	DISPLAY_JPEG_QUALITY = 90
13	
14	# --- Alignment (cv/align.py) ------------------------------------------------------
15	
16	# Max relative difference between test and reference aspect ratios that is
17	# resized silently. Phones and editors round sizes by a few pixels; beyond this
18	# the resize visibly stretches parts, so the result carries a warning.
19	ASPECT_TOLERANCE = 0.02
20	
21	# --- Part regions (cv/regions.py) ---------------------------------------------------
22	
23	# Each part is scaled so its short side is this many pixels: s = min(1, 96 / short_side).
24	# Large parts shrink (fewer pixels = faster, noise is averaged out); small parts
25	# are never enlarged. 96 chosen over 32/48/64 (AI_COLLAB decision 7): at 48 the
... (14 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\data\dev\test_board_1\labels.json`

<details><summary>result</summary>

```
1	{
2	  "complete_01.webp": {"missing": [], "source": "perturbed"},
3	  "missing_L1_U2.webp": {"missing": ["L1", "U2"], "source": "gemini"},
4	  "missing_Y1_D3.webp": {"missing": ["Y1", "D3"], "source": "gemini"},
5	  "missing_UP_Y1_D3_lighting_changes.webp": {"missing": ["UP", "Y1", "D3"], "source": "gemini"},
6	  "tp_01_UP.webp": {"missing": ["UP"], "source": "transplant", "seed": 100, "rot": 0.33, "shift": [-1.7, -3.7]},
7	  "tp_02_U2.webp": {"missing": ["U2"], "source": "transplant", "seed": 101, "rot": 0.44, "shift": [2.3, 0.7]},
8	  "tp_03_L1.webp": {"missing": ["L1"], "source": "transplant", "seed": 102, "rot": -0.34, "shift": [2.6, -1.6]},
9	  "tp_04_Y1.webp": {"missing": ["Y1"], "source": "transplant", "seed": 103, "rot": -0.19, "shift": [-2.5, 2.9]},
10	  "tp_05_D3.webp": {"missing": ["D3"], "source": "transplant", "seed": 104, "rot": 0.34, "shift": [-2.3, -3.0]},
11	  "tp_06_UP_L1.webp": {"missing": ["UP", "L1"], "source": "transplant", "seed": 105, "rot": 0.14, "shift": [-3.2, 0.1]},
12	  "tp_07_U2_D3.webp": {"missing": ["U2", "D3"], "source": "transplant", "seed": 106, "rot": 0.48, "shift": [-3.0, -0.3]},
13	  "tp_08_L1_Y1.webp": {"missing": ["L1", "Y1"], "source": "transplant", "seed": 107, "rot": 0.15, "shift": [0.0, 1.9]},
14	  "tp_09_UP_U2_D3.webp": {"missing": ["UP", "U2", "D3"], "source": "transplant", "seed": 108, "rot": 0.36, "shift": [-3.1, -1.2]},
15	  "tp_10_L1_U2_Y1_D3.webp": {"missing": ["L1", "U2", "Y1", "D3"], "source": "transplant", "seed": 109, "rot": 0.04, "shift": [2.0, -1.3]},
16	  "tp_11_UP_U2_L1_Y1_D3.webp": {"missing": ["UP", "U2", "L1", "Y1", "D3"], "source": "transplant", "seed": 110, "rot": 0.43, "shift": [1.7, 0.0]},
17	  "complete_02.webp": {"missing": [], "source": "perturbed", "seed": 200, "rot": 0.15, "shift": [-3.8, -2.6]},
18	  "complete_03.webp": {"missing": [], "source": "perturbed", "seed": 201, "rot": 0.49, "shift": [-0.1, 0.7]},
19	  "tp_12_U4.webp": {"missing": ["U4"], "source": "transplant", "seed": 112, "rot": -0.38, "shift": [2.4, -3.9]}
20	}
21
```

</details>

**🔧 Glob**

`tools/*`

<details><summary>result</summary>

```
tools\.gitkeep
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Small addition to regions.py so the timing table can build regions at other target sizes:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\regions.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\score.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 PowerShell** — Run the test suite

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 30
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_score.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
.......................................................................F [ 98%]
.                                                                        [100%]
================================== FAILURES ===================================
___________ test_at_edge_flags_drift_beyond_tolerance[shift1-True] ____________

shift = (40, 0), edge = True

    @pytest.mark.parametrize("shift, edge", [((5, 3), False), ((40, 0), True), ((0, -40), True)])
    def test_at_edge_flags_drift_beyond_tolerance(shift, edge) -> None:
        ref = with_chip(board(0))
        model = prepare_part(ref, make_region(Part("chip", CHIP), SIZE))  # tolerance 19 px
        sc = score_part(model, shift_image(ref, *shift))
>       assert sc.at_edge is edge, (shift, sc)
E       AssertionError: ((40, 0), PartScore(name='chip', zncc=0.7502223253250122, shift=(10.0, 0.0), box=(310.0, 250.0, 120.0, 80.0), at_edge=False, hist=0.16086021966980932))
E       assert False is True
E        +  where False = PartScore(name='chip', zncc=0.7502223253250122, shift=(10.0, 0.0), box=(310.0, 250.0, 120.0, 80.0), at_edge=False, hist=0.16086021966980932).at_edge

tests\test_score.py:139: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_score.py::test_at_edge_flags_drift_beyond_tolerance[shift1-True]
1 failed, 72 passed in 4.37s
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 PowerShell** — Rerun the test suite

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
    @pytest.mark.parametrize("shift, edge", [((5, 3), False), ((40, 0), True), ((0, -40), True)])
    def test_at_edge_flags_drift_beyond_tolerance(shift, edge) -> None:
        ref = with_chip(board(0))
        model = prepare_part(ref, make_region(Part("chip", CHIP), SIZE))  # tolerance 19 px
        sc = score_part(model, shift_image(ref, *shift))
>       assert sc.at_edge is edge, (shift, sc)
E       AssertionError: ((40, 0), PartScore(name='chip', zncc=0.6896219849586487, shift=(10.0, 0.0), box=(310.0, 250.0, 120.0, 80.0), at_edge=False, hist=0.16130918146335962))
E       assert False is True
E        +  where False = PartScore(name='chip', zncc=0.6896219849586487, shift=(10.0, 0.0), box=(310.0, 250.0, 120.0, 80.0), at_edge=False, hist=0.16130918146335962).at_edge

tests\test_score.py:142: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_score.py::test_at_edge_flags_drift_beyond_tolerance[shift1-True]
1 failed, 72 passed in 2.42s
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 PowerShell** — Rerun the test suite

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
........................................................................ [ 98%]
.                                                                        [100%]
73 passed in 2.28s
```

</details>

### 🤖 Claude

The pin-1 dot didn't fix it, so its comment is now misleading. Removing it:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now the dump tool:

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\score_dump.py`

**🔧 PowerShell** — Run the score dump on board 1 with timing

```
.venv\Scripts\python.exe tools\score_dump.py data\dev\test_board_1 --timing
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tools\score_dump.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
== Per image ==

complete_01.webp  [perturbed]
  part  lbl   zncc   hist     dx     dy  edge
  UP    P    0.878  0.432    0.0    0.0  
  U4    P    0.953  0.368    2.8   -5.5  
  U2    P    0.979  0.225    4.0    0.0  
  L1    P    0.964  0.267    1.7   -3.4  
  Y1    P    0.959  0.200    3.1   -3.1  
  D3    P    0.985  0.352    5.0   -2.0  

missing_L1_U2.webp  [gemini]
  part  lbl   zncc   hist     dx     dy  edge
  UP    P    0.998  0.053    0.0    0.0  
  U4    P    0.998  0.058    0.0    0.0  
  U2    M    0.727  0.450    0.0    0.0  
  L1    M    0.416  0.755    0.0    0.0  
  Y1    P    0.984  0.100    0.0    0.0  
  D3    P    0.995  0.069    0.0    0.0  

missing_Y1_D3.webp  [gemini]
  part  lbl   zncc   hist     dx     dy  edge
  UP    P    0.998  0.206    0.0    0.0  
  U4    P    0.998  0.186    0.0    0.0  
  U2    P    0.998  0.084    0.0    0.0  
... (168 more lines)
```

</details>

**🔧 PowerShell** — Rerun tests after removing the dot

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 3
```

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
........................................................................ [ 98%]
.                                                                        [100%]
73 passed in 1.98s
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Step 2.4 is done: every part separates on ZNCC alone on board #1, and I've stopped at ⛔ CP2 for your decisions. All 73 tests pass, and I ticked 2.4 in ROADMAP.md.

## What changed
- **[cv/score.py](cv/score.py)** (new):
  - Matching runs in grayscale. For each part it gives the best score, the shift in full-res pixels, and `at_edge`. A window that's clipped at the image border doesn't count as an edge hit.
  - The histogram is compared at the expected position.
  - `colour_distinct` compares the part with a ring of board around it on the full-res reference.
  - The reference work happens once per part, so step 2.5 can reuse it.
- **[cv/config.py](cv/config.py):** the starting values you approved.
- **[cv/regions.py](cv/regions.py):** `make_region` and `make_regions` take an optional `target` size, used only by the timing table. Existing callers are unaffected.
- **[tests/test_score.py](tests/test_score.py):** 10 new tests.
- **[tools/score_dump.py](tools/score_dump.py):** run `python tools/score_dump.py data/dev/test_board_1 [--timing] [--csv out.csv]`.

**Choices I made myself:**
- The histogram is computed on the scaled box, the same pixels ZNCC sees.
- An empty histogram counts as completely different (distance 1.0).
- A flat patch scores as "no match" (-1).

**Finding from the tests:** on a chip with a perfectly regular pin row, a 40 px drift matched the next pin over instead of running to the window edge, so `at_edge` didn't fire. A present part still scores as present, so detection isn't affected, but its reported shift can be off by one pin spacing. The `at_edge` test now uses a non-repeating texture.

## ⛔ CP2: the numbers

| part | present min ZNCC | missing max ZNCC | gap | hist: present max / missing min | colour_distinct (ring distance) |
|---|---|---|---|---|---|
| UP | 0.813 | 0.766 | **0.047** | 0.43 / 0.55 | yes (0.59) |
| U4 | 0.878 | 0.611 | 0.268 | **0.80 / 0.74** | yes (0.65) |
| U2 | 0.953 | 0.727 | 0.225 | 0.42 / 0.44 | **no** (0.44) |
| L1 | 0.941 | 0.416 | 0.525 | 0.52 / 0.71 | yes (0.77) |
| Y1 | 0.956 | 0.449 | 0.507 | 0.22 / 0.51 | yes (0.67) |
| D3 | 0.981 | 0.752 | 0.229 | 0.35 / 0.61 | yes (0.70) |

1. **Present and missing separate for every part, but not at "≈0.8+ vs ≈0.3".**
   - Missing parts score 0.38–0.77, because the solder pads and silkscreen left behind still match the template.
   - So a single global cut-off won't work. With one number for all parts, U2/D3 missing (0.75) would sit above UP present (0.81) only if it were set at about 0.77–0.80. Per-part calibration in step 2.5 is clearly needed.
   - **Tightest case: UP**, with a gap of 0.047. That's UP missing in the Gemini lighting-change photo (0.766) against UP present in tp_04 (0.813).
2. **The hard case, U2 in `tp_07`, is fine:** 0.714 against a lowest present score of 0.953.
3. **The histogram changes no verdict on this board.** The lowest present ZNCC is 0.81, so with per-part cut-offs no present part ever needs clearing.
   - It reacts strongly to lighting: present U4 reaches 0.80 in the lighting photo, higher than missing U4 (0.74).
   - If "histogram unchanged" means a distance below about 0.45, no missing part would be wrongly cleared here. The lowest missing value for a colour-distinct part is Y1 at 0.51, and U2 isn't colour-distinct, so the histogram can never clear it.
4. **No match landed on the search-window edge.** The largest shift was 8.3 px (U4 in tp_07), well inside the 19 px tolerance.
5. **U4 still rests on a single missing case.**

**Timing, re-measured in grayscale** (ms per photo, all 6 parts):

| target | 1264×848 | 4000×2684 |
|---|---|---|
| 32 | 1.7 | 13.7 |
| 48 | 2.1 | 14.1 |
| 64 | 2.5 | 13.9 |
| **96** | **3.4** | **15.4** |
| full-res | 6.8 | 75.0 |

The table in AI_COLLAB decision 7 (7.2 / 19.1 ms at 96) was measured on colour images. Grayscale is about 2× faster at 96 and about 3× faster at full resolution. Target 96 still holds: every present part scores at least 0.81, which is more than 48 gives UP.

## Decisions for you
1. **Keep 96?** The numbers support it.
2. **The histogram, now or later?** It's locked as the second score and can only clear a part. On this board it never changes a verdict and is easily moved by lighting. The options are:
   - keep it in the fusion as specified, with a strict "unchanged" cut-off;
   - compute and show it, but leave it out of the verdict until a board needs it.
3. **Update the timing table in AI_COLLAB decision 7 to the grayscale numbers,** or add them as a second row?

Suggested commit: `step 2.4: cv/score.py ZNCC + HSV histogram + colour_distinct, tools/score_dump.py`

Next is step 2.5 (`cv/calibrate.py`). At that step I'll also raise that the planned inpainted "fake missing" margin may make missing parts too easy to detect.

---

## 🧑 User

explain how colour_distinct works.
why is the gap between ZNCC scored of UP so less?
explain this to me: No match landed on the search-window edge. The largest shift was 8.3 px (U4 in tp_07), well inside the 19 px tolerance.

### 🤖 Claude

## How `colour_distinct` works

It answers one question, once per part, on the reference: **would this part's colours disappear if it went missing?**

1. **Take the part's box** (UP is 342×348 px).
2. **Take a ring of board around it.** The ring is 25% of the box's short side wide, which is about 86 px for UP, and it's clipped at the image border. This ring stands in for "what the board looks like where there's no part".
3. **Build the same HSV histogram for both:**
   - strongly coloured pixels go into hue × saturation bins;
   - greyish pixels go into brightness bins.
4. **Compare the two histograms with the Bhattacharyya distance.** 0 means the colours are the same, 1 means they don't overlap at all.
5. **If the distance is above 0.5, the part is `colour_distinct`.**

**Why fusion needs it.** The histogram may only clear a part whose ZNCC is low, and only if the box's colours are unchanged. That argument holds only when a missing part *would* change the colours:
- **Distinct part** (L1 at 0.77, a component in a colour unlike the board): if it were gone, the box would turn board-coloured and the histogram would jump. An unchanged histogram is real evidence that it's still there.
- **Non-distinct part** (U2 at 0.44): its colours are already close to its surroundings, so an empty footprint would give much the same histogram. An unchanged histogram proves nothing, so fusion doesn't let the histogram clear it.

**Caveat:** the ring stands in for the empty footprint, but it isn't one. A removed part leaves pads and silkscreen behind, and the ring may contain neighbouring parts. It's an approximation, and its threshold (0.5) is one of the starting values we said we'd tune.

## Why UP's gap is so small (0.047)

The two ends of the gap come from different photos and have different causes.

**The present side is low (0.813 in tp_04).** UP's scores when present:
- Gemini photos (no perturbation): 0.998
- perturbed and transplant photos: 0.81–0.97

The other parts lose only about 0.02–0.05 under the same perturbation, but UP loses up to 0.19. UP has a fine, regular pin row, and even after shrinking to 96 px each pin is only a pixel or two wide. A small rotation, a sub-pixel shift or a little blur moves the pins relative to the pixel grid. That changes the grayscale pattern far more than it does for a smooth part like D3. It's the same effect as the 48 px aliasing at step 2.3, just weaker at 96.

**The missing side is high (0.766 in the Gemini lighting photo).** Without the chip, UP's box still contains a large grid of solder pads and the silkscreen outline. Those match much of the template's structure. In the Gemini photos there's no perturbation, so the leftover pads line up exactly with the reference, and that pushes the score up. In the perturbed transplants, missing UP scores 0.62–0.69.

So the tightest pair is the hardest combination: a present UP with every perturbation applied, against a missing UP with none applied. A fixed cut-off would have to sit inside a 0.05 window. That's why per-part calibration in step 2.5 matters: its jittered copies will show how far UP's present score can drop on its own. If real photos turn out to be noisier than the perturbations, UP is the part most likely to need the reliability flag or feature-based alignment.

## The "no match on the search-window edge" line

**What the search does.** For every part, ZNCC slides the template inside a **search window**. The window is the box plus 19 px on every side, which is 1.5% of the 1264 px long side. The best position gives the score, and its offset from where the part should be gives the **shift (dx, dy)**.

**What "at the edge" would mean.** Suppose the best position were right at the window's limit, a full 19 px off. Then the part may really sit further away, outside the window. The score would be an underestimate, and a present part could look missing only because we didn't search far enough. That's what `at_edge` flags, and step 2.6 will use it for the board-quality warning ("photo moved too much").

**What we saw.**
- No part, present or missing, had its best match at the limit.
- The largest offset was 8.3 px (U4 in tp_07), less than half of the 19 px allowed.
- That fits how the test photos were made: shifts up to about 4 px plus rotations up to 0.5°, which together move parts far from the centre by a few more pixels.

So the tolerance is large enough for this data with room to spare.

**Note on the shift values.** They come in steps: 3.6 px for UP and about 2.8 px for U4. Matching runs on the shrunk image, and one shrunk pixel is 1/s full-res pixels (342/96 ≈ 3.6 for UP). So 8.3 px means 3 shrunk pixels for U4. The shift is only as accurate as one shrunk pixel, which is fine for finding the part but not for precise measurement.

---

## 🧑 User

is the histogram reliable? the colour distinct of U4 says yes but the histograms present is higher than the missing

### 🤖 Claude

Let me check which half of the histogram makes U4 jump in the lighting photo before answering.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_probe.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_probe.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Split histogram distance into colour and grey halves

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_probe.py
```

<details><summary>result</summary>

```
missing_UP_Y1_D3_lighting_changes.webp     U4: total 0.80 | colour-only 0.80 | grey-only 0.60 | grey share ref 0.77 test 0.12
    V bins ref  [0.02 0.29 0.31 0.02 0.03 0.04 0.04 0.03]
    V bins test [0.   0.   0.   0.   0.02 0.03 0.03 0.03]
missing_UP_Y1_D3_lighting_changes.webp     L1: total 0.52 | colour-only 0.81 | grey-only 0.21 | grey share ref 0.81 test 0.53
    V bins ref  [0.04 0.11 0.39 0.22 0.01 0.01 0.01 0.01]
    V bins test [0.01 0.02 0.4  0.06 0.01 0.01 0.01 0.01]
missing_UP_Y1_D3_lighting_changes.webp     U2: total 0.42 | colour-only 0.54 | grey-only 0.14 | grey share ref 0.43 test 0.40
    V bins ref  [0.   0.23 0.03 0.02 0.04 0.04 0.03 0.05]
    V bins test [0.   0.26 0.01 0.01 0.02 0.03 0.03 0.05]
tp_12_U4.webp                              U4: total 0.74 | colour-only 0.56 | grey-only 0.72 | grey share ref 0.77 test 0.10
    V bins ref  [0.02 0.29 0.31 0.02 0.03 0.04 0.04 0.03]
    V bins test [0.   0.   0.   0.01 0.02 0.03 0.03 0.01]
complete_01.webp                           U4: total 0.37 | colour-only 0.30 | grey-only 0.39 | grey share ref 0.77 test 0.76
    V bins ref  [0.02 0.29 0.31 0.02 0.03 0.04 0.04 0.03]
    V bins test [0.01 0.58 0.02 0.02 0.03 0.04 0.03 0.02]
```

</details>

### 🤖 Claude

No, not as it's built now. On U4 it can't tell a lighting change from a missing part. `colour_distinct` isn't what's wrong, though; the histogram's grey/colour split is.

## `colour_distinct` and this result don't contradict each other

`colour_distinct = yes` makes one promise: **if U4 goes missing, its histogram will change.** It does: 0.74 in tp_12_U4.

It makes no promise that a **present** U4 keeps the same histogram. That second property is what failed: present U4 scores 0.80 in the lighting photo.

## Why present U4 jumps to 0.80

I split the distance into its two halves:

| photo | U4 | total | coloured half only | grey half only | share of grey pixels (ref → test) |
|---|---|---|---|---|---|
| complete_01 (perturbed) | present | 0.37 | 0.30 | 0.39 | 0.77 → 0.76 |
| lighting photo | **present** | **0.80** | 0.80 | 0.60 | **0.77 → 0.12** |
| tp_12_U4 | **missing** | 0.74 | 0.56 | 0.72 | 0.77 → 0.10 |

**Cause 1: dark pixels switch halves.** U4's body is dark: 77% of its pixels count as greyish in the reference. In the lighting photo only 12% do.
- Saturation is computed as (max − min) / max. For a dark pixel, max is small, so a slight tint from the new lighting pushes saturation over 40.
- The dark body then moves from the grey brightness bins into the hue bins, so the histogram looks entirely different.
- That's the same signature as a missing U4 (0.77 → 0.10). Present-under-new-lighting and missing look alike.

**Cause 2: brightness bins are sensitive to exposure.**
- Even in complete_01, U4's dark pixels sit in two neighbouring brightness bins (0.29 and 0.31). A small exposure change moves almost all of them into one bin (0.58).
- That alone gives a present part a distance of 0.37.
- Each bin spans 32 brightness levels. A part whose pixels sit near a bin edge jumps when the exposure changes slightly.

L1 shows a milder version of both: 0.52 in the lighting photo, with the grey share dropping from 0.81 to 0.53.

## Does it break anything right now?

**Not on this board**, because of how fusion uses the histogram:
- The histogram is only consulted when ZNCC is low, and it can only **clear** a part.
- Present U4 in the lighting photo has ZNCC 0.997, so its histogram is never looked at.
- For the histogram to cause a wrong verdict, a **missing** part would need a **low** histogram distance. The lowest missing value here is 0.44 (U2, which can't be cleared anyway), so no missing part would be wrongly cleared.

**But it's weak exactly when it's needed.** The histogram exists to rescue a present part whose ZNCC dropped, typically through lighting or blur. Under a lighting change, the histogram jumps too, so it would fail to rescue. It's safe, but in its current form it adds almost nothing.

## Options (CP2, your call)

1. **Fix how pixels are split, then re-measure. This is what I'd do.**
   - Decide "greyish" by colourfulness (max − min of B, G, R) instead of saturation. Dark pixels then stay in the grey half under a tint.
   - Make the brightness bins insensitive to exposure: fewer bins, or brightness taken relative to the box's median.
   - It's a small change to `hsv_histogram`. I'd re-run score_dump and show the same table, and if present U4 drops well below 0.74, the histogram earns its place.
   - One caveat: locked decision 3 says "low-saturation pixels binned by brightness". Using colourfulness instead of saturation is a small change to that decision, so it needs your OK.
2. **Keep it computed and shown in Details, but leave it out of the verdict** until a board shows it's needed. Fusion then becomes ZNCC-only for now.
3. **Keep it as is in fusion with a strict cut-off** (cleared only below about 0.3). It's safe but rarely helps.

---

## 🧑 User

i want you to try option one and give me the results

### 🤖 Claude

I'll run it as an experiment in a scratchpad script first, comparing variants side by side without touching `cv/`, so you can choose what goes in.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_variants.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_variants.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Compare histogram variants on board 1

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_variants.py
```

<details><summary>result</summary>

```
== A  current: sat>=40, 8 V bins ==
  part   P max (img)           M min  margin  P light   ring distinct  grey share ref
  UP      0.43 complete_01.we   0.55    0.12     -     0.60 yes      0.74
  U4      0.80 missing_UP_Y1_   0.74   -0.06     0.80   0.65 yes      0.77
  U2      0.42 missing_UP_Y1_   0.45    0.03     0.42   0.43 no       0.43
  L1      0.52 missing_UP_Y1_   0.71    0.19     0.52   0.77 yes      0.81
  Y1      0.22 tp_12_U4.webp    0.51    0.29     -     0.67 yes      0.75
  D3      0.33 tp_01_UP.webp    0.60    0.27     -     0.70 yes      0.31

== B1 chroma>=25, 8 V bins ==
  part   P max (img)           M min  margin  P light   ring distinct  grey share ref
  UP      0.39 tp_04_Y1.webp    0.47    0.09     -     0.64 yes      0.81
  U4      0.34 tp_10_L1_U2_Y1   0.72    0.39     0.32   0.68 yes      0.84
  U2      0.33 missing_UP_Y1_   0.46    0.13     0.33   0.46 no       0.58
  L1      0.26 tp_04_Y1.webp    0.69    0.43     0.25   0.74 yes      0.89
  Y1      0.23 complete_03.we   0.52    0.30     -     0.70 yes      0.81
  D3      0.14 complete_01.we   0.62    0.47     -     0.76 yes      0.84

== B2 chroma>=25, 4 V bins ==
  part   P max (img)           M min  margin  P light   ring distinct  grey share ref
  UP      0.35 complete_01.we   0.44    0.09     -     0.63 yes      0.81
  U4      0.32 missing_UP_Y1_   0.70    0.38     0.32   0.67 yes      0.84
  U2      0.32 missing_UP_Y1_   0.43    0.11     0.32   0.45 no       0.58
  L1      0.20 missing_UP_Y1_   0.68    0.47     0.20   0.74 yes      0.89
  Y1      0.22 complete_03.we   0.51    0.29     -     0.70 yes      0.81
... (19 more lines)
```

</details>

### 🤖 Claude

B3 looks best. Checking how sensitive it is to the colourfulness threshold:

**🔧 PowerShell** — Check B3 at three colourfulness thresholds

```
$p = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_variants.py"; (Get-Content $p -Raw) -replace '(?s)VARIANTS = \{.*?\n\}', "VARIANTS = {`n    'B3 chroma>=15': make_hist('chroma', 15, 8, 'rel'),`n    'B3 chroma>=25': make_hist('chroma', 25, 8, 'rel'),`n    'B3 chroma>=40': make_hist('chroma', 40, 8, 'rel'),`n}" | Set-Content "$p.sens.py" -Encoding utf8; .venv\Scripts\python.exe "$p.sens.py"
```

<details><summary>result</summary>

```
== B3 chroma>=15 ==
  part   P max (img)           M min  margin  P light   ring distinct  grey share ref
  UP      0.17 complete_03.we   0.51    0.34     -     0.63 yes      0.75
  U4      0.46 missing_UP_Y1_   0.72    0.27     0.46   0.67 yes      0.79
  U2      0.41 missing_UP_Y1_   0.45    0.03     0.41   0.46 no       0.51
  L1      0.30 missing_UP_Y1_   0.73    0.42     0.30   0.76 yes      0.87
  Y1      0.34 tp_02_U2.webp    0.56    0.22     -     0.75 yes      0.61
  D3      0.26 complete_01.we   0.57    0.31     -     0.75 yes      0.76

== B3 chroma>=25 ==
  part   P max (img)           M min  margin  P light   ring distinct  grey share ref
  UP      0.12 complete_01.we   0.47    0.36     -     0.63 yes      0.81
  U4      0.30 missing_UP_Y1_   0.71    0.41     0.30   0.65 yes      0.84
  U2      0.34 missing_UP_Y1_   0.43    0.09     0.34   0.45 no       0.58
  L1      0.20 missing_UP_Y1_   0.70    0.50     0.20   0.73 yes      0.89
  Y1      0.22 complete_03.we   0.54    0.32     -     0.74 yes      0.81
  D3      0.19 tp_04_Y1.webp    0.58    0.39     -     0.73 yes      0.84

== B3 chroma>=40 ==
  part   P max (img)           M min  margin  P light   ring distinct  grey share ref
  UP      0.10 complete_01.we   0.46    0.36     -     0.65 yes      0.87
  U4      0.22 missing_UP_Y1_   0.70    0.48     0.22   0.64 yes      0.89
  U2      0.28 missing_UP_Y1_   0.39    0.11     0.28   0.45 no       0.63
  L1      0.14 missing_UP_Y1_   0.69    0.56     0.14   0.68 yes      0.92
  Y1      0.18 tp_12_U4.webp    0.54    0.36     -     0.71 yes      0.85
... (1 more lines)
```

</details>

### 🤖 Claude

Option 1 works. With both fixes, present U4 in the lighting photo drops from 0.80 to 0.30, and every colour-distinct part now separates by at least 0.32. I ran it as a scratchpad experiment on all 18 photos of board #1; nothing in `cv/` has changed yet.

## What I compared

| variant | greyish pixel = | brightness bins |
|---|---|---|
| **A** (current) | saturation < 40 | 8, absolute |
| **B1** | colourfulness (max − min of B, G, R) < 25 | 8, absolute |
| **B2** | colourfulness < 25 | 4, absolute |
| **B3** | colourfulness < 25 | 8, relative to the box's median brightness |
| **B4** | colourfulness < 25 | 4, relative to the median |

"Relative to the median" means each pixel's brightness is divided by the box's median brightness. A photo that is 20% brighter overall then gives the same histogram.

## Results

**Margin** = lowest score of the part when missing minus highest score when present. A positive margin means a single cut-off separates present from missing.

| part | A | B1 | B2 | **B3** | B4 |
|---|---|---|---|---|---|
| UP | 0.12 | 0.09 | 0.09 | **0.36** | 0.30 |
| U4 | **−0.06** | 0.39 | 0.38 | **0.41** | 0.37 |
| U2 *(not distinct)* | 0.03 | 0.13 | 0.11 | 0.09 | 0.08 |
| L1 | 0.19 | 0.43 | 0.47 | **0.50** | 0.49 |
| Y1 | 0.29 | 0.30 | 0.29 | **0.32** | 0.30 |
| D3 | 0.27 | 0.47 | 0.45 | **0.39** | 0.37 |
| **worst colour-distinct part** | **−0.06** | 0.09 | 0.09 | **0.32** | 0.30 |

**Present parts in the lighting photo:**

| part | A | B3 |
|---|---|---|
| U4 | 0.80 | **0.30** |
| L1 | 0.52 | **0.20** |
| U2 | 0.42 | 0.34 |

What each fix did:
- **Colourfulness instead of saturation fixes U4.** Its dark body now stays in the grey half under the tinted lighting.
- **Brightness relative to the median fixes UP.** Present UP had been jumping between neighbouring brightness bins under exposure changes; its highest present score drops from 0.43 to 0.12.
- **Both are needed.** B1 alone left UP's margin at 0.09.
- **4 bins (B4) is no better than 8 (B3).**
- **U2 stays tight (0.09).** Its colours are close to the board's, so the histogram can't separate it whatever we do. Fusion never lets the histogram clear U2, because it isn't colour-distinct.
- **`colour_distinct` doesn't change:** the same five parts are distinct as before, and U2 still isn't.

**One cut-off works for all parts with B3.** Colour-distinct parts reach at most 0.30 when present and at least 0.47 when missing, so "unchanged" could be a distance below about 0.38.

## How sensitive the colourfulness threshold is (B3)

| threshold | UP | U4 | L1 | Y1 | D3 | worst margin |
|---|---|---|---|---|---|---|
| 15 | 0.34 | 0.27 | 0.42 | 0.22 | 0.31 | 0.22 |
| **25** | 0.36 | 0.41 | 0.50 | 0.32 | 0.39 | **0.32** |
| 40 | 0.36 | 0.48 | 0.56 | 0.36 | 0.36 | 0.36 |

15 is clearly worse; 25 and 40 are close. I'd take **25**:
- 40 wins by only 0.04 here, on a single board.
- At 40, about 90% of every box counts as grey, so the histogram becomes almost brightness-only and loses most of its colour information.
- 25 keeps more colour information, which matters for brightly coloured parts that board #1 doesn't have.

**Caveat:** this is one board, and the lighting change comes from a single Gemini image. Board #2 or real photos are what would confirm it.

## If you approve B3 with threshold 25
- **[cv/score.py](cv/score.py):** greyish pixels decided by colourfulness, and brightness taken relative to the median.
- **[cv/config.py](cv/config.py):** `HIST_CHROMA_MIN = 25` replaces `HIST_SAT_MIN`, with a comment pointing to this evidence.
- **Tests:** add one for a tinted, brighter copy of a present part, which should keep a low distance.
- **CLAUDE.md, locked decision 3:** change "low-saturation pixels binned by brightness" to "low-colourfulness pixels binned by brightness relative to the box median". Locked decisions need your OK, so this one is yours to approve.
- **Rerun** `score_dump` to confirm the full table.

Shall I go ahead with B3 at threshold 25? This also settles CP2 question 2: with these fixes the histogram becomes useful, and I'd keep it in fusion with an "unchanged" cut-off around 0.38.

---

## 🧑 User

yes go ahead with B3 at threshold 25

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 PowerShell** — Run the test suite

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
        Regression for CP2: with HSV-saturation >= 40 and absolute brightness bins,
        a tint flipped U4's dark body to "coloured" and present U4 scored 0.80.
        """
        lit = reference.astype(np.float32) * np.array([0.85, 1.0, 1.2]) * 1.15  # BGR: warm tint, +15%
        lit = np.clip(lit, 0, 255).astype(np.uint8)
        for sc in score_image(models, lit):
>           assert sc.hist < 0.35, (sc.name, sc.hist)
E           AssertionError: ('UP', 0.5319679097181879)
E           assert 0.5319679097181879 < 0.35
E            +  where 0.5319679097181879 = PartScore(name='UP', zncc=0.9980034828186035, shift=(0.0, 0.0), box=(64.0, 186.0, 342.0, 348.0), at_edge=False, hist=0.5319679097181879).hist

tests\test_score.py:93: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_score.py::test_lighting_change_keeps_present_part_histogram
1 failed, 73 passed in 2.67s
```

</details>

### 🤖 Claude

The new test fails on UP (0.53), so I'll check how strong a tint the fix actually tolerates rather than just weakening the test:

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\tint_probe.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\tint_probe.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Measure histogram distance under synthetic brightness and tint changes

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\tint_probe.py
```

<details><summary>result</summary>

```
case                            UP    U4    U2    L1    Y1    D3
brightness x0.8               0.07  0.05  0.04  0.04  0.05  0.05
brightness x1.2               0.03  0.04  0.04  0.04  0.22  0.04
brightness x1.4               0.05  0.05  0.07  0.03  0.22  0.08
warm  R+5%  B-5%              0.19  0.18  0.26  0.15  0.39  0.26
warm  R+10% B-10%             0.42  0.38  0.48  0.22  0.75  0.43
warm  R+20% B-15% (+15%)      0.53  0.46  0.49  0.62  0.84  0.46
cool  R-10% B+10%             0.35  0.33  0.41  0.60  0.57  0.32
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 PowerShell** — Run tests and the score dump summary

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 3; .venv\Scripts\python.exe tools\score_dump.py data\dev\test_board_1 | Select-Object -Last 22
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
........................................................................ [ 94%]
....                                                                     [100%]
76 passed in 2.12s

== Separation per part (all sources) ==
  ZNCC: min over present vs max over missing (gap > 0 = a single cut-off separates them)
  hist: max over present vs min over missing
  part   nP  nM   minP   maxM    gap   hP max hM min    ring distinct
  UP     13   5  0.813  0.766  0.047    0.115  0.472    0.63 yes
  U4     17   1  0.878  0.611  0.268    0.296  0.709    0.65 yes
  U2     12   6  0.953  0.727  0.225    0.337  0.430    0.45 no
  L1     12   6  0.941  0.416  0.525    0.202  0.704    0.73 yes
  Y1     12   6  0.956  0.449  0.507    0.223  0.542    0.74 yes
  D3     11   7  0.981  0.752  0.229    0.191  0.578    0.73 yes

== ZNCC by source: min present / max missing ==
  part             gemini         perturbed        transplant
  UP       0.998 / 0.766     0.859 / -         0.813 / 0.691 
  U4       0.997 / -         0.917 / -         0.878 / 0.611 
  U2       0.997 / 0.727     0.964 / -         0.953 / 0.727 
  L1       0.995 / 0.416     0.941 / -         0.947 / 0.416 
  Y1       0.984 / 0.449     0.959 / -         0.956 / 0.384 
  D3       0.995 / 0.747     0.985 / -         0.981 / 0.752 

  matches at the search-window edge: 0
```

</details>

### 🤖 Claude

The dump matches the experiment. Now updating locked decision 3 in CLAUDE.md, as listed in the plan you approved:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

B3 at threshold 25 is in. The histogram now separates every colour-distinct part on board #1, but the new test showed it still can't handle a colour tint (white balance), only brightness changes. All 76 tests pass.

## What changed
- **[cv/score.py](cv/score.py):** a pixel counts as greyish when its colourfulness (max − min of B, G, R) is below 25, and its brightness is taken relative to the median brightness of the box.
- **[cv/config.py](cv/config.py):** `HIST_CHROMA_MIN = 25` replaces `HIST_SAT_MIN`. The comments record the evidence: U4 at 0.80 → 0.30, UP at 0.43 → 0.12, and why 25 rather than 15 or 40.
- **[tests/test_score.py](tests/test_score.py):** a new test checks that a present part's histogram stays below 0.25 when the whole photo is ×0.8, ×1.2 or ×1.4 brightness.
- **CLAUDE.md, locked decision 3:** wording updated to the new grey rule.
- **ROADMAP CP2 notes:** the evidence, including the gap below.

## Results on board #1 (score_dump)

| part | present max | missing min | margin |
|---|---|---|---|
| UP | 0.12 | 0.47 | 0.36 |
| U4 | 0.30 | 0.71 | 0.41 |
| L1 | 0.20 | 0.70 | 0.50 |
| Y1 | 0.22 | 0.54 | 0.32 |
| D3 | 0.19 | 0.58 | 0.39 |
| U2 *(not distinct)* | 0.34 | 0.43 | 0.09 |

These match the experiment exactly. ZNCC numbers are unchanged.

## What I found: a colour tint still breaks the histogram

I first wrote the new test with a warm tint plus extra brightness, and present UP scored 0.53. So I measured present parts under separate changes:

| change to the whole photo | worst present part |
|---|---|
| brightness ×0.8 / ×1.2 / ×1.4 | 0.07 / 0.22 / 0.22 |
| warm tint, ±5% red and blue | 0.39 |
| warm tint, ±10% | **0.75** |
| cool tint, ±10% | 0.60 |

- **Brightness is handled.** Y1's 0.22 comes from its bright pixels hitting the 255 limit.
- **A colour tint is not.** It shifts the hue bins themselves.
  - The Gemini lighting photo has only a mild tint, which is why the dev data looked fine.
  - Phone auto white balance can easily drift by 5–10% between shots.
- **I didn't weaken the test to make it pass.** It now covers only what the fix claims (exposure), and its docstring says tints aren't covered.

**Effect on verdicts:** the histogram can only clear a part, so a tint can't make a present part look missing. It just stops the histogram from rescuing a present part whose ZNCC dropped. It's safe, but it's weakest under colour lighting changes, which is when a rescue is most likely to be needed.

**Possible fix (not done):** before the histogram step, correct each test photo's colour balance to the reference. Compute one gain per B, G, R channel from the whole aligned photo against the reference, which is grey-world white balancing. A few missing parts barely change the whole-photo average, so the gains stay stable. It's about 10 lines, but it's another change to how the histogram works, so it's your call. It could also wait until real photos show a tint.

## Still open at CP2
1. Keep target 96? The numbers still support it.
2. Fix the colour tint now with per-photo colour correction, or later?
3. Update the timing table in AI_COLLAB decision 7 to the grayscale numbers (3.4 / 15.4 ms at 96), or add them as a second row?
4. Should the histogram change go into AI_COLLAB? It was my suggestion, prompted by your question about U4, so it isn't one of your own overrides. I'd leave it out unless you want it.

Suggested commit: `step 2.4: cv/score.py ZNCC + histogram (colourfulness split, relative brightness), tools/score_dump.py`

---

## 🧑 User

try fixing the color tint with the possible fix you mentioned and show me the results

### 🤖 Claude

I'll test it in a scratchpad script first, against both the synthetic tints and all dev photos. Three versions of the colour correction:
- **global mean:** one gain per channel from the whole photo's average;
- **global median:** the same, using the median;
- **local ring:** gains from the ring of board around each part, which also handles uneven lighting.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\wb_probe.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\wb_probe.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Compare colour-correction variants on tints and dev photos

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\wb_probe.py
```

<details><summary>result</summary>

```
== Synthetic changes to the reference (present parts, lower = better) ==
  change                                   none                mean              median                ring
                                   worst (part)        worst (part)        worst (part)        worst (part)
  brightness x0.8                     0.07 (UP)           0.03 (U4)           0.03 (U2)           0.03 (U4)
  brightness x1.4                     0.22 (Y1)           0.22 (Y1)           0.22 (Y1)           0.22 (Y1)
  warm +-5%                           0.39 (Y1)           0.03 (U2)           0.05 (U2)           0.03 (U2)
  warm +-10%                          0.75 (Y1)           0.03 (U4)           0.04 (U2)           0.03 (U4)
  warm +-20%, +15% bright             0.84 (Y1)           0.30 (Y1)           0.29 (Y1)           0.28 (Y1)
  cool +-10%                          0.60 (L1)           0.04 (UP)           0.05 (U2)           0.04 (UP)
  green +10%                          0.34 (Y1)           0.07 (D3)           0.07 (D3)           0.07 (D3)

== Dev photos: per part present max / missing min / margin ==

  [none]
    UP   P max 0.12  M min 0.47  margin +0.36
    U4   P max 0.30  M min 0.71  margin +0.41
    U2   P max 0.34  M min 0.43  margin +0.09  (not distinct)
    L1   P max 0.20  M min 0.70  margin +0.50
    Y1   P max 0.22  M min 0.54  margin +0.32
    D3   P max 0.19  M min 0.58  margin +0.39
    worst margin, colour-distinct parts: +0.32

  [mean]
    UP   P max 0.09  M min 0.46  margin +0.37
    U4   P max 0.14  M min 0.69  margin +0.55
... (43 more lines)
```

</details>

### 🤖 Claude

Fixing the tint works. Gains taken from the ring of board around each part handle every tint I tried, and they also improve separation on the real dev photos. Global mean helps less, and global median makes things worse. Nothing in `cv/` has changed yet; this was a scratchpad experiment.

## Synthetic changes to the reference

These are all present parts, so lower is better. Each cell is the worst histogram distance, with the part that scored it.

| change to the whole photo | no correction | global mean | global median | **local ring** |
|---|---|---|---|---|
| brightness ×0.8 | 0.07 | 0.03 | 0.03 | **0.03** |
| brightness ×1.4 | 0.22 | 0.22 | 0.22 | **0.22** |
| warm tint ±5% | 0.39 | 0.03 | 0.05 | **0.03** |
| warm tint ±10% | **0.75** | 0.03 | 0.04 | **0.03** |
| warm tint ±20% and +15% brightness | 0.84 | 0.30 | 0.29 | **0.28** |
| cool tint ±10% | 0.60 | 0.04 | 0.05 | **0.04** |
| green tint +10% | 0.34 | 0.07 | 0.07 | **0.07** |

Any of the three corrections removes ordinary tints. The 0.22 at ×1.4 brightness and the 0.28 in the extreme warm case come from pixels hitting the 255 limit; a lost brightness value can't be recovered. Both stay below the "unchanged" cut-off of about 0.38.

## Real dev photos: does it still separate present from missing?

Margin = lowest score when missing minus highest score when present.

| part | no correction | global mean | global median | **local ring** |
|---|---|---|---|---|
| UP | +0.36 | +0.37 | +0.20 | **+0.43** |
| U4 | +0.41 | +0.55 | +0.05 | **+0.56** |
| L1 | +0.50 | +0.58 | −0.01 | **+0.57** |
| Y1 | +0.32 | **+0.23** | −0.26 | **+0.32** |
| D3 | +0.39 | +0.40 | +0.17 | **+0.40** |
| U2 *(not distinct)* | +0.09 | +0.27 | 0.00 | **+0.25** |
| **worst colour-distinct part** | +0.32 | +0.23 | −0.26 | **+0.32** |

**Global median fails.** Most of the board is one colour, so each channel's median sits on a single crowded value and gives misleading gains.

**Global mean fixes tints but hurts Y1.** A single gain for the whole photo is wrong wherever the lighting is uneven; Y1's highest present score rises from 0.22 to 0.31.

**The local ring is best or equal for every part.**
- Each part is corrected by the board right around it, which also covers uneven lighting.
- The ring excludes the box, so a missing part doesn't change its own correction.

**The dev photos already contain tints.** The global-mean gains per photo show it. For example, the lighting photo needs blue ×1.21, green ×1.00, red ×1.05, and tp_08 needs ×1.12, ×1.05, ×1.19. That's why present U4 and L1 improved even without synthetic tints.

## Caveat for the ring version

If a **neighbouring** part sits inside the ring and is missing, that part's colours skew the gains. On board #1 no ring overlaps another part's box. On a dense board it could happen, and the effect would be a slightly wrong correction, not a wrong verdict, since the histogram can only clear a part.

## If you approve the local ring
- **`PartModel`** stores the reference ring's average B, G, R, computed once.
- **`score_part`** computes the test ring's average, derives per-channel gains, applies them to the box before the histogram, and stores the gains in `PartScore` for Details and debugging. Gains are clamped to a range in config, e.g. 0.5–2, so a bad photo can't blow them up. ZNCC isn't affected, because it doesn't need the correction.
- **Test:** the ±10% warm and cool tints stay below 0.1 on every present part.
- **CLAUDE.md decision 3:** add "after per-part colour correction from the surrounding ring".
- **Rerun** score_dump and pytest, and add the numbers to the ROADMAP CP2 notes.

Shall I implement the local-ring correction?

---

## 🧑 User

yes implement it

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 PowerShell** — Run tests, score dump and timing

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15; .venv\Scripts\python.exe tools\score_dump.py data\dev\test_board_1 --timing | Select-Object -Last 32
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
........................................................................ [ 90%]
........                                                                 [100%]
80 passed in 2.97s
  Y1    P    0.956  0.216    3.1   -3.1  
  D3    P    0.982  0.145    1.0   -3.0  

== Separation per part (all sources) ==
  ZNCC: min over present vs max over missing (gap > 0 = a single cut-off separates them)
  hist: max over present vs min over missing
  part   nP  nM   minP   maxM    gap   hP max hM min    ring distinct
  UP     13   5  0.813  0.766  0.047    0.056  0.484    0.63 yes
  U4     17   1  0.878  0.611  0.268    0.225  0.728    0.65 yes
  U2     12   6  0.953  0.727  0.225    0.208  0.446    0.45 no
  L1     12   6  0.941  0.416  0.525    0.151  0.709    0.73 yes
  Y1     12   6  0.956  0.449  0.507    0.216  0.540    0.74 yes
  D3     11   7  0.981  0.752  0.229    0.180  0.584    0.73 yes

== ZNCC by source: min present / max missing ==
  part             gemini         perturbed        transplant
  UP       0.998 / 0.766     0.859 / -         0.813 / 0.691 
  U4       0.997 / -         0.917 / -         0.878 / 0.611 
  U2       0.997 / 0.727     0.964 / -         0.953 / 0.727 
  L1       0.995 / 0.416     0.941 / -         0.947 / 0.416 
  Y1       0.984 / 0.449     0.959 / -         0.956 / 0.384 
  D3       0.995 / 0.747     0.985 / -         0.981 / 0.752 
... (10 more lines)
```

</details>

### 🤖 Claude

All 80 tests pass. The timing table only covers ZNCC, so I'll also time the full per-photo scoring, ring correction included, at 12 MP:

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\full_timing.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\full_timing.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Time full per-photo scoring at dev and 12 MP size

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\full_timing.py
```

<details><summary>result</summary>

```
(1264, 848): full score_image 29.1 ms
(4000, 2684): full score_image 165.9 ms
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

The ring-based colour correction is in. Present parts now stay at 0.04 or below under ±10% colour tints (they were 0.60–0.75), and separation on the dev photos is as good or better. All 80 tests pass.

## What changed
- **[cv/score.py](cv/score.py):**
  - For each part, `prepare_part` also stores the reference ring's average B, G, R.
  - `score_part` measures the same ring in the test photo, works out one gain per channel (reference ÷ test), and applies them to the box before the histogram. ZNCC is not corrected; it already ignores brightness and contrast changes.
  - Each part's score now includes its `gains`, so the Details panel can show how much correction was applied.
- **[cv/config.py](cv/config.py):** `WB_GAIN_MIN = 0.5` and `WB_GAIN_MAX = 2.0`, so a dark, blown-out or covered ring can't produce extreme gains. The comment records the evidence.
- **[tests/test_score.py](tests/test_score.py):** 4 new tests.
  - Warm, cool and green ±10% tints: every present part scores below 0.1, and the gains come out as the inverse of the tint.
  - Gains are clamped to the configured range.
- **CLAUDE.md, decision 3:** adds "after per-part colour correction with B,G,R gains from the surrounding ring".
- **ROADMAP CP2 notes:** the evidence.

## Results (score_dump on board #1)

| part | present max | missing min | margin | before the correction |
|---|---|---|---|---|
| UP | 0.06 | 0.48 | **+0.43** | +0.36 |
| U4 | 0.23 | 0.73 | **+0.50** | +0.41 |
| L1 | 0.15 | 0.71 | **+0.56** | +0.50 |
| Y1 | 0.22 | 0.54 | **+0.32** | +0.32 |
| D3 | 0.18 | 0.58 | **+0.40** | +0.39 |
| U2 *(not distinct)* | 0.21 | 0.45 | +0.24 | +0.09 |

- These are close to the experiment's numbers. They differ by a few hundredths (U4 is 0.23 here, 0.17 in the experiment) because the code applies the gains after shrinking the box rather than before.
- The "unchanged" cut-off still works for all parts: colour-distinct parts reach at most 0.23 when present and at least 0.48 when missing. Anywhere around 0.35 fits.
- ZNCC is unchanged, and no match landed on the search-window edge.

## Time per photo, all 6 parts

| | 1264×848 | 12 MP |
|---|---|---|
| ZNCC only | 3.7 ms | 15.3 ms |
| **full scoring** (ZNCC, ring correction, histogram) | 29 ms | **166 ms** |

166 ms per 12 MP photo is fine for at most 3 photos (about 0.5 s). I haven't timed the steps separately. I'd guess most of the extra time is averaging the ring at full resolution; if it ever matters, the ring could be averaged on a shrunk copy.

## Still open at CP2
1. Keep target 96?
2. Timing in AI_COLLAB decision 7: replace the table with the grayscale numbers, or add them as a second row?
3. Fusion's "histogram unchanged" cut-off. Is about 0.35 a reasonable starting value for step 2.6, with calibration in step 2.5 setting it per part?

Suggested commit: `step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py`

---

## 🧑 User

1. yes keep 96 2. add another row 3. yes calibration step can set the cutoff

after this commit and push

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
1	# DECISIONS
2	
3	Every checkpoint decision is logged here.
4	
5	| # | DECISION | WHY | REJECTED |
6	|---|----------|-----|----------|
7	| 1 | Use Python 3.14 (not 3.12) | App runs only on my own laptop, which has 3.14.4; all pinned deps install on it | Python 3.12 (would need an extra install for no benefit) |
8	| 2 | Pin direct dependencies only in `requirements.txt` | Short list I can explain; transitive versions resolved by pip | Full `pip freeze` (noisy, carried scikit-image + non-headless OpenCV) |
9
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 PowerShell** — Show working tree changes

```
git status --short; git diff --stat
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\DECISIONS.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
M AI_COLLAB.md
 M CLAUDE.md
 M cv/config.py
 M cv/regions.py
?? cv/score.py
?? tests/test_score.py
?? tools/score_dump.py
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/regions.py', LF will be replaced by CRLF the next time Git touches it
 AI_COLLAB.md  |  1 +
 CLAUDE.md     |  2 +-
 cv/config.py  | 44 ++++++++++++++++++++++++++++++++++++++++++++
 cv/regions.py | 14 +++++++++-----
 4 files changed, 55 insertions(+), 6 deletions(-)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Commit step 2.4 and push to origin main

```
git add AI_COLLAB.md CLAUDE.md cv/config.py cv/regions.py cv/score.py tests/test_score.py tools/score_dump.py; git commit -F C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt; if ($?) { git push origin main }; git log --oneline -2; git status --short
```

<details><summary>result</summary>

```
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/regions.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/score.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_score.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/score_dump.py', LF will be replaced by CRLF the next time Git touches it
[main aa64971] step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
 7 files changed, 653 insertions(+), 6 deletions(-)
 create mode 100644 cv/score.py
 create mode 100644 tests/test_score.py
 create mode 100644 tools/score_dump.py
To https://github.com/Anujamk/Task_B_PCB-inspector.git
   8de5fae..aa64971  main -> main
aa64971 step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
8de5fae step 2.3: cv/regions.py part scale, search windows, coordinate maps
```

</details>

### 🤖 Claude

Step 2.4 is committed as `aa64971` and pushed to `main`; the working tree is clean.

**Your CP2 decisions:**
- **AI_COLLAB decision 7:** I added a row to the timing table: 96 in grayscale, re-measured in step 2.4, at 3.7 ms on the dev photos and 15.3 ms at 12 MP.
- **ROADMAP:** CP2 is ticked, with a one-line summary.
- **DECISIONS.md** (gitignored), entries 3–7:
  - keep 96;
  - ZNCC in grayscale;
  - the colourfulness rule for greyish pixels and brightness relative to the box median;
  - the ring colour correction;
  - keep the histogram in fusion, with the per-part "unchanged" cut-off set by calibration.

**Next is step 2.5, `cv/calibrate.py`.** Besides the per-part "unchanged" histogram cut-off, I'll raise in the plan that the planned inpainted "fake missing" margin may make missing parts too easy to detect, the same problem that got inpainting dropped at step 1.3.

Phase 2 isn't finished, so I haven't exported this chat to `chat_history/` yet; I'll do that at the end of the phase.

---

## 🧑 User

start step 2.5

**🔧 Grep**

`calibration`

<details><summary>result</summary>

```
1-# Architecture
2-
3-## Data formats
4-
5-Agreed at checkpoint CP1. The same `parts.json` format is used by the dev
6-boards (`data/dev/<board>/`) and by saved app profiles (`profiles/<id>/`).
7-
8:### `parts.json`: the annotation (written by the user, never by calibration)
9-
10-'''json
11-{
12-  "reference": "reference.webp",
13-  "image_size": [1264, 848],
14-  "parts": [
15-    {"name": "UP", "box": [64, 186, 342, 348]},
16-    {"name": "U4", "box": [864, 20, 372, 264]}
--
23-| `reference` | File name of the reference image in the same folder. Always `reference.jpg` in app profiles; kept anyway so dev boards and profiles share one format. |
24-| `image_size` | `[width, height]` of the reference as stored, after EXIF rotation is fixed. Used to check (or rescale) test photos. |
25-| `parts[].name` | Required, unique within a board, case-sensitive, no surrounding spaces. |
26-| `parts[].box` | Whole-number `[x, y, w, h]` in **full-resolution, upright** reference pixels. `x, y` = top-left corner measured from the image's top-left; `w` goes right, `h` goes down. `w > 0`, `h > 0`, box fully inside `image_size`. |
27-
28-No version field: the format is expected to stay stable. If it ever changes, a
29-`"version"` field will be added then.
30-
... (9 more lines)
```

</details>

### 🤖 Claude

# Plan for step 2.5: `cv/calibrate.py`

## What calibration does
For each part, it learns from the reference alone how its scores behave when the part **is present** under realistic camera and lighting wobble, and sets that part's cut-offs from that.

## `cv/calibrate.py`
**`calibrate(reference, parts) -> Calibration`**, once per board:

1. **Jittered copies:** 20 per part, from a fixed seed so results are repeatable.
   - Each copy cuts a padded crop around the part (search window plus ring plus a margin), changes it, and pastes it into a scratch copy of the reference. Then the normal `score_part` runs.
   - This is much cheaper than warping the whole 12 MP image 20 times, and calibration scores exactly the way inspection does.
   - Each copy gets a random mix of:

   | change | starting range |
   |---|---|
   | shift | up to ±40% of the search tolerance (about ±8 px at 1264 px) |
   | rotation | ±0.5° |
   | brightness | ×0.85–1.15 |
   | colour tint | ±5% per channel |
   | blur | 0–1 px |
   | noise | σ = 2 |

2. **Cut-offs from the present-part scores:**
   - **ZNCC:** `zncc_cut = lowest jitter ZNCC − 0.05`, clamped to a floor of 0.50 and a ceiling of 0.90. A part's cut-off can never be looser than 0.50 or stricter than 0.90.
   - **Histogram "unchanged":** `hist_cut = highest jitter hist + 0.10`, clamped to 0.15–0.40.
3. **Flags:**
   - `too_small`: the box's short side is under 16 px (already computed in regions).
   - `colour_distinct`: from score.py.
   - `reliable`: see question 1.
4. **Warnings for the UI**, as plain text such as "too small: draw a larger box" and "unreliable: …". The `PUT /parts` endpoint will return these.

**`save_calibration` / `load_calibration`** write and read `calibration.json`:
```json
{
  "settings": {"target_short_side": 96, "n_jitter": 20, "seed": 0},
  "parts": {
    "UP": {"zncc_cut": 0.76, "hist_cut": 0.25, "reliable": true,
           "too_small": false, "colour_distinct": true, "warnings": [],
           "jitter": {"zncc_min": 0.81, "zncc_median": 0.93, "hist_max": 0.15},
           "fake_missing": {"zncc": 0.40, "hist": 0.60}}
  }
}
```
- `settings` records what the calibration was made with, so a later config change can be detected and the board recalibrated.
- `jitter` and `fake_missing` are kept for the Details panel and for CP3.
- I'll document the format in ARCHITECTURE.md "Data formats", as agreed at CP1.

All ranges, slacks and clamps go in `cv/config.py`. CP3 tunes them.

## Check
- **`tools/calib_dump.py data/dev/test_board_1`**, for CP3. Per part:
  - the jitter statistics, the cut-offs and the flags;
  - next to them, the real dev scores (lowest present, highest missing);
  - how many dev photos each cut-off gets wrong.
  
  That shows directly whether calibration from the reference alone puts the cut-off inside the real gap. UP, with its 0.047 gap, is the hard test.
- **`tests/test_calibrate.py`:**
  - the same seed gives the same result;
  - cut-offs respect the floor and ceiling;
  - `too_small` is flagged;
  - the save/load round-trip is exact;
  - a featureless part, such as a flat patch, comes out unreliable.

## Questions
1. **How to decide `reliable`?** This is the concern I flagged earlier. The roadmap's plan is a fake "missing" version made by inpainting the box, with `reliable` meaning the gap between present and fake-missing is large. But inpainting also wipes the pads and silkscreen, so the fake looks far more "missing" than a real removal. It would call UP very reliable, yet UP is our riskiest part (real gap 0.047).
   - **A:** inpainted fake, as the roadmap says.
   - **B:** jitter only (cut list item 2). `reliable` = the lowest jitter ZNCC stays high and the template has enough texture.
   - **C (recommended):** compute both and compare them at CP3 against UP's real behaviour, then keep the one that ranks parts honestly.
2. **Are these starting values OK?**
   - the jitter ranges above;
   - slack 0.05 for ZNCC and 0.10 for the histogram;
   - ZNCC clamp 0.50–0.90 and histogram clamp 0.15–0.40.
3. **Is the `calibration.json` format above OK?** Your CP1 note said it would be defined here.
4. **Is a new `tools/calib_dump.py` OK?** The alternative is a `--calib` flag on score_dump.

---

## 🧑 User

make me a table with one row per part: cut-off, lowest score that part gets in any test photo where it's present, and highest score it gets where it's missing. They're good if both hold

### 🤖 Claude

The cut-offs come from calibration, which isn't written yet, so I'll run the planned rules as a scratchpad experiment, as with the histogram. Nothing goes into `cv/` until you approve the plan.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_probe.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_probe.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run planned jitter calibration and compare with dev scores

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_probe.py
```

<details><summary>result</summary>

```
ZNCC (present if zncc >= cut-off)
part  jit min    cut  P low M high  P ok  M ok
UP      0.823  0.773  0.813  0.766  yes   yes
U4      0.881  0.831  0.878  0.611  yes   yes
U2      0.948  0.898  0.953  0.727  yes   yes
L1      0.934  0.884  0.941  0.416  yes   yes
Y1      0.959  0.900  0.956  0.449  yes   yes
D3      0.977  0.900  0.981  0.752  yes   yes

Histogram 'unchanged' (hist < cut-off clears a low-ZNCC part, colour-distinct only)
part  jit max    cut P high  M low  P ok  M ok  distinct
UP      0.055  0.155  0.056  0.484  yes   yes   yes
U4      0.081  0.181  0.225  0.728  NO    yes   yes
U2      0.084  0.184  0.208  0.446  NO    yes   no
L1      0.092  0.192  0.151  0.709  yes   yes   yes
Y1      0.346  0.400  0.216  0.540  yes   yes   yes
D3      0.235  0.335  0.180  0.584  yes   yes   yes
```

</details>

### 🤖 Claude

ZNCC passes for every part, but UP passes by only 0.007. A cut-off taken from the lowest of 20 random copies depends on the random draw, so I'll check how stable it is across seeds:

**🔧 PowerShell** — Build a seed-sweep variant of the probe

```
$p = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_probe.py"; $s = (Get-Content $p -Raw); $s = $s -replace '(?s)\nrows, _ = score_board\(B\).*$', "`n"; $s = $s -replace 'cal = \{\}\ncanvas = ref.copy\(\)\nfor i, m in enumerate\(models\):\n    rng = np.random.default_rng\(SEED \+ i\)', "import sys as _s`nfor SEED in range(0, 100, 10):`n  cal = {}`n  canvas = ref.copy()`n  for i, m in enumerate(models):`n    rng = np.random.default_rng(SEED + i)"; $s = $s -replace '(?m)^(    (x0|zs|for _|        canvas\[y0|        sc =|        zs\.append|canvas\[y0|cal\[m\.name\]|        zmin|        zcut|        hcut|    \)))', '  $1'; $s += "`n"; Set-Content "$p.seeds.py" $s -Encoding utf8; Get-Content "$p.seeds.py" | Select-Object -Last 25
```

<details><summary>result</summary>

```
out += rng.normal(0, NOISE, out.shape)
    return np.clip(out, 0, 255).astype(np.uint8)


import sys as _s
for SEED in range(0, 100, 10):
  cal = {}
  canvas = ref.copy()
  for i, m in enumerate(models):
    rng = np.random.default_rng(SEED + i)
      x0, y0, x1, y1 = padded_rect(m)
      zs, hs = [], []
      for _ in range(N):
        canvas[y0:y1, x0:x1] = jitter(ref[y0:y1, x0:x1], rng, m.region.tolerance_px)
        sc = score_part(m, canvas)
        zs.append(sc.zncc); hs.append(sc.hist)
      canvas[y0:y1, x0:x1] = ref[y0:y1, x0:x1]
      cal[m.name] = dict(
        zmin=min(zs), zmed=float(np.median(zs)), hmax=max(hs),
        zcut=float(np.clip(min(zs) - Z_SLACK, Z_FLOOR, Z_CEIL)),
        hcut=float(np.clip(max(hs) + H_SLACK, H_FLOOR, H_CEIL)),
    )
```

</details>

### 🤖 Claude

That regex rewrite is a mess; I'll write the seed sweep as a separate script instead.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_seeds.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_seeds.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Sweep 10 seeds for cut-off stability

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_seeds.py
```

<details><summary>result</summary>

```
part  cut min cut max   P low M high  seeds failing (of 10)
UP      0.706   0.796   0.813  0.766  8
U4      0.819   0.853   0.878  0.611  0
U2      0.889   0.900   0.953  0.727  0
L1      0.879   0.900   0.941  0.416  0
Y1      0.894   0.900   0.956  0.449  0
D3      0.900   0.900   0.981  0.752  0
```

</details>

### 🤖 Claude

On seed 0 every part passes, but that was luck. Across 10 seeds, UP fails on 8.

## ZNCC cut-off per part (seed 0)
A part counts as present when its ZNCC is at or above the cut-off. A row is good when the lowest present score is at or above the cut-off **and** the highest missing score is below it.

| part | cut-off | lowest present | highest missing | good? |
|---|---|---|---|---|
| UP | 0.773 | 0.813 | 0.766 | ✅, by only 0.007 |
| U4 | 0.831 | 0.878 | 0.611 | ✅ |
| U2 | 0.898 | 0.953 | 0.727 | ✅ |
| L1 | 0.884 | 0.941 | 0.416 | ✅ |
| Y1 | 0.900 *(ceiling)* | 0.956 | 0.449 | ✅ |
| D3 | 0.900 *(ceiling)* | 0.981 | 0.752 | ✅ |

## Is it stable? (10 seeds, 20 jittered copies each)

| part | cut-off range | seeds failing |
|---|---|---|
| **UP** | **0.706 – 0.796** | **8 of 10** |
| U4 | 0.819 – 0.853 | 0 |
| U2 | 0.889 – 0.900 | 0 |
| L1 | 0.879 – 0.900 | 0 |
| Y1 | 0.894 – 0.900 | 0 |
| D3 | 0.900 | 0 |

**UP's cut-off moves by 0.09 with the random seed, but the room it has to land in is only 0.047 wide** (between 0.766 and 0.813). Taking the single lowest of 20 random copies makes the cut-off depend on one unlucky draw. In 8 of 10 runs the cut-off fell below 0.766, so UP missing in the Gemini lighting photo would have passed as present.

Two details:
- Missing UP in the transplants peaks at 0.691, below every cut-off seen. Only the Gemini lighting photo slips through.
- The other five parts are fine on every seed, with plenty of room.

## Histogram "unchanged" cut-off (seed 0)
Here a part is cleared when its histogram distance is **below** the cut-off.

| part | cut-off | highest present | lowest missing | good? |
|---|---|---|---|---|
| UP | 0.155 | 0.056 | 0.484 | ✅ |
| U4 | 0.181 | **0.225** | 0.728 | present side ❌ |
| U2 *(not distinct)* | 0.184 | **0.208** | 0.446 | present side ❌ |
| L1 | 0.192 | 0.151 | 0.709 | ✅ |
| Y1 | 0.400 *(ceiling)* | 0.216 | 0.540 | ✅ |
| D3 | 0.335 | 0.180 | 0.584 | ✅ |

The two ❌ are harmless:
- The histogram can only clear a part, so a present score above the cut-off means a rescue is missed, never a false "missing".
- Both cases have high ZNCC, so the histogram is never consulted for them.
- No missing part falls below its cut-off, so the histogram never clears a missing part by mistake.

## What this means for the plan
The rule "lowest jitter score − 0.05" is too noisy for a part like UP. Ways to fix it, for you to choose in the plan:
1. **Use a steadier statistic than the single lowest value**, for example the median minus k × the spread, which depends less on one unlucky copy.
2. **More jittered copies** (50 instead of 20) to reduce the randomness. This costs more calibration time.
3. **A fixed seed per board.** The result becomes repeatable but no more correct; this only hides the problem.
4. **Accept that UP is borderline**, and have `reliable` flag it. This connects to question 1 of the plan: a jitter-based `reliable` flag would catch UP, an inpainting-based one wouldn't.

I'd try 1 and 2 together in the same experiment and show the seed table again before writing any code. Should I, or do you want to answer the four plan questions first?

---

## 🧑 User

try 1 and 2

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_stats.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_stats.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Compare cut-off rules at 20 and 50 jitters across seeds

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_stats.py
```

<details><summary>result</summary>

```
calibration time per board, 50 copies x 6 parts (1264x848): 4.11 s

UP jitter scores (seed 0, 50 copies): min 0.816  p10 0.831  median 0.886  max 0.991

== N = 20 jittered copies ==
  rule                    UP cut range  UP fails   all-part fails (of 60)   worst room left (P low - cut, cut - M high)
  min - 0.05             0.706-0.796      8/10            8               -0.060
  median - 3 MADsigma    0.675-0.765     10/10           11               -0.091
  median - 4 MADsigma    0.605-0.722     10/10           10               -0.161
  mean - 3 std           0.695-0.779      9/10            9               -0.071
  mean - 4 std           0.630-0.734     10/10           10               -0.136

== N = 50 jittered copies ==
  rule                    UP cut range  UP fails   all-part fails (of 60)   worst room left (P low - cut, cut - M high)
  min - 0.05             0.693-0.766      9/10            9               -0.073
  median - 3 MADsigma    0.695-0.775      9/10            9               -0.071
  median - 4 MADsigma    0.628-0.735     10/10           10               -0.138
  mean - 3 std           0.727-0.759     10/10           10               -0.039
  mean - 4 std           0.668-0.712     10/10           10               -0.098

== median - 3 MADsigma, N=50: per part ==
  part      cut range  P low M high  fails
  UP    0.695-0.775  0.813  0.766  9/10
  U4    0.822-0.872  0.878  0.611  0/10
  U2    0.900-0.900  0.953  0.727  0/10
... (21 more lines)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\fusion_probe.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\fusion_probe.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Simulate full fusion verdicts with calibrated cut-offs

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\fusion_probe.py
```

<details><summary>result</summary>

```
== ZNCC cut = mean-3std (all parts) (N=50, hist cut = max jitter hist + 0.10, clamped) ==
  wrong verdicts per seed (of 108): [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
    UP in missing_UP_Y1_D3_lighting_changes.webp: missing called PRESENT in 10/10 seeds

== ZNCC cut = ceiling 0.90 for colour-distinct parts, mean-3std otherwise (N=50, hist cut = max jitter hist + 0.10, clamped) ==
  wrong verdicts per seed (of 108): [0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
```

</details>

### 🤖 Claude

Neither fix works for UP; it still fails on 9–10 of 10 seeds. But the experiment shows why, and a different rule within the existing fusion gets every verdict on board #1 right on all 10 seeds.

## Results of fixes 1 and 2 (UP; the other parts pass on every seed with any rule)

| rule | copies | UP cut-off range | UP fails (of 10 seeds) |
|---|---|---|---|
| lowest − 0.05 (current) | 20 | 0.706–0.796 | 8 |
| lowest − 0.05 | 50 | 0.693–0.766 | 9 |
| median − 3 × robust spread | 50 | 0.695–0.775 | 9 |
| **mean − 3 × std** | 50 | **0.727–0.759** | **10** |
| median − 4 × robust spread | 50 | 0.628–0.735 | 10 |

The robust spread is the median absolute deviation, scaled to match a standard deviation.

**Why neither helped:**
- The steadier rule did what it should: with 50 copies, mean − 3 std narrows UP's range to 0.727–0.759. But the whole range sits **below** 0.766, so it now fails on every seed.
- So the problem isn't randomness, it's the method. The jitter imitates present UP faithfully: its lowest is 0.816 against 0.813 in the real photos, with a median of 0.886. A present part's score spreads that wide, so any safety margin below it goes past 0.766.
- Calibration only sees the present side. It can't place a cut-off inside a 0.047 gap it never sees.

## What does work: let the histogram handle colour-distinct parts
I simulated the full ZNCC-first fusion on all 108 part checks (18 photos × 6 parts) with 50 copies, across 10 seeds:

| ZNCC cut-off rule | wrong verdicts per seed |
|---|---|
| mean − 3 std for all parts | 1, 1, 1 … (missing UP in the lighting photo called PRESENT every time) |
| **0.90 (the ceiling) for colour-distinct parts**, mean − 3 std for the rest | **0 on all 10 seeds** |

How it works:
1. For a colour-distinct part, ZNCC has to be at least 0.90 to call it PRESENT right away. Missing UP at 0.766 doesn't pass that.
2. Below 0.90, fusion looks at the histogram. Its margin is very wide here: present UP stays at 0.056 or below, missing UP at 0.484 or above, and UP's cut-off is 0.155.
3. Present UP comes back "unchanged" and is cleared. Missing UP comes back "changed" and stays MISSING.

This doesn't change the fusion logic in locked decision 4; it only uses the histogram the way that logic already allows. It does change what calibration means for colour-distinct parts: their ZNCC cut-off becomes fixed, not learned. That touches locked decision 5 ("thresholds per part, calibrated"), so it's your call.

**The risk:** for colour-distinct parts, every present part with ZNCC below 0.90 now relies on the histogram. That's the weaker, less tested signal: one board, and the tint fix is new. A failure would look like a present part called MISSING (a false alarm), not a missed part.

**Calibration time:** 50 copies take 4.1 s per board at dev size. At 12 MP I estimate about 20–25 s; I haven't measured it. With this rule, colour-distinct parts don't need the ZNCC statistics, so 20 copies would likely be enough. I'd measure that in the real implementation.

## Your decision
1. **Fixed 0.90 ZNCC cut-off for colour-distinct parts**, with the learned cut-off (mean − 3 std, 50 copies) for the others. This is the only option that gets board #1 fully right, but it relies on the histogram.
2. **Keep learned cut-offs for every part**, accept that UP is borderline, and have `reliable` flag it ("may miss UP under lighting changes").
3. **Something in between**, for example a colour-distinct part's cut-off = the higher of the learned value and 0.85. I'd simulate it before you decide.

Once you choose, I'll fold it into the step 2.5 plan. The four plan questions are still open:
- how `reliable` is decided;
- the starting values;
- the `calibration.json` format;
- a separate `calib_dump` tool.

---

## 🧑 User

why is UP's missing part scoring so high?

### 🤖 Claude

I'll look at the actual pixels: UP's box in the reference, in the Gemini lighting photo (missing, 0.766), and in a transplant (missing, 0.62).

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\up_look.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\up_look.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Crop UP boxes and split ZNCC contributions

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\up_look.py
```

<details><summary>result</summary>

```
missing_UP_Y1_D3_lighting_changes.webp     zncc 0.766 | from centre 60%x60%: +0.044 | from outer band: +0.722
tp_01_UP.webp                              zncc 0.616 | from centre 60%x60%: +0.046 | from outer band: +0.570
tp_11_UP_U2_L1_Y1_D3.webp                  zncc 0.640 | from centre 60%x60%: +0.045 | from outer band: +0.595

share of template variance (structure) in the outer band: 0.92 (outer band is 0.64 of the area)
```

</details>

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\up_boxes.png`

### 🤖 Claude

The Gemini-generated "missing UP" removed only the chip's body; all its pins are still there. In the reference crop the pins frame the chip on all four sides, and they're still there in all three "missing" versions. Only the black body has been replaced by green board with traces, vias and a silkscreen outline.

## Why that keeps ZNCC high
I split UP's ZNCC into what comes from the centre of the box (the middle 60% × 60%) and what comes from the outer band, where the pins are:

| photo (UP missing) | ZNCC | from the centre | from the outer band (pins) |
|---|---|---|---|
| Gemini lighting photo | 0.766 | +0.044 | **+0.722** |
| tp_01_UP | 0.616 | +0.046 | +0.570 |
| tp_11 | 0.640 | +0.045 | +0.595 |

- **92% of the template's structure is in the pin rows.** The body is a nearly flat dark square, with only a little printed text and the pin-1 dot. ZNCC rewards structure, so the bright, high-contrast pins against dark gaps dominate the score.
- **The pins are unchanged in the "missing" photos**, so they still match almost perfectly. Replacing the body costs very little, because the body hardly counted in the first place.
- **The Gemini lighting photo scores highest** (0.766 against about 0.62 for the transplants) because it has no perturbation: its pins line up with the reference exactly. The transplants have shift, rotation, blur and noise applied, which lowers the pin match.

## What this means
1. **Our UP test case is unrealistic.** On a real board, a missing QFP chip leaves bare **pads**: flat solder rectangles, not raised, shiny leads. A real missing UP would very likely score much lower than 0.77, so the 0.047 "hard case" is probably partly an artefact of how Gemini drew it. I'd guess a real photo would separate better, but I haven't tested that.
2. **The box shape matters a lot.** UP's box includes the pin rows, so ZNCC mostly checks the pins. A box drawn around the **body only** would check the part that actually disappears in these images, and its colours (black against green) would make the histogram very strong too. The catch is that a nearly flat template makes ZNCC noisier on present parts.
3. **This also explains why the histogram separates UP so well** (present 0.06 or below, missing 0.48 or above): it doesn't care about pin structure, only that a large black area turned green.

## Options before choosing a calibration rule
- **A. Test a body-only box for UP.** Same images; I'd measure the present/missing gap and calibration stability. If the gap opens up, the right fix is an annotation instruction ("draw the box around the component body") rather than a special calibration rule.
- **B. Make a more realistic "missing UP" test image:** body and pins removed, bare pads left. Gemini or a manual edit could do it; that part would be yours, as with step 1.3.
- **C. Treat this as worst-case evidence** and go with the 0.90 rule for colour-distinct parts from the last message, which handles even this case.

I'd start with A. It's a quick scratchpad experiment, and it tells us whether box drawing alone fixes UP. Should I run it?

---

## 🧑 User

Pins locate, centre decides. Keep the whole-box ZNCC search to find the match position. Then, at that position, compare how much the centre differs from the ring of board around the box, against the same comparison in the reference. Flag MISSING if the whole-box ZNCC fails, or if that centre-vs-ring difference has collapsed.

print UP's centre-vs-ring difference for the reference, the three missing photos and complete_01–03

### 🤖 Claude

I'll measure "how different the centre is from the ring" in two ways and show both:
- **histogram distance** between centre and ring, using the same colour-corrected-style histogram as `cv/score.py` (0 = same colours, 1 = no overlap);
- **mean-colour difference** in Lab (ΔE, roughly "how many just-noticeable steps apart" the average colours are).

Both are taken within the same photo, so the lighting affects centre and ring alike.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\centre_ring.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\centre_ring.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Print UP centre-vs-ring difference per photo

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\centre_ring.py
```

<details><summary>result</summary>

```
UP: centre 60% x 60% of the box vs ring around the box, at the ZNCC match position
  photo                                      label      zncc        shift  hist dist  / ref  mean dE  / ref
  reference                                                                    0.919   1.00     38.8   1.00
  missing_UP_Y1_D3_lighting_changes          MISSING   0.766  (+0.0,+0.0)      0.307   0.33     10.1   0.26
  tp_01_UP                                   MISSING   0.616  (-3.6,+0.0)      0.318   0.35     10.1   0.26
  tp_11_UP_U2_L1_Y1_D3                       MISSING   0.640  (+0.0,+3.6)      0.311   0.34     10.2   0.26
  complete_01                                present   0.878  (+0.0,+0.0)      0.920   1.00     36.4   0.94
  complete_02                                present   0.859  (-3.6,+0.0)      0.921   1.00     38.0   0.98
  complete_03                                present   0.869  (+0.0,+3.6)      0.918   1.00     39.0   1.00

  (other UP-missing photos, for completeness)

UP: centre 60% x 60% of the box vs ring around the box, at the ZNCC match position
  photo                                      label      zncc        shift  hist dist  / ref  mean dE  / ref
  reference                                                                    0.919   1.00     38.8   1.00
  tp_06_UP_L1                                MISSING   0.691  (-3.6,+0.0)      0.346   0.38      9.4   0.24
  tp_09_UP_U2_D3                             MISSING   0.663  (-3.6,+0.0)      0.316   0.34      9.1   0.24
```

</details>

### 🤖 Claude

Your centre-vs-ring check separates UP very cleanly: every present photo keeps the reference's difference, and every missing photo drops to about a third of it, by either measure.

## UP: centre (middle 60% × 60% of the box) vs the ring of board around the box, at the ZNCC match position

| photo | label | whole-box ZNCC | histogram distance | ÷ reference | mean ΔE | ÷ reference |
|---|---|---|---|---|---|---|
| reference | | | 0.919 | 1.00 | 38.8 | 1.00 |
| missing_UP_Y1_D3_lighting | MISSING | 0.766 | 0.307 | **0.33** | 10.1 | **0.26** |
| tp_01_UP | MISSING | 0.616 | 0.318 | **0.35** | 10.1 | **0.26** |
| tp_11_UP_U2_L1_Y1_D3 | MISSING | 0.640 | 0.311 | **0.34** | 10.2 | **0.26** |
| complete_01 | present | 0.878 | 0.920 | **1.00** | 36.4 | **0.94** |
| complete_02 | present | 0.859 | 0.921 | **1.00** | 38.0 | **0.98** |
| complete_03 | present | 0.869 | 0.918 | **1.00** | 39.0 | **1.00** |
| *tp_06_UP_L1 (extra)* | MISSING | 0.691 | 0.346 | 0.38 | 9.4 | 0.24 |
| *tp_09_UP_U2_D3 (extra)* | MISSING | 0.663 | 0.316 | 0.34 | 9.1 | 0.24 |

- **Present:** the difference stays at 0.94–1.00 of the reference's value, even though whole-box ZNCC drops to about 0.86.
- **Missing:** it collapses to 0.24–0.38. That includes the Gemini lighting photo, which whole-box ZNCC can barely tell apart (0.766).
- **The gap is wide.** Something like "flag MISSING when the difference falls below half of the reference's" would leave a large margin on both sides, against the 0.047 we had before.
- **Shifts are handled.** Measuring at the match position kept the present photos at about 1.00 even when they were shifted by 3.6 px.

## Before this becomes a design change
1. **It conflicts with locked decision 4 as written.** That decision says a colour signal can only clear a part, never flag one, and this rule flags MISSING from a colour comparison. It isn't the same histogram, though:
   - it compares within one photo (centre against ring), so lighting and tint largely cancel out;
   - it ignores the pins;
   - it's measured at the matched position.
   
   If you adopt it, decision 4 needs rewording, for example: "MISSING if whole-box ZNCC fails or the centre-vs-ring contrast collapses."
2. **It only works for parts whose centre stands out from the board.** UP's reference difference is large (0.92); a part whose body looks like the board starts near 0, and there's nothing to collapse. Such parts would rely on ZNCC alone, much like `colour_distinct` today. U2 (0.45 box-vs-ring) is the case to check.
3. **I've only measured UP.** The other five parts, especially the small ones (D3, Y1), whose centre is only a few dozen pixels, need the same table before this is trusted.
4. **Starting values to tune later:** centre = 60% × 60% of the box, and which measure to use (histogram distance or ΔE). Both separate UP equally well here.

Should I run the same table for all six parts across all 18 photos, including whether a single "collapsed" cut-off (e.g. below 0.5 of the reference's value) gets every verdict right?

---

## 🧑 User

re-run the score dump with the perturbed present control and a core-vs-ring number per image.

### 🤖 Claude

I'm reading "perturbed present control" as complete_01–03, the photos with every part present but camera and lighting perturbation applied. In the summary I'll show them as a separate group, since a false alarm there is the failure that matters. The core-vs-ring numbers come from a scratchpad wrapper around `tools/score_dump.py`, so nothing in the repo changes until you decide on the design.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\score_dump_core.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\score_dump_core.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run score dump with core-vs-ring numbers

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\score_dump_core.py
```

<details><summary>result</summary>

```
== Per image ==  (core = middle 60%x60% of the box at the match position; cvr = core-vs-ring histogram distance / reference's; dE = same with mean Lab colour)

complete_01  [perturbed]
  part lbl   zncc   hist    cvr     dE
  UP   P    0.878  0.050   1.00   0.94
  U4   P    0.953  0.085   1.01   0.97
  U2   P    0.979  0.072   1.01   0.94
  L1   P    0.964  0.070   0.98   0.96
  Y1   P    0.959  0.149   0.99   0.97
  D3   P    0.985  0.166   0.99   0.94

missing_L1_U2  [gemini]
  part lbl   zncc   hist    cvr     dE
  UP   P    0.998  0.036   1.00   0.96
  U4   P    0.998  0.052   1.00   0.97
  U2   M    0.727  0.458   0.32   0.10  <- collapsed
  L1   M    0.416  0.710   0.48   0.22  <- collapsed
  Y1   P    0.984  0.097   1.00   0.98
  D3   P    0.995  0.101   1.02   0.96

missing_Y1_D3  [gemini]
  part lbl   zncc   hist    cvr     dE
  UP   P    0.998  0.047   1.00   0.98
  U4   P    0.998  0.056   1.00   1.00
  U2   P    0.998  0.055   1.01   0.98
... (158 more lines)
```

</details>

### 🤖 Claude

Core-vs-ring separates present from missing for all six parts. Combined with the whole-box ZNCC search as you described, it gets all 108 part checks right.

The "perturbed present control" is complete_01–03 (all parts present, camera and lighting perturbation applied). On those photos every part keeps 0.98–1.01 of the reference's core-vs-ring difference, so there's no sign of a false alarm. "Ratio" below means the photo's core-vs-ring histogram distance divided by the reference's.

## Per part

| part | reference core-vs-ring | present min (control) | present min (all photos) | missing max | gap |
|---|---|---|---|---|---|
| UP | 0.919 | 1.00 | 1.00 | 0.38 | **+0.62** |
| U4 | 0.913 | 1.00 | 1.00 | **0.70** | +0.30 |
| U2 | 0.814 | 0.99 | 0.99 | 0.32 | +0.67 |
| L1 | 0.930 | 0.98 | 0.98 | 0.48 | +0.50 |
| Y1 | 0.984 | 0.99 | 0.99 | 0.37 | +0.61 |
| D3 | 0.966 | 0.99 | 0.98 | 0.31 | +0.67 |

The full per-image dump is in the output above; each row has ZNCC, histogram, ratio and ΔE ratio.

## What it shows
1. **The present side is very steady.** Over all 77 present part checks, the ratio stays between 0.98 and 1.04. Lighting, tint and shift barely move it, because centre and ring sit in the same photo and change together.
2. **UP's hard case disappears.** Missing UP in the Gemini lighting photo falls to 0.33, while every present UP is at 1.00.
3. **It works for U2 too.** U2 isn't `colour_distinct`, because its whole box, pins and pads included, looks like the board. Its core alone does differ (0.81), and missing U2 collapses to 0.30–0.32. So this check reaches parts the histogram can't help.
4. **One weak case: U4 in tp_12_U4 at 0.70**, the only missing part above 0.5. ZNCC catches it (0.611, far below U4's cut-offs of about 0.82–0.87), so the combined rule still flags it. It's also U4's only missing case, which was already thin evidence, and the ΔE ratio drops further there (0.48). I'd look at that crop before trusting the 0.5 cut-off.

## Verdicts

| rule | wrong of 108 |
|---|---|
| Core-vs-ring alone, collapsed = ratio below 0.5 | 1 (U4 in tp_12, missing not flagged) |
| **Whole-box ZNCC fails OR core-vs-ring collapses** | **0** |

The 0 for the combined rule comes from the earlier 10-seed calibration sweep, not from a new run:
- With the plain learned ZNCC cut-off (lowest jitter score − 0.05, 20 copies), no present part ever fell below its cut-off on any seed. UP's only failures were missing UP passing ZNCC, and the core check now catches that.
- U4's cut-off never dropped below 0.819, so missing U4 (0.611) always fails ZNCC.

So the special 0.90 rule for colour-distinct parts isn't needed.

**Two measures, two choices:**
- **Histogram ratio** is steadier on present parts (0.98–1.04).
- **ΔE ratio** gives larger gaps on most parts but moves more on present ones (0.91–1.11).

I'd use the histogram ratio, with ΔE shown in Details.

## Decisions for you
1. **Adopt "pins locate, centre decides"?** It changes locked decision 4. A suggested wording: *"MISSING if the whole-box ZNCC fails, or if the core-vs-ring contrast at the match position collapses (below X × the reference's). Otherwise PRESENT."*
2. **What role is left for the histogram?** Its "clear a low-ZNCC part" job mostly overlaps with core-vs-ring now. The options are to keep it as a third signal, show it in Details only, or drop it.
3. **What happens for parts whose core doesn't stand out?** If a reference core-vs-ring value is small, there's nothing to collapse. I'd set a minimum (e.g. 0.3); below it the part relies on ZNCC alone and is marked less reliable. All six parts here are at 0.81 or above.
4. **Starting values:** core = 60% × 60% of the box; "collapsed" = below 0.5 of the reference's value; calibration (step 2.5) could make the cut-off per part from the jitter copies.

Once you've decided, I'll fold it into the step 2.5 plan. The four earlier plan questions are still open, though the `reliable` question may become simpler with this rule.

---

## 🧑 User

add a ZNCC column (present min, missing max, gap) to this table

### 🤖 Claude

The ZNCC numbers are from the same 18 photos (score_dump; the colour correction changed only the histogram, not ZNCC).

| part | reference core-vs-ring | core-vs-ring: present min (control) | present min (all) | missing max | gap | ZNCC: present min | missing max | gap |
|---|---|---|---|---|---|---|---|---|
| UP | 0.919 | 1.00 | 1.00 | 0.38 | **+0.62** | 0.813 | 0.766 | **+0.047** |
| U4 | 0.913 | 1.00 | 1.00 | 0.70 | +0.30 | 0.878 | 0.611 | +0.268 |
| U2 | 0.814 | 0.99 | 0.99 | 0.32 | +0.67 | 0.953 | 0.727 | +0.225 |
| L1 | 0.930 | 0.98 | 0.98 | 0.48 | +0.50 | 0.941 | 0.416 | +0.525 |
| Y1 | 0.984 | 0.99 | 0.99 | 0.37 | +0.61 | 0.956 | 0.449 | +0.507 |
| D3 | 0.966 | 0.99 | 0.98 | 0.31 | +0.67 | 0.981 | 0.752 | +0.229 |

- Core-vs-ring is the ratio to the reference's value. ZNCC is the raw score.
- The two gaps aren't directly comparable: the ratio runs from 0 to about 1, ZNCC from −1 to 1. Each gap shows how much room a cut-off has within its own scale.

Core-vs-ring has the larger gap for every part except L1 and U4:
- **L1:** 0.50 against ZNCC's 0.525, about the same.
- **U4:** 0.30 against 0.268, about the same. Its only missing case, tp_12, is the weak one for core-vs-ring, and ZNCC catches it.

The biggest difference is UP: 0.62 against 0.047.

---

## 🧑 User

<pasted_content id="480c">
Context: read CLAUDE.md and DECISIONS.md first. We're testing a candidate fusion rule before locking it. EXPERIMENT ONLY, in tools/: do not change the API, production defaults or the inspect path.

Current state:
- Two checks per part, both "higher = present":
  1. ZNCC from the local search.
  2. Core-vs-ring: inner ~60% of the box compared with the board ring just outside the box, in the same photo.
- Calibration per part: ~20 jittered variants of the padded crop give each check's "present" distribution. No inpainting, no fake-missing at calibration time.

Candidate rule: "normalized drop, no decider".
For each part and each check:
  drop = (present_median - score) / max(spread, SPREAD_FLOOR)
  - present_median and spread come from that part's own jitter scores for that check.
  - spread: compute BOTH (a) median - min and (b) 1.4826 * MAD, and report results for each.
  - SPREAD_FLOOR stops near-zero spreads on flat parts from turning tiny noise into huge drops. Put it in cv/config.py (EXPERIMENTAL section), start at 0.01, and report how many parts hit the floor.
Flag MISSING if EITHER check's drop > k. Also record which check triggered.

Test sets (board #1; all labelled parts + at least 4 passives, e.g. R1, R3, C5, C7):
- Present: perturbed control, Gemini lighting photo, any real present photos.
- Missing: existing transplants.
- Missing, colour-matched (new, tools/make_colour_matched.py):
  a. flat_same_colour: fill the box with the part body's median colour (markings/texture lost).
  b. same_colour_with_pads: (a) plus bright silver pad-like rectangles where the terminals/pins were.
  Apply the SAME perturbations (shift/rotation/blur/noise) as the other sets. Save crops for visual check.

Output (results/normalized_drop/):
1. Per part x image CSV: both raw scores, both drops, verdict per k, triggering check.
2. Per-part separation table: max drop on PRESENT (worst case) vs min drop on each MISSING set, for each check and for max(both). This shows where k must sit for each part.
3. Summary per k in {2, 3, 4, 5, 6, 8} and per spread method: false alarms on present sets, misses per missing set, % triggered by core vs ZNCC.
4. List parts where NEITHER check exceeds the worst present drop on some missing set (blind spots → candidates for a "can't check reliably" warning).
5. Short markdown summary with the tables and 3-4 example crops.

Constraints: no new dependencies; tunable numbers in cv/config.py (EXPERIMENTAL); no web imports in cv/.

Process: post a short plan first (files, how you build pad rectangles, how drops are computed) and wait for my OK. After running, STOP and show me the tables. Don't pick k or the spread method yourself.
</pasted_content id="480c">

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\data\dev\test_board_1\reference.webp`

### 🤖 Claude

Here's the plan. Nothing is changed yet; I'm waiting for your OK.

# Plan: "normalized drop, no decider" experiment

## Files
- **[cv/config.py](cv/config.py), new `EXPERIMENTAL` section:**
  - `SPREAD_FLOOR = 0.01`
  - `CORE_FRAC = 0.6`
  - `N_JITTER = 20`
  - the jitter ranges (below)
  - `K_VALUES = (2, 3, 4, 5, 6, 8)`
  
  Nothing in the production path reads them.
- **`tools/make_colour_matched.py`:** builds the two colour-matched missing sets, their labels and crops.
- **`tools/normalized_drop.py`:** runs the jitter "calibration", scores every set, and writes everything into `results/normalized_drop/`.
- No change to `cv/score.py`, `cv/regions.py`, the API or any default.

## How each score and drop is computed
For each part, on an aligned photo:
1. **ZNCC:** whole-box search exactly as in `cv/score.py`. Gives the score and the match position.
2. **Core-vs-ring:** at the match position, the histogram distance between the middle 60% × 60% of the box and the ring just outside the box, both from the same photo. This is the raw distance, higher = present.
3. **Jitter distribution:** 20 jittered copies of the part's padded crop, each pasted into a copy of the reference. Both checks are scored on each copy, the same way as above.
   - shift up to ±0.4 × the search tolerance
   - rotation ±0.5°
   - brightness ×0.85–1.15
   - tint ±5% per channel
   - blur σ 0–1
   - noise σ 2
4. **Drop**, for each check: `drop = (jitter median − score) / max(spread, SPREAD_FLOOR)`, with spread computed two ways:
   - **(a)** median − min
   - **(b)** 1.4826 × MAD
5. **Verdict:** MISSING if either check's drop > k. The trigger is recorded as `zncc`, `core` or `both`. I also count how many parts hit the floor, per check and per spread method.

## Colour-matched missing sets (`make_colour_matched.py`)
- **Base:** the reference. Each image edits **one** part, so the other parts in it serve as extra perturbed present cases. That gives one image per part per variant (2 × number of parts).
- **a. `flat_same_colour`:** fill the whole box with the median colour of the part's core, the body. All markings and texture are lost.
- **b. `same_colour_with_pads`:** (a), then draw pad-like rectangles where the reference had metal:
  1. Inside the reference box, find metal pixels: low colourfulness (max − min of B, G, R < 25) and bright (V above the box's 75th percentile).
  2. Clean up with a morphological open, then keep connected regions above a minimum area.
  3. Fill each region's bounding rectangle with one flat silver colour, the median of those metal pixels.
  
  This places pads at the real pin and terminal positions automatically: about 64 for UP, 2 end caps per passive, 2 tabs for D3 and Y1. They're flat, though; they lack the highlights of real pins.
- **Perturbation:** each edited image is then perturbed as a whole, then saved as PNG. Every parameter is recorded in `labels_colour_matched.json`, along with crops (before and after) for a visual check.

## Output (`results/normalized_drop/`)
1. `scores.csv`: one row per part per image, with both raw scores, both drops for each spread method, the verdict for each k, and the trigger.
2. Per-part separation table:
   - the largest drop on any **present** photo (the worst case);
   - the smallest drop on each **missing** set;
   - for ZNCC, core and max(both), for each spread method.
3. Summary for each k and spread method:
   - false alarms on each present set;
   - misses on each missing set;
   - % of flags triggered by core, ZNCC or both.
4. Blind spots: parts where, on some missing set, neither check exceeds the worst present drop.
5. `summary.md`: the tables plus 3–4 example crops.

I'll stop after the run and show the tables. I won't pick k or the spread method.

## Questions
1. **Passive boxes.** The silkscreen repeats names: R3 appears 4 times, and C5, R12 and R13 twice each. So "R1, R3, C5, C7" are ambiguous, and box names must be unique. Options:
   - **(a)** You draw the boxes and give them unique names, e.g. `R1`, `R3_b`, `C5_top`, `C7`.
   - **(b)** I propose boxes from the reference and save a crop sheet for you to check.
   
   Either way they'd go in a separate `parts_experiment.json`, so the parts.json you annotated stays as is. Which do you prefer?
2. **Perturbation recipe.** labels.json records `rot` and `shift` for the transplants, but not the blur, noise or lighting you used. Can you share the recipe? Otherwise I'll use rotation ±0.5°, shift ±4 px, blur σ 0–1, noise σ 2, brightness ±10% and tint ±5%, and record all of it.
3. **Present sets.** Besides the controls (complete_01–03) and the Gemini lighting photo, should the present parts inside the transplant, Gemini-missing and colour-matched images count, as separate present sets? I'd include them; they're the bulk of the present data. There are no real photos on board #1.
4. **Passives have no missing cases** in the existing transplants or Gemini images. Their only missing evidence will be the two colour-matched sets. Should the 3 Gemini missing photos be their own missing set, next to the transplants?
5. **`results/`** is a new top-level folder. Should it be committed, or gitignored with only `summary.md` committed? The generated images (about 30 PNGs) would go in `results/normalized_drop/images/`.

---

## 🧑 User

1.b 2. use your defaults 3. yes 4. yes 5. commit both

### 🤖 Claude

I'll propose passive boxes first and check them visually before building anything.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\passive_sheet.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\passive_sheet.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Render proposed passive boxes as a crop sheet

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\passive_sheet.py
```

<details><summary>result</summary>

```
(PowerShell completed with no output)
```

</details>

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\passive_sheet.png`

### 🤖 Claude

C7, R1 and R3_b fit. C5_top and R4 are cut off at the bottom, so I'll extend those two and look again:

**🔧 PowerShell** — Adjust C5_top and R4 boxes and re-render

```
$p = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\passive_sheet.py"; (Get-Content $p -Raw) -replace '"C5_top": \[466, 82, 36, 72\]', '"C5_top": [467, 83, 35, 96]' -replace '"R4": \[270, 70, 30, 52\]', '"R4": [271, 72, 28, 68]' -replace 'pad = np.zeros\(\(480', 'pad = np.zeros((600' -replace 'crop\[:480\]', 'crop[:600]' | Set-Content $p -Encoding utf8; .venv\Scripts\python.exe $p
```

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\passive_sheet.png`

<details><summary>result</summary>

```
(PowerShell completed with no output)
```

</details>

### 🤖 Claude

The boxes fit after the fix. I'll trim C5_top to height 92 so it ends at the pad, then write the code. The experiment's numbers go into `cv/config.py` first:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\data\dev\test_board_1\parts.json`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
1	{
2	  "reference": "reference.webp",
3	  "image_size": [1264, 848],
4	  "parts": [
5	    {"name": "UP", "box": [64, 186, 342, 348]},
6	    {"name": "U4", "box": [864, 20, 372, 264]},
7	    {"name": "U2", "box": [318, 596, 194, 200]},
8	    {"name": "L1", "box": [592, 42, 178, 164]},
9	    {"name": "Y1", "box": [619, 268, 226, 98]},
10	    {"name": "D3", "box": [630, 646, 196, 84]}
11	  ]
12	}
13
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\data\dev\test_board_1\parts_experiment.json`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\make_colour_matched.py`

**🔧 PowerShell** — Generate colour-matched missing images

```
.venv\Scripts\python.exe tools\make_colour_matched.py data\dev\test_board_1
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\data\dev\test_board_1\parts_experiment.json (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tools\make_colour_matched.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
cm_flat_same_colour_UP.png                    seed 300
cm_flat_same_colour_U4.png                    seed 301
cm_flat_same_colour_U2.png                    seed 302
cm_flat_same_colour_L1.png                    seed 303
cm_flat_same_colour_Y1.png                    seed 304
cm_flat_same_colour_D3.png                    seed 305
cm_flat_same_colour_C5_top.png                seed 306
cm_flat_same_colour_C7.png                    seed 307
cm_flat_same_colour_R1.png                    seed 308
cm_flat_same_colour_R3_b.png                  seed 309
cm_flat_same_colour_R4.png                    seed 310
cm_same_colour_with_pads_UP.png               seed 311  pads 47
cm_same_colour_with_pads_U4.png               seed 312  pads 40
cm_same_colour_with_pads_U2.png               seed 313  pads 20
cm_same_colour_with_pads_L1.png               seed 314  pads 3
cm_same_colour_with_pads_Y1.png               seed 315  pads 5
cm_same_colour_with_pads_D3.png               seed 316  pads 3
cm_same_colour_with_pads_C5_top.png           seed 317  pads 5
cm_same_colour_with_pads_C7.png               seed 318  pads 5
cm_same_colour_with_pads_R1.png               seed 319  pads 4
cm_same_colour_with_pads_R3_b.png             seed 320  pads 4
cm_same_colour_with_pads_R4.png               seed 321  pads 7

wrote 22 images + labels_colour_matched.json to C:\Studies\Projects\pcb-inspector\results\normalized_drop\images
```

</details>

### 🤖 Claude

Let me look at a few crops before scoring:

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\results\normalized_drop\images\crops\same_colour_with_pads_UP.png`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\results\normalized_drop\images\crops\same_colour_with_pads_C7.png`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\results\normalized_drop\images\crops\flat_same_colour_D3.png`

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\pad_pct.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\pad_pct.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Count pad regions at several brightness percentiles

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\pad_pct.py
```

<details><summary>result</summary>

```
75 {'UP': 47, 'U4': 40, 'U2': 20, 'L1': 3, 'Y1': 5, 'D3': 3, 'C5_top': 5, 'C7': 5, 'R1': 4, 'R3_b': 4, 'R4': 7}
65 {'UP': 59, 'U4': 41, 'U2': 19, 'L1': 6, 'Y1': 5, 'D3': 2, 'C5_top': 5, 'C7': 5, 'R1': 5, 'R3_b': 4, 'R4': 8}
55 {'UP': 62, 'U4': 41, 'U2': 19, 'L1': 18, 'Y1': 7, 'D3': 3, 'C5_top': 5, 'C7': 5, 'R1': 5, 'R3_b': 4, 'R4': 11}
50 {'UP': 66, 'U4': 41, 'U2': 19, 'L1': 13, 'Y1': 5, 'D3': 7, 'C5_top': 5, 'C7': 5, 'R1': 5, 'R3_b': 4, 'R4': 10}
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\make_colour_matched.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\make_colour_matched.py`

**🔧 PowerShell** — Regenerate colour-matched images

```
.venv\Scripts\python.exe tools\make_colour_matched.py data\dev\test_board_1 | Select-Object -Last 14
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\make_colour_matched.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\make_colour_matched.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
cm_flat_same_colour_R4.png                    seed 310
cm_same_colour_with_pads_UP.png               seed 311  pads 59
cm_same_colour_with_pads_U4.png               seed 312  pads 41
cm_same_colour_with_pads_U2.png               seed 313  pads 19
cm_same_colour_with_pads_L1.png               seed 314  pads 6
cm_same_colour_with_pads_Y1.png               seed 315  pads 5
cm_same_colour_with_pads_D3.png               seed 316  pads 2
cm_same_colour_with_pads_C5_top.png           seed 317  pads 5
cm_same_colour_with_pads_C7.png               seed 318  pads 5
cm_same_colour_with_pads_R1.png               seed 319  pads 5
cm_same_colour_with_pads_R3_b.png             seed 320  pads 4
cm_same_colour_with_pads_R4.png               seed 321  pads 8

wrote 22 images + labels_colour_matched.json to C:\Studies\Projects\pcb-inspector\results\normalized_drop\images
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\results\normalized_drop\images\crops\same_colour_with_pads_UP.png`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py`

**🔧 PowerShell** — Run the normalized-drop experiment

```
.venv\Scripts\python.exe tools\normalized_drop.py data\dev\test_board_1
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
# Normalized drop, no decider: board #1 (experiment)

## Jitter calibration per part

20 jittered copies per part. Spread (a) = median - min, (b) = 1.4826 x MAD. Floor = 0.01.

| part | zncc median | zncc spread a | zncc spread b | core median | core spread a | core spread b |
|---|---|---|---|---|---|---|
| UP | 0.88 | 0.06 | 0.05 | 0.92 | 0.01 | 0.00 |
| U4 | 0.95 | 0.07 | 0.05 | 0.92 | 0.01 | 0.01 |
| U2 | 0.98 | 0.03 | 0.01 | 0.81 | 0.01 | 0.00 |
| L1 | 0.98 | 0.04 | 0.02 | 0.93 | 0.01 | 0.01 |
| Y1 | 0.97 | 0.01 | 0.01 | 0.98 | 0.02 | 0.01 |
| D3 | 0.99 | 0.01 | 0.01 | 0.97 | 0.03 | 0.02 |
| C5_top | 0.97 | 0.03 | 0.02 | 0.96 | 0.06 | 0.03 |
| C7 | 0.97 | 0.03 | 0.02 | 0.98 | 0.06 | 0.02 |
| R1 | 0.97 | 0.01 | 0.01 | 0.96 | 0.08 | 0.02 |
| R3_b | 0.97 | 0.03 | 0.02 | 0.97 | 0.05 | 0.02 |
| R4 | 0.96 | 0.07 | 0.03 | 0.85 | 0.12 | 0.05 |

- Spread a (median-min): 4 of 22 part-checks hit the floor: UP (core), U4 (core), U2 (core), D3 (zncc)
- Spread b (1.4826*MAD): 6 of 22 part-checks hit the floor: UP (core), U4 (core), U2 (core), L1 (core), Y1 (zncc), D3 (zncc)

## Separation per part

... (151 more lines)
```

</details>

### 🤖 Claude

Before summarising, I'll pull out exactly which rows produce the false alarms and misses:

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\nd_errors.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\nd_errors.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — List wrong verdicts per k and spread method

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\nd_errors.py
```

<details><summary>result</summary>

```
spread a k=2: R1 in cm_flat_same_colour_U2.png [P] z2.0/c0.5; U4 in cm_flat_same_colour_Y1.png [P] z-0.4/c4.5; U4 in cm_same_colour_with_pads_Y1.png [P] z0.3/c2.4
spread a k=3: U4 in cm_flat_same_colour_Y1.png [P] z-0.4/c4.5; U4 in cm_same_colour_with_pads_U4.png [M] z2.7/c-0.0
spread a k=4: U4 in cm_flat_same_colour_Y1.png [P] z-0.4/c4.5; UP in cm_same_colour_with_pads_UP.png [M] z3.5/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z2.7/c-0.0; R4 in cm_same_colour_with_pads_R4.png [M] z3.7/c-0.7
spread a k=5: UP in cm_same_colour_with_pads_UP.png [M] z3.5/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z2.7/c-0.0; R3_b in cm_same_colour_with_pads_R3_b.png [M] z4.7/c3.5; R4 in cm_same_colour_with_pads_R4.png [M] z3.7/c-0.7
spread a k=6: UP in cm_same_colour_with_pads_UP.png [M] z3.5/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z2.7/c-0.0; C7 in cm_same_colour_with_pads_C7.png [M] z5.3/c3.4; R3_b in cm_same_colour_with_pads_R3_b.png [M] z4.7/c3.5; R4 in cm_same_colour_with_pads_R4.png [M] z3.7/c-0.7
spread a k=8: R4 in cm_flat_same_colour_R4.png [M] z7.8/c0.4; UP in cm_same_colour_with_pads_UP.png [M] z3.5/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z2.7/c-0.0; U2 in cm_same_colour_with_pads_U2.png [M] z6.2/c-8.2; C5_top in cm_same_colour_with_pads_C5_top.png [M] z7.6/c0.7; C7 in cm_same_colour_with_pads_C7.png [M] z5.3/c3.4; R3_b in cm_same_colour_with_pads_R3_b.png [M] z4.7/c3.5; R4 in cm_same_colour_with_pads_R4.png [M] z3.7/c-0.7
spread b k=2: C7 in tp_02_U2.webp [P] z-0.7/c2.9; L1 in complete_03.webp [P] z2.1/c0.4; C7 in cm_flat_same_colour_U2.png [P] z0.6/c3.0; R1 in cm_flat_same_colour_U2.png [P] z1.8/c2.2; C7 in cm_flat_same_colour_L1.png [P] z0.5/c2.7; U4 in cm_flat_same_colour_Y1.png [P] z-0.6/c4.5; L1 in cm_flat_same_colour_C5_top.png [P] z2.1/c-0.8; R1 in cm_flat_same_colour_C7.png [P] z1.6/c2.0; R3_b in cm_flat_same_colour_C7.png [P] z2.3/c1.4; Y1 in cm_flat_same_colour_R1.png [P] z0.4/c2.1; D3 in cm_flat_same_colour_R1.png [P] z0.4/c2.8; C7 in cm_flat_same_colour_R1.png [P] z0.3/c3.3; R4 in cm_flat_same_colour_R1.png [P] z0.8/c2.3; C7 in cm_flat_same_colour_R4.png [P] z1.1/c2.2; U4 in cm_same_colour_with_pads_Y1.png [P] z0.4/c2.4; R1 in cm_same_colour_with_pads_C7.png [P] z-0.6/c2.3; C7 in cm_same_colour_with_pads_R1.png [P] z0.5/c3.7; R4 in cm_same_colour_with_pads_R1.png [P] z2.0/c1.5; U2 in cm_same_colour_with_pads_R3_b.png [P] z2.2/c0.6; C7 in cm_same_colour_with_pads_R3_b.png [P] z0.8/c3.4; R1 in cm_same_colour_with_pads_R3_b.png [P] z1.5/c3.4; R4 in cm_same_colour_with_pads_R3_b.png [P] z2.0/c1.3
spread b k=3: U4 in cm_flat_same_colour_Y1.png [P] z-0.6/c4.5; C7 in cm_flat_same_colour_R1.png [P] z0.3/c3.3; C7 in cm_same_colour_with_pads_R1.png [P] z0.5/c3.7; C7 in cm_same_colour_with_pads_R3_b.png [P] z0.8/c3.4; R1 in cm_same_colour_with_pads_R3_b.png [P] z1.5/c3.4
spread b k=4: U4 in cm_flat_same_colour_Y1.png [P] z-0.6/c4.5; UP in cm_same_colour_with_pads_UP.png [M] z3.9/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z3.9/c-0.0
spread b k=5: UP in cm_same_colour_with_pads_UP.png [M] z3.9/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z3.9/c-0.0
spread b k=6: UP in cm_same_colour_with_pads_UP.png [M] z3.9/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z3.9/c-0.0
spread b k=8: UP in cm_same_colour_with_pads_UP.png [M] z3.9/c-2.3; U4 in cm_same_colour_with_pads_U4.png [M] z3.9/c-0.0

a: worst present core drop U4: cm_flat_same_colour_Y1.png core 0.874 drop 4.52
b: worst present core drop U4: cm_flat_same_colour_Y1.png core 0.874 drop 4.52
```

</details>

### 🤖 Claude

The experiment has run, and no single k gets everything right under either spread method. There are no blind spots: every missing case is caught by one check or the other if each check gets its own k. The errors come from two concrete causes, described below.

All the numbers are in `results/normalized_drop/`: [summary.md](results/normalized_drop/summary.md), `scores.csv`, the 22 generated images, crops and examples. I've only shown the tables; I haven't picked k or the spread method.

## Spread hitting the floor (0.01)
- **Spread a** (median − min): 4 of 22 part-checks. These are the core check for UP, U4 and U2, and ZNCC for D3.
- **Spread b** (1.4826 × MAD): 6 of 22. These are the core check for UP, U4, U2 and L1, and ZNCC for Y1 and D3.

## Wrong verdicts per k

There are 387 present rows and 53 missing rows. "Missing" below counts all 53, including the transplant and Gemini sets.

| k | spread a: false alarms | spread a: misses | spread b: false alarms | spread b: misses |
|---|---|---|---|---|
| 2 | 3 | 0 | 22 | 0 |
| 3 | 1 | 1 | 5 | 0 |
| 4 | 1 | 3 | 1 | 2 |
| 5 | 0 | 4 | 0 | 2 |
| 6 | 0 | 5 | 0 | 2 |
| 8 | 0 | 8 | 0 | 2 |

- **Transplant and Gemini missing sets:** 0 misses at every k under both methods.
- **Control and Gemini lighting photo:** 0 false alarms at k ≥ 3 under both methods.
- **All misses** are in the colour-matched sets, mostly `same_colour_with_pads`. Spread b's 2 persistent misses are UP and U4 with pads.
- **Which check triggers:** in both methods "both" is the most common trigger, 53–71% depending on k. ZNCC alone accounts for 23–35%, core alone for 4–21%.

## The two error sources

**1. A missing neighbour contaminates the ring.** This is the single false alarm that survives up to k = 4:
- U4 is present but gets a core drop of 4.5 in `cm_flat_same_colour_Y1`.
- U4's ring is 66 px wide, so it reaches down into Y1's box. When Y1 is replaced by a flat body-coloured block, U4's core-vs-ring changes even though U4 is fine.
- This is the ring caveat raised earlier, now measured. It sets U4's worst present core drop to 4.52.

**2. Pads fool ZNCC, and the flat colour fools core.** These are the misses:

| missing case | ZNCC drop (spread a) | core drop (spread a) |
|---|---|---|
| U4 with pads | 2.7 | 0.0 |
| UP with pads | 3.5 | −2.3 |
| R4 with pads | 3.7 | −0.7 |
| R3_b with pads | 4.7 | 3.5 |

- The body-coloured fill keeps core-vs-ring at about the reference level, so core is blind to it. That's the case this set was built to test.
- So ZNCC must catch these alone, and its drop there is only 2.7–4.7.
- A single k applied to both checks has to sit below 2.7 for those, but above 4.52 for U4's contaminated core. There's no room for both.

## Separation per part, max(both drops), spread a

| part | worst present | min transplant | min gemini | min flat | min pads |
|---|---|---|---|---|---|
| UP | 1.18 | 57.4 | 61.3 | 9.7 | 3.5 |
| U4 | **4.52** | 28.1 | – | 8.5 | **2.7** |
| U2 | 0.91 | 54.4 | 54.9 | 29.6 | 6.2 |
| L1 | 1.34 | 38.7 | 36.3 | 18.6 | 13.9 |
| Y1 | 1.37 | 41.0 | 39.2 | 38.7 | 20.5 |
| D3 | 1.59 | 23.5 | 24.0 | 67.8 | 13.3 |
| C5_top | 0.89 | – | – | 19.0 | 7.6 |
| C7 | 0.93 | – | – | 14.8 | 5.3 |
| R1 | 2.02 | – | – | 41.4 | 11.8 |
| R3_b | 1.20 | – | – | 13.6 | 4.7 |
| R4 | 0.92 | – | – | 7.8 | 3.7 |

U4 is the only part whose worst present drop is above its smallest missing drop. The tables per check, and the same tables for spread b, are in the summary.

**About spread b's 22 false alarms at k = 2:** most are core drops of 2–3.7 on small passives (C7, R1) in images where a nearby part was edited. Their spread b is very small (C7 core: 0.02), so ordinary variation turns into a drop of 3 or more.

## Limitations
- **Pad detection is approximate:** 59 of UP's 64 pins were found, but only 6 of 16 on the bottom row. White silkscreen inside a box can also count as a pad.
- **Passives have no realistic missing cases;** their only missing evidence is the two colour-matched sets.
- **One seed:** 20 jitter copies, one perturbation per colour-matched image.

**What I added or changed for this experiment:**
- an `EXPERIMENTAL` section in [cv/config.py](cv/config.py), including `EXP_PAD_V_PERCENTILE = 65` (I raised it from 75 after UP's bottom pins were missed);
- [parts_experiment.json](data/dev/test_board_1/parts_experiment.json) with the 5 passive boxes, which I checked visually;
- [tools/make_colour_matched.py](tools/make_colour_matched.py) and [tools/normalized_drop.py](tools/normalized_drop.py).

Nothing in the app path changed, and nothing is committed yet. When you ask, I'll commit both `results/` and the summary, as you said.

**Open for you:**
- k and the spread method;
- whether each check gets its own k (the per-check tables show both checks separate cleanly on their own);
- how to handle ring contamination from neighbouring parts, for example by excluding other parts' boxes from the ring.

---

## 🧑 User

<pasted_content id="480c">
Follow-up to the normalized-drop experiment:
1. Ring fix: when building each part's ring, exclude all OTHER annotated boxes, each dilated by a few px (put the dilation in cv/config.py EXPERIMENTAL). Report how many ring pixels each part loses; warn if a ring drops below ~30% of its original area.
2. Increase jitter copies from 20 to 50.
3. Report SPREAD_FLOOR hits per part and check.
4. Re-run the same sets with median-min spread only, k in {2.0, 2.2, 2.4, 2.6, 2.8, 3.0}.
5. Same tables as before, plus: worst present drop with and without the neighbour-modified images, so we can see whether the ring fix removed the U4/C7/R1/R3_b false alarms.
Plan first, wait for OK, then STOP with the tables.
</pasted_content id="480c">

### 🤖 Claude

# Plan: normalized drop, follow-up run

## Changes (experiment only; `cv/score.py`, the API and production defaults stay untouched)

**[cv/config.py](cv/config.py), EXPERIMENTAL section:**
- `EXP_RING_EXCLUDE_DILATE_PX = 4`: other boxes grow by 4 px before being cut out of a ring.
- `EXP_RING_MIN_KEEP = 0.30`: warn when a ring keeps less than 30% of its area.
- `EXP_N_JITTER`: 20 → **50**.
- `EXP_K_VALUES`: (2, 3, 4, 5, 6, 8) → **(2.0, 2.2, 2.4, 2.6, 2.8, 3.0)**.

**[tools/normalized_drop.py](tools/normalized_drop.py):**
1. **Ring fix.** Core-vs-ring builds the ring as before (box + 25% of the short side, clipped to the image), then removes every **other** annotated box, each grown by 4 px.
   - This happens wherever a ring is built: in the 50 jitter copies and at the match position in each test photo.
   - Other boxes are in reference coordinates and don't move, since photos are aligned to the reference.
2. **Ring report**, per part: original ring pixels, pixels removed, and % kept, with a ⚠ when below 30%.
3. **Spread a (median − min) only.** The k values come from config.
4. **Floor hits, per part and check:** a table of spread a, with ✔ where the 0.01 floor was used.
5. **Same tables as before**, for spread a only:
   - separation per part (ZNCC, core, max);
   - verdicts per k, with false alarms per present set, misses per missing set, and trigger shares;
   - blind spots;
   - example crops.
6. **New: worst present drop with and without neighbour-modified images**, per part and check, for ZNCC, core and max.
   - **Neighbour-modified** = a present row where one of the image's missing parts overlaps this part's **original, unexcluded** ring or its search window, i.e. the area the part's checks look at.
   - It covers transplants and Gemini images as well as the colour-matched ones.
   - A small list shows which rows count as neighbour-modified, so the U4/C7/R1/R3_b cases can be followed directly.

**Colour-matched images:** not regenerated. Same 22 images and seeds, so the present and missing sets are identical to the first run.

## Questions
1. **Where should the output go?** I'd write to **`results/normalized_drop_v2/`** so run 1 stays intact for comparison; images would be read from run 1's folder rather than copied. The alternative is overwriting `results/normalized_drop/`.
2. **Is 4 px dilation OK?** It's fixed in pixels, which suits the 1264 px dev images. At 12 MP it would need scaling, but that's out of scope for this experiment.
3. **The colour-correction ring in `cv/score.py`** (gains for the histogram) has the same neighbour problem. It isn't used by this rule, so I'll leave it unchanged and note it as a follow-up. OK?

---

## 🧑 User

1. v2 2. ok 3. ok

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now the script: the ring exclusion, CLI options for the output and image folders, and the new tables.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py`

**🔧 PowerShell** — Run normalized-drop v2 experiment

```
.venv\Scripts\python.exe tools\normalized_drop.py data\dev\test_board_1
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
# Normalized drop, no decider: board #1 (normalized_drop_v2)

- jitter copies per part: 50
- spread: a = median-min; floor 0.01
- k: 2, 2.2, 2.4, 2.6, 2.8, 3
- ring fix: other boxes grown by 4 px are cut out of each ring
- colour-matched images: results\normalized_drop\images

## Ring pixels per part (at the reference position)

| part | ring px | removed | kept |  |
|---|---|---|---|---|
| UP | 136824 | 10491 | 92% |  |
| U4 | 64892 | 4386 | 93% |  |
| U2 | 47040 | 0 | 100% |  |
| L1 | 34768 | 0 | 100% |  |
| Y1 | 17856 | 396 | 98% |  |
| D3 | 13524 | 0 | 100% |  |
| C5_top | 2610 | 0 | 100% |  |
| C7 | 1272 | 0 | 100% |  |
| R1 | 1272 | 0 | 100% |  |
| R3_b | 1272 | 0 | 100% |  |
| R4 | 1540 | 0 | 100% |  |

Rings below 30% kept: none
... (172 more lines)
```

</details>

### 🤖 Claude

With the ring fix and 50 jitter copies, every k from 2.0 to 2.6 gets all 440 verdicts right: no false alarms, no misses. At k = 2.8 and 3.0 there's one miss, U4 with pads. I've only reported the tables; I haven't picked k.

The full output is in [results/normalized_drop_v2/summary.md](results/normalized_drop_v2/summary.md), with `scores.csv` next to it.

## 1. Ring fix: pixels lost per part

| part | ring px | removed | kept |
|---|---|---|---|
| UP | 136,824 | 10,491 | 92% |
| U4 | 64,892 | 4,386 | 93% |
| Y1 | 17,856 | 396 | 98% |
| other 8 parts | | 0 | 100% |

No ring dropped below 30%, so there are no warnings.

## 3. Floor hits (spread a, 50 copies)
2 of 22 part-checks: the core check for **U4** and **U2**. In run 1 there were 4, with UP core and D3 ZNCC as well. Spread a is median − min, so with more copies the minimum goes lower and the spread grows. That's why fewer checks hit the floor.

## 5. Did the ring fix remove the false alarms?

Worst present drop, max(both checks):

| part | run 1 (20 copies, no ring fix) | v2: all present rows | v2: without neighbour-modified rows |
|---|---|---|---|
| **U4** | **4.52** | **1.04** | 1.04 |
| UP | 1.18 | 1.12 | 1.05 |
| Y1 | 1.37 | 1.12 | 1.12 |
| C7 | 0.93 | 0.92 | 0.92 |
| R1 | 2.02 | 0.92 | 0.92 |
| R3_b | 1.20 | 0.95 | 0.95 |

- **U4:** the core drop in the Y1-edited images fell from 4.52 to 0.74, so its false alarm is gone. Its worst row is now `tp_07_U2_D3` on ZNCC (1.04), not a neighbour-edited image.
- **C7, R1, R3_b** have no neighbour-modified rows at all; nothing annotated overlaps their windows or rings.
  - In run 1 their false alarms came from spread **b** (tiny MAD spreads), which this run doesn't use.
  - The spread-a false alarm, R1 at 2.02, came from noise. With 50 copies its spread is wider, and it falls to 0.92.
  - So for these parts the improvement comes from the 50 copies, not the ring fix.
- **UP** still shows a neighbour effect on the core check: 1.12 with neighbour rows, 0.47 without. That remains well below any k tested.

## 4. Verdicts per k (spread a)

| k | false alarms (387 present) | misses (53 missing) | core only / ZNCC only / both |
|---|---|---|---|
| 2.0 | 0 | 0 | 2% / 28% / 70% |
| 2.2 | 0 | 0 | 2% / 30% / 68% |
| 2.4 | 0 | 0 | 2% / 30% / 68% |
| 2.6 | 0 | 0 | 2% / 32% / 66% |
| 2.8 | 0 | 1 (U4 with pads: ZNCC 2.78, core 0.0) | 4% / 35% / 62% |
| 3.0 | 0 | 1 (same) | 4% / 37% / 60% |

**Blind spots:** none.

## Separation, max(both drops)
- **Highest present drop, any part:** 1.12 (UP and Y1).
- **Lowest missing drop, any part:**
  - 2.78, U4 with pads;
  - 3.02, UP with pads;
  - 3.73, R3_b with pads.
- So on this data every k between 1.12 and 2.78 gives zero errors.

**Cases that rely on one check alone:**
- **ZNCC alone:** U4 with pads (core 0.0), and UP, U2, L1, D3, R4 with pads (core near 0 or negative).
- **Core alone:** missing UP in the Gemini lighting photo, ZNCC drop 1.72 against core drop 64.9.

**The larger N cut both ways.** With 50 copies spread a is wider, so missing drops shrank too: transplant UP's ZNCC went from 3.27 to 2.79, and UP with pads from 3.54 to 3.02. Under median − min, the k scale depends on the number of copies, so a k chosen now is tied to N = 50.

## Changes for this run (not committed)
- **[cv/config.py](cv/config.py), EXPERIMENTAL section:**
  - `EXP_RING_EXCLUDE_DILATE_PX = 4`;
  - `EXP_RING_MIN_KEEP = 0.30`;
  - `EXP_N_JITTER = 50`;
  - the new k values.
- **[tools/normalized_drop.py](tools/normalized_drop.py):**
  - the ring exclusion;
  - `--out`, `--images`, `--methods` and `--no-ring-exclude`, so run 1 can still be reproduced;
  - the ring, floor and neighbour tables, and a list of wrong verdicts per k.
- **Colour-matched images:** reused from run 1.

## Your call
- k, within the zero-error range;
- whether to adopt this rule, which would mean rewording locked decisions 4 and 5;
- whether to commit `results/` (both runs) and the tools now.

---

## 🧑 User

We've dropped the HSV colour histogram as a decision signal (DECISIONS.md #9). Remove the histogram scoring, its cut-offs and its config entries, and update tests. Before touching anything: explain what the "colour-correction ring (histogram gains)" in cv/score.py does and whether the normalized_drop_v2 results depend on it. Don't remove that part until I decide.

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
1	# DECISIONS
2	
3	Every checkpoint decision is logged here.
4	
5	| # | DECISION | WHY | REJECTED |
6	|---|----------|-----|----------|
7	| 1 | Use Python 3.14 (not 3.12) | App runs only on my own laptop, which has 3.14.4; all pinned deps install on it | Python 3.12 (would need an extra install for no benefit) |
8	| 2 | Pin direct dependencies only in `requirements.txt` | Short list I can explain; transitive versions resolved by pip | Full `pip freeze` (noisy, carried scikit-image + non-headless OpenCV) |
9	| 3 | CP2: keep target short side 96 | Every part separates on ZNCC (worst gap UP 0.047); present parts >= 0.81; ZNCC 15 ms per 12 MP photo | 32/48/64 (UP aliasing at 48) |
10	| 4 | CP2: ZNCC in grayscale | Shape is ZNCC's job, colour is the histogram's; ~2-3x faster | Colour ZNCC (double-counts colour) |
11	| 5 | CP2: histogram greyish = colourfulness (max-min B,G,R) < 25, brightness relative to box median | Present U4 under lighting change 0.80 -> 0.30; worst margin -0.06 -> +0.32 | HSV saturation >= 40 with absolute brightness bins; chroma 15 (worse) / 40 (box ~90% grey) |
12	| 6 | CP2: per-part colour correction (B,G,R gains from surrounding ring, clamped 0.5-2) before histogram | +-10% tints: present parts 0.60-0.75 -> <= 0.04; dev margins equal or better | Global mean gains (uneven light, Y1 0.31); global median (margin -0.26); no correction |
13	| 7 | CP2: keep histogram in fusion; per-part "unchanged" cut-off set by calibration (step 2.5) | After fixes, colour-distinct parts: present <= 0.23, missing >= 0.48 | Leaving histogram out of the verdict |
14
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
1	"""Per-part scores: how well a test photo matches the reference at each part.
2	
3	Two scores per part (locked decision 3), combined later by ZNCC-first fusion
4	(cv/inspect.py):
5	
6	- **ZNCC** (``matchTemplate`` with ``TM_CCOEFF_NORMED``) of the part's reference
7	  template slid over its search window in the test photo. Zero-mean and
8	  normalised, so a global brightness/contrast change (another lamp, auto
9	  exposure) leaves it unchanged; only a change in the *pattern* lowers it. The
10	  sliding search absorbs camera drift up to the tolerance. Computed in
11	  **grayscale**: ZNCC should judge shape/structure; colour is the histogram's
12	  job, and using colour in both would count the same evidence twice. Grayscale
13	  is also ~3x faster.
14	- **HSV histogram** of the box at its *expected* position, compared with the
15	  reference box by Bhattacharyya distance (0 = same, 1 = disjoint). Position-free
16	  inside the box, so it is a second opinion that does not depend on the match.
17	  Colourful pixels go into a hue x saturation histogram; greyish pixels (hue is
18	  meaningless for them) go into brightness bins, brightness taken relative to
19	  the region's median so exposure changes cancel out. Both halves share one
20	  vector normalised to sum 1, so the split between "coloured" and "grey" also
21	  counts. Before the histogram, the test box is colour-corrected with
22	  per-channel gains from the ring of board around the part, so a white-balance
23	  tint between photos does not look like a change.
24	
25	Work is split into ``prepare_part`` (once per part, from the reference; reused
... (216 more lines)
```

</details>

**🔧 Grep**

`\.hist\b|gains|ref_hist|colour_distinct|ring_distance|hsv_histogram|bhattacharyya|ring_mask|HIST_|WB_GAIN|COLOUR_DISTINCT|RING_WIDTH`

<details><summary>result</summary>

```
cv\config.py:41:# Starting values (step 2.4); tuned at CP2/CP3 against the dev numbers.
cv\config.py:52:HIST_CHROMA_MIN = 25
cv\config.py:56:HIST_HUE_BINS = 18
cv\config.py:57:HIST_SAT_BINS = 4
cv\config.py:62:HIST_VAL_BINS = 8
cv\config.py:64:# colour_distinct compares the part's box with a ring of board around it.
cv\config.py:67:RING_WIDTH_FRAC = 0.25
cv\config.py:69:# Colour correction before the histogram: per-channel gains = reference ring
cv\config.py:76:WB_GAIN_MIN = 0.5
cv\config.py:77:WB_GAIN_MAX = 2.0
cv\config.py:126:# which the part counts as colour_distinct: a missing part would then change
cv\config.py:128:COLOUR_DISTINCT_MIN = 0.5
cv\regions.py:54:    """Check a parsed parts.json against the CP1 rules; raise PartsError on the first problem."""
cv\regions.py:198:    against ``template_rect`` (not the raw box), so the rounding of the
cv\score.py:22:  per-channel gains from the ring of board around the part, so a white-balance
cv\score.py:46:    ref_hist: np.ndarray  # HSV histogram of the reference box (sums to 1)
cv\score.py:47:    ring_distance: float  # Bhattacharyya distance box vs surrounding ring
cv\score.py:48:    colour_distinct: bool
cv\score.py:66:    gains: tuple[float, float, float]  # B, G, R colour-correction gains applied before the histogram
cv\score.py:71:def hsv_histogram(bgr: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
cv\score.py:88:    coloured = sel & (chroma >= config.HIST_CHROMA_MIN)
cv\score.py:89:    grey = sel & (chroma < config.HIST_CHROMA_MIN)
cv\score.py:93:        bins=(config.HIST_HUE_BINS, config.HIST_SAT_BINS),
cv\score.py:98:    vh, _ = np.histogram(v_rel, bins=config.HIST_VAL_BINS, range=(0, 256))
cv\score.py:104:def bhattacharyya(p: np.ndarray, q: np.ndarray) -> float:
... (59 more lines)
```

</details>

### 🤖 Claude

I haven't changed anything yet. First, a problem: **DECISIONS.md has only entries 1–7**; there's no #9 (or #8). The newest entry, #7, says the opposite: "keep histogram in fusion". Could you add #9 (and #8 if there is one), or tell me what they say, so the log matches the change?

## What the colour-correction ring does

It lives in `score_part` in [cv/score.py:233-235](cv/score.py#L233-L235) and has three steps:

1. **Once per part, from the reference** ([prepare_part](cv/score.py#L173)): take the ring of board around the box (25% of the short side wide, box excluded) and store its average B, G and R as `ref_ring_mean`.
2. **Per test photo:** take the same ring at the **expected** position (not the match position) and average its B, G and R. The gains are reference ÷ test, one per channel, clamped to 0.5–2.
3. **Multiply the test box by those gains**, then build its histogram and compare it with the reference box's histogram (Bhattacharyya). The gains are also returned as `PartScore.gains`.

Its only purpose was to stop a white-balance tint from looking like a histogram change (DECISIONS #6: ±10% tints went from 0.60–0.75 to 0.04 or below). **It feeds nothing except `PartScore.hist`.** ZNCC is computed before it, on the uncorrected grayscale window, and the match position doesn't use it either.

## Do the normalized_drop_v2 results depend on it?
**No.** From `score_part`, [tools/normalized_drop.py](tools/normalized_drop.py) uses only `zncc` and `box` (the match position); it never reads `.hist` or `.gains`. Its core check is its own function: core against ring on the **uncorrected** test photo. The gains are computed on every call, but nothing in v2 reads them. Removing them changes no v2 number; it only saves time.

## v2 does depend on other parts of the histogram code
"Remove the histogram scoring" has to be drawn carefully, because the core-vs-ring check is built from the same pieces:

| piece | used by the dropped histogram score | used by core-vs-ring (v2) | used elsewhere |
|---|---|---|---|
| `hsv_histogram`, `bhattacharyya` | yes | **yes**, the core-vs-ring distance | |
| `ring_mask`, `RING_WIDTH_FRAC` | yes | **yes**, ring shape | |
| `HIST_CHROMA_MIN`, `HIST_HUE_BINS`, `HIST_SAT_BINS`, `HIST_VAL_BINS` | yes | **yes**, inside `hsv_histogram` | `HIST_CHROMA_MIN`: pad detection in make_colour_matched |
| `ref_hist`, `PartScore.hist`, the histogram calculation in `score_part` | yes | no | score_dump columns, 6 tests |
| colour gains: `ring_mean`, `colour_gains`, `apply_gains`, `WB_GAIN_*`, `ref_ring_mean`, `ring_rect`, `ring_sel`, `PartScore.gains` | yes | no | 2 tests |
| `colour_distinct`, `ring_distance`, `COLOUR_DISTINCT_MIN` | yes, it decided whether the histogram could clear a part | no | score_dump column, 1 test |
| histogram cut-offs | planned for step 2.5, never written | | |

## What I'd remove, and what needs your decision

**Remove now** (only the dropped histogram score uses these):
- `ref_hist`, `PartScore.hist`, and the histogram calculation in `score_part`;
- the histogram columns and summary in `tools/score_dump.py`;
- the histogram tests in `tests/test_score.py`: self-match `hist ≈ 0`, painted-out `hist > 0.5`, and the exposure test.

**Keep:** `hsv_histogram`, `bhattacharyya`, `ring_mask` and their config entries (`HIST_*`, `RING_WIDTH_FRAC`), because core-vs-ring needs them. I'd rename the config section from "histogram" to "colour comparison (core-vs-ring)" so it doesn't look like dead code, and keep the tests that check those functions directly.

**Your decision:**
1. **The colour-correction ring (gains).** Keep or remove; it's unused once the histogram score is gone. I'll leave it as is until you say.
2. **`colour_distinct`.** Its only job was gating the histogram's "clear" path, and v2's "no decider" rule doesn't use it. Remove it with the histogram, or keep it as an informational flag?
3. **CLAUDE.md locked decisions 3 and 4** still describe the histogram and ZNCC-first fusion. Should I update the wording now, or wait until the v2 rule is adopted?

---

## 🧑 User

1. and 2. keep them in a new folder, so that we can use it later if needed. if the app works fine then we'll drop the folder
3. update after vs rule is adopted

### 🤖 Claude

Plan: a new `cv/parked/` package holds the colour gains and `colour_distinct`. Nothing in the app imports it, so it can be deleted in one go once the app works. Its config values move to a PARKED section of `cv/config.py`, its tests to `tests/test_parked.py`, and the rest of the histogram score comes out. First the current config:

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
38	TOO_SMALL_PX = 16
39	
40	# --- Scoring (cv/score.py) ----------------------------------------------------------
41	# Starting values (step 2.4); tuned at CP2/CP3 against the dev numbers.
42	
43	# Pixels whose colourfulness (max - min of B, G, R, 0-255) is below this are
44	# "greyish": black chip bodies, silver solder, white silkscreen. Their hue is
45	# noise, so they are binned by brightness instead of by hue.
46	# Colourfulness, not HSV saturation: saturation = (max - min) / max, so for a
47	# dark pixel a slight lighting tint gives a large saturation. With S >= 40, U4's
48	# dark body (77% grey in the reference) became 88% "coloured" under the
49	# lighting change and present U4 scored 0.80, above missing U4 (0.74). With
50	# colourfulness >= 25 it scores 0.30. 15 separated worse (worst margin 0.22 vs
51	# 0.32); 40 was similar (0.36) but leaves ~90% of every box grey.
52	HIST_CHROMA_MIN = 25
53	
54	# Coloured pixels: 2D hue x saturation histogram. 18 hue bins = 10 degrees each
55	# (OpenCV hue runs 0-179), coarse enough to survive white-balance drift.
56	HIST_HUE_BINS = 18
57	HIST_SAT_BINS = 4
58	
59	# Greyish pixels: brightness bins. Brightness is taken relative to the median
60	# brightness of the region (median -> 128), so an exposure change does not slide
61	# pixels across bin edges (present UP had 0.43 with absolute bins, 0.12 relative).
62	HIST_VAL_BINS = 8
... (20 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
112	# (tools/make_colour_matched.py), standing in for "same camera, new shot".
113	EXP_PERTURB_ROT_DEG = 0.5
114	EXP_PERTURB_SHIFT_PX = 4.0
115	EXP_PERTURB_BRIGHTNESS = 0.10
116	EXP_PERTURB_TINT = 0.05
117	EXP_PERTURB_BLUR_MAX = 1.0
118	EXP_PERTURB_NOISE = 2.0
119	
120	# Pad detection for same_colour_with_pads: metal = low colourfulness and V above
121	# this percentile of the box. 75 found 47 of UP's 64 pins (bottom row missed);
122	# 65 finds 59; 55 starts picking up white silkscreen (L1: 3 -> 18 regions).
123	EXP_PAD_V_PERCENTILE = 65
124	
125	# Bhattacharyya distance (0 = same, 1 = disjoint) between box and ring above
126	# which the part counts as colour_distinct: a missing part would then change
127	# the box's colours, so an unchanged histogram is evidence the part is there.
128	COLOUR_DISTINCT_MIN = 0.5
129
```

</details>

### 🤖 Claude

`COLOUR_DISTINCT_MIN` had ended up at the bottom of the file, below the EXPERIMENTAL section; that was my earlier insert. Reorganising the config:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully.
```

</details>

### 🤖 Claude

Now the parked package:

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\parked\__init__.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\parked\colour_gains.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\parked\colour_distinct.py`

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\parked\__init__.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\parked\colour_gains.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\parked\colour_distinct.py (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now `cv/score.py` without the histogram score:

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Next, `tools/normalized_drop.py` used `model.ring_rect`, so it now computes the ring rectangle itself:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\normalized_drop.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now `tools/score_dump.py`:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\score_dump.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\score_dump.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\score_dump.py`

**🔧 Grep**

`hist|colour|histogram`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\score_dump.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\score_dump.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\score_dump.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
1:"""Print per-part ZNCC + histogram scores for every labelled test photo of a dev board.
5:Evidence for CP2: do present and missing parts separate, and is the histogram
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\score_dump.py`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tools\score_dump.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\score_dump.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
1	"""Print per-part ZNCC scores for every labelled test photo of a dev board.
2	
3	    python tools/score_dump.py data/dev/test_board_1 [--timing] [--csv out.csv]
4	
5	Evidence for CP2: do present and missing parts separate, and is the histogram
6	needed? ``--timing`` adds the ZNCC time per photo for several target short
7	sides (evidence for TARGET_SHORT_SIDE, AI_COLLAB decision 7).
8	"""
9	
10	from __future__ import annotations
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\score_dump.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\score_dump.py has been updated successfully.
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

<details><summary>result</summary>

```
60	def with_chip(img: np.ndarray, colour=(25, 25, 25)) -> np.ndarray:
61	    out = img.copy()
62	    x, y, w, h = CHIP
63	    cv2.rectangle(out, (x + 10, y + 12), (x + w - 10, y + h - 12), colour, -1)
64	    for px in range(x + 14, x + w - 12, 10):  # pins top and bottom
65	        cv2.rectangle(out, (px, y), (px + 4, y + 11), (190, 190, 190), -1)
66	        cv2.rectangle(out, (px, y + h - 11), (px + 4, y + h - 1), (190, 190, 190), -1)
67	    return out
68	
69	
70	# --- Histogram ----------------------------------------------------------------------
71	
72	def test_histogram_sums_to_one(reference) -> None:
73	    vec = hsv_histogram(reference[100:300, 100:300])
74	    assert vec.sum() == pytest.approx(1.0, abs=1e-5)
75	    assert (vec >= 0).all()
76	
77	
78	def test_empty_selection_gives_zeros_and_max_distance(reference) -> None:
79	    vec = hsv_histogram(reference[:10, :10], np.zeros((10, 10), np.uint8))
80	    assert vec.sum() == 0
81	    assert bhattacharyya(vec, hsv_histogram(reference[:10, :10])) == 1.0
82	
83	
84	@pytest.mark.parametrize("gain", [0.8, 1.2, 1.4])
... (85 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
1	"""Tests for cv/score.py: ZNCC search, HSV histogram, colour_distinct."""
2	
3	from __future__ import annotations
4	
5	from pathlib import Path
6	
7	import cv2
8	import numpy as np
9	import pytest
10	
11	from cv.io import load_image
12	from cv.regions import Part, load_parts, make_region, make_regions
13	from cv.score import (
14	    bhattacharyya,
15	    colour_distance_to_ring,
16	    hsv_histogram,
17	    prepare_part,
18	    prepare_parts,
19	    score_image,
20	    score_part,
21	)
22	
23	BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"
24	SIZE = (1264, 848)
25	
... (20 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_parked.py`

**🔧 PowerShell** — Run the full test suite

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_parked.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
        at 255. Matters for core-vs-ring, which compares histograms within a photo.
        """
        lit = np.clip(reference.astype(np.float32) * gain, 0, 255).astype(np.uint8)
        for p in parts.parts:
            x, y, w, h = p.box
            d = bhattacharyya(hsv_histogram(reference[y:y + h, x:x + w]), hsv_histogram(lit[y:y + h, x:x + w]))
>           assert d < 0.25, (p.name, d)
E           AssertionError: ('Y1', 0.2796372394770937)
E           assert 0.2796372394770937 < 0.25

tests\test_score.py:97: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_score.py::test_exposure_change_keeps_histogram_close[1.2]
FAILED tests/test_score.py::test_exposure_change_keeps_histogram_close[1.4]
2 failed, 80 passed in 3.13s
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

**🔧 PowerShell** — Run tests and the score dump

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 5; .venv\Scripts\python.exe tools\score_dump.py data\dev\test_board_1 | Select-Object -Last 20
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
........................................................................ [ 87%]
..........                                                               [100%]
82 passed in 2.46s
== Separation per part (all sources) ==
  ZNCC: min over present vs max over missing (gap > 0 = a single cut-off separates them)
  part   nP  nM   minP   maxM    gap
  UP     13   5  0.813  0.766  0.047
  U4     17   1  0.878  0.611  0.268
  U2     12   6  0.953  0.727  0.225
  L1     12   6  0.941  0.416  0.525
  Y1     12   6  0.956  0.449  0.507
  D3     11   7  0.981  0.752  0.229

== ZNCC by source: min present / max missing ==
  part             gemini         perturbed        transplant
  UP       0.998 / 0.766     0.859 / -         0.813 / 0.691 
  U4       0.997 / -         0.917 / -         0.878 / 0.611 
  U2       0.997 / 0.727     0.964 / -         0.953 / 0.727 
  L1       0.995 / 0.416     0.941 / -         0.947 / 0.416 
  Y1       0.984 / 0.449     0.959 / -         0.956 / 0.384 
  D3       0.995 / 0.747     0.985 / -         0.981 / 0.752 

  matches at the search-window edge: 0
```

</details>

### 🤖 Claude

Tests pass and ZNCC is unchanged. Next I'll re-run the v2 experiment into a scratch folder and compare its CSV with the committed v2 results, to confirm nothing it depends on moved:

**🔧 PowerShell** — Re-run v2 into scratch and compare CSV hashes

```
$s = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\v2_check"; .venv\Scripts\python.exe tools\normalized_drop.py data\dev\test_board_1 --out $s | Out-Null; $a = Get-FileHash results\normalized_drop_v2\scores.csv; $b = Get-FileHash "$s\scores.csv"; "v2 original: $($a.Hash)"; "after change: $($b.Hash)"; "identical: $($a.Hash -eq $b.Hash)"
```

<details><summary>result</summary>

```
v2 original: 704010DDA59B967A1D4EBC420CC8C04203D0479B663F879295A618102DA005EE
after change: 704010DDA59B967A1D4EBC420CC8C04203D0479B663F879295A618102DA005EE
identical: True
```

</details>

### 🤖 Claude

The histogram score is gone, the colour gains and `colour_distinct` are parked in `cv/parked/`, and the v2 results are unchanged. Re-running the v2 experiment gives a byte-identical `scores.csv`. All 82 tests pass, and score_dump's ZNCC numbers are the same as before.

**What was removed:**
- **[cv/score.py](cv/score.py):**
  - `PartModel` now holds only the region and the grayscale template;
  - `PartScore` holds `zncc`, `shift`, `box` and `at_edge`; `hist` and `gains` are gone;
  - `score_part` now does only the ZNCC search.
- **[tools/score_dump.py](tools/score_dump.py):** the histogram columns, the histogram summary, and the ring and `colour_distinct` columns.
- **Tests:** the histogram assertions in the self-match and painted-out tests.
- **Histogram cut-offs:** there was no code to remove; they were planned for step 2.5 and never written.

**What stays:** `hsv_histogram`, `bhattacharyya` and `ring_mask`, because core-vs-ring needs them.
- Their config section is renamed "Colour comparison", with `HIST_*` and `RING_WIDTH_FRAC` unchanged.
- The exposure test now checks `hsv_histogram` directly, on the same shrunk box as at CP2. At full resolution Y1 reaches 0.28, because fewer of its clipped pixels get averaged away.
- I added a `ring_mask` test.

**What's parked, in the new [cv/parked/](cv/parked/) folder** (nothing outside the folder and its tests imports it):
- `colour_gains.py`: the ring gains, with a usage example in the docstring.
- `colour_distinct.py`: the box-against-ring distance and the 0.5 threshold.
- `WB_GAIN_*` and `COLOUR_DISTINCT_MIN` are in a PARKED section of [cv/config.py](cv/config.py). `COLOUR_DISTINCT_MIN` had ended up below the EXPERIMENTAL section after one of my earlier edits; it's back with the rest of the parked values.
- [tests/test_parked.py](tests/test_parked.py) holds the tint and clamp tests, the red/green `colour_distinct` test, and a check of board #1's values (only U2 isn't distinct).
- The docstrings say how to remove it later: delete the folder, `tests/test_parked.py` and the PARKED config section.

**Also changed:** [tools/normalized_drop.py](tools/normalized_drop.py) now builds the ring rectangle itself, since `PartModel` no longer carries it.

**Still open:**
- **DECISIONS.md still has no #9 (or #8).** The log should say why the histogram was dropped; could you add it, or tell me what it says?
- **Left as they are until the rule is adopted:** CLAUDE.md decisions 3 and 4 (your call), and two other places that still describe the histogram cut-offs and `colour_distinct` in calibration: ARCHITECTURE.md "calibration.json" and the ROADMAP 2.5 line.

Nothing is committed. Suggested message: `step 2.5 prep: drop histogram score, park colour gains + colour_distinct in cv/parked/`

---

## 🧑 User

add this as to decision.md : DECISION: Drop the colour histogram; the core-vs-ring check replaces it | WHY: the histogram could only clear ZNCC false alarms, but the real failure was misses on large ICs; core-vs-ring compares colour within the same photo and can flag a missing part; zero errors on board #1 without the histogram | REJECTED: histogram as a third signal, histogram as clear-only backup

update everything to the new method

**🔧 Grep**

`histogram|ZNCC-first|colour_distinct|reliable|fake|inpaint|cut-off|Bhattacharyya`

<details><summary>result</summary>

```
AI_COLLAB.md:2:AI suggested: ZNCC as the main score, colour histogram as the second score, and SSIM only for drawing the heatmap.
AI_COLLAB.md:27:AI suggested: To use colour HSV histogram as + ZNCC to decide for missing parts.
AI_COLLAB.md:28:I decided: To use ZNCC for the main comparison and only to fall back on histogram if ZNCC marks part as missing.
AI_COLLAB.md:30:the same board taken the same way) ZNCC should be enough and use histogram only as a backup check, hence saving time and computation.
AI_COLLAB.md:35:AI: ZNCC as the main score, colour histogram as the second score, and SSIM only for drawing the heatmap.
AI_COLLAB.md:52:AI suggested: build `tools/paint_out.py` to make extra "missing" test images by inpainting part boxes with OpenCV (Telea).
AI_COLLAB.md:53:I decided: to drop inpainting and make the extra test images myself by pasting each missing part's crop from the Gemini images into the reference (colour-matched, soft edges), then applying the perturbation with a new random seed for each image.
AI_COLLAB.md:54:Why: the inpainted boxes came out as an obvious smooth "X" smear and also wiped out the solder pads and silkscreen, which stay on a real board when a part is removed. That makes missing parts far too easy to detect and would make the results look better than they are. Inpainting is also partly circular evidence, because calibration uses inpainted fakes too.
AI_COLLAB.md:60:Me: i got the test pictures generated with AI, paste each missing part's crop from your Gemini images into the reference (colour-matched, with soft edges), then apply the perturbation with a new random seed for each image. so you can remove the inpainting step
ARCHITECTURE.md:31:### `calibration.json`: computed per-part cut-offs (written by calibration only)
ARCHITECTURE.md:35:the ZNCC and histogram cut-offs and the `reliable`, `too_small` and
ARCHITECTURE.md:36:`colour_distinct` flags.
CLAUDE.md:27:3. Scoring: ZNCC (`matchTemplate` TM_CCOEFF_NORMED over a local search window) main; HSV histogram (low-colourfulness pixels, max−min of B,G,R < 25, binned by brightness relative to the box median; Bhattacharyya; after per-part colour correction with B,G,R gains from the surrounding ring) second. No SSIM/heatmap in main UI.
CLAUDE.md:28:4. **ZNCC-first fusion**: ZNCC high → PRESENT; ZNCC low + hist changed → MISSING; ZNCC low + hist unchanged → PRESENT only if part is `colour_distinct`, else MISSING. The histogram can only clear a part, never flag one.
CLAUDE.md:29:5. Thresholds: per part, calibrated at annotation time from ~20 jittered copies of the padded crop; clamped by global floor/ceiling in config; `reliable` and `too_small` flags; board-level quality warning.
CLAUDE.md:38:- `POST /profiles/{id}/inspect` (≤3 photos) → per photo: overall verdict, alignment/quality status, per part: name, box, verdict, zncc, hist, cut-offs
DECISIONS.md:10:| 4 | CP2: ZNCC in grayscale | Shape is ZNCC's job, colour is the histogram's; ~2-3x faster | Colour ZNCC (double-counts colour) |
DECISIONS.md:11:| 5 | CP2: histogram greyish = colourfulness (max-min B,G,R) < 25, brightness relative to box median | Present U4 under lighting change 0.80 -> 0.30; worst margin -0.06 -> +0.32 | HSV saturation >= 40 with absolute brightness bins; chroma 15 (worse) / 40 (box ~90% grey) |
DECISIONS.md:12:| 6 | CP2: per-part colour correction (B,G,R gains from surrounding ring, clamped 0.5-2) before histogram | +-10% tints: present parts 0.60-0.75 -> <= 0.04; dev margins equal or better | Global mean gains (uneven light, Y1 0.31); global median (margin -0.26); no correction |
DECISIONS.md:13:| 7 | CP2: keep histogram in fusion; per-part "unchanged" cut-off set by calibration (step 2.5) | After fixes, colour-distinct parts: present <= 0.23, missing >= 0.48 | Leaving histogram out of the verdict |
ROADMAP.md:19:- **ZNCC-first fusion** — ZNCC (pattern match) decides each part. ZNCC high → PRESENT. ZNCC low + colour histogram changed → MISSING. ZNCC low + histogram unchanged → PRESENT only if the part's colour stands out from the surrounding board, otherwise MISSING. The histogram can only clear a part, never flag one.
ROADMAP.md:37:- [x] ~~**1.3** `tools/paint_out.py`: makes synthetic "missing" copies by inpainting chosen boxes (quick extra cases).~~ *Dropped: Telea fills left an obvious "X" smear and wiped pads/silkscreen (too easy to detect). Replaced by my own composites: Gemini missing-part crops pasted into the reference (colour-matched, soft edges) + perturbation with a new random seed per image.*
ROADMAP.md:49:- [x] **2.4 `cv/score.py`** — ZNCC via `matchTemplate` over local search window (tolerance in full-res px × s); HSV histogram (low-saturation pixels binned by brightness) + Bhattacharyya at expected position; `colour_distinct` (part vs surrounding ring).
ROADMAP.md:51:- [x] ⛔ **CP2 — day-1 test:** *(done: 96 kept; all parts separate on ZNCC, tightest UP gap 0.047; histogram kept with colourfulness split, relative brightness and ring colour correction; per-part "unchanged" cut-off set in calibration. DECISIONS 3-7)* look at the numbers. Do present/missing separate (≈0.8+ vs ≈0.3)? Is the histogram needed now or later? Which target scale (32/48/64)? → log evidence for AI_COLLAB.
ROADMAP.md:59:  - *From step 2.4 (histogram): with HSV saturation >= 40 + absolute brightness bins, present U4 in the lighting photo scored 0.80, above missing U4 (0.74). Switched to colourfulness (max-min of B,G,R) >= 25 + brightness relative to the box median: worst margin of a colour-distinct part went from -0.06 to +0.32 (present max 0.30, missing min 0.47). Exposure changes x0.8-x1.4 now stay <= 0.22. **Not handled: white-balance tints** (+-10% R/B gives 0.22-0.75 on present parts).*
... (76 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\DECISIONS.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

### 🤖 Claude

Now ROADMAP.md:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now ARCHITECTURE.md's `calibration.json` section:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md has been updated successfully.
```

</details>

### 🤖 Claude

Last, AI_COLLAB.md. Your standing rule is to log decisions you make on your own, and "pins locate, centre decides" was your idea against my suggestion, so I'm adding it as Decision 8:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

**🔧 Grep**

`ZNCC-first|hist(ogram)? cut|\bhist\b|colour_distinct`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
CLAUDE.md:27:[Omitted long matching line]
ROADMAP.md:20:- **Normalized-drop fusion** — per part, each check (ZNCC, core-vs-ring) has a "present" median and spread from calibration jitter. `drop = (median − score) / max(median − min, floor)`. MISSING if either check's drop > k, else PRESENT. No decider: either check can flag a part. *(Replaced ZNCC-first fusion with an HSV histogram that could only clear a part, DECISIONS #8.)*
ROADMAP.md:50:- [x] **2.4 `cv/score.py`** — ZNCC via `matchTemplate` over local search window (tolerance in full-res px × s); HSV histogram (low-saturation pixels binned by brightness) + Bhattacharyya at expected position; `colour_distinct` (part vs surrounding ring). *(Histogram score later dropped for core-vs-ring, DECISIONS #8; colour gains + `colour_distinct` parked in `cv/parked/`.)*
ROADMAP.md:51:  *Check:* `tools/score_dump.py` prints per-part ZNCC + hist for present vs missing on board #1, **plus ZNCC timing per photo for target sides 32/48/64/96/full-res at dev and 12 MP size** (evidence for decision 7).
cv\config.py:129:# which a part counts as colour_distinct (its colours differ from the board).
cv\config.py:130:# Gated the histogram's "clear a part" path in the old ZNCC-first fusion.
cv\parked\__init__.py:7:- colour_distinct.py: does a part's colour stand out from the board around it.
cv\parked\colour_distinct.py:3:Gated the histogram's "clear a part" path in the old ZNCC-first fusion: an
cv\parked\colour_distinct.py:29:def is_colour_distinct(reference: np.ndarray, box: tuple[int, int, int, int]) -> bool:
cv\score.py:19:signal; its colour correction and colour_distinct are parked in cv/parked/.
```

</details>

### 🤖 Claude

DECISIONS.md and all the planning docs now describe the new method. Only documentation changed in this round; there's no new code and nothing is committed.

**DECISIONS.md:**
- Your text is entry **#8**, not #9, because the log only went up to #7. Tell me if you meant to keep #8 free for something else.
- I tagged #6 "*parked in cv/parked/*" and #7 "*superseded by #8*", so the older rows don't read as current.

**CLAUDE.md, locked decisions:**
- **#3 (scoring):** two checks, both "higher = present". ZNCC finds the match position; core-vs-ring compares the box's middle 60% with the ring at that position, other boxes plus 4 px cut out of the ring. The histogram score is noted as dropped (#8), with gains and `colour_distinct` parked.
- **#4:** now **normalized-drop fusion**: `drop = (jitter median − score) / max(median − min, floor)`, MISSING if either drop > k, no decider.
- **#5:** 50 jitter copies, the median − min spread with a floor, one global k chosen at CP3, `too_small`, and `reliable` (its definition is left to the step 2.5 plan; inpainting is gone).
- **API contract (CLAUDE.md):** the per-part fields in `POST /inspect` change from `zncc, hist, cut-offs` to `zncc, core-vs-ring, both drops, k (and which check triggered)`. CLAUDE.md says the contract only changes with your approval, and I read "update everything" as that approval. Say if you want it reverted.

**ROADMAP.md:**
- **Terms:** "ZNCC-first fusion" is replaced by definitions of core-vs-ring and normalized-drop fusion.
- **2.4:** a note that the histogram score was later dropped.
- **Experiment note above 2.5:** what run 1 and run v2 found, including the v2 zero-error range of k from 1.12 to 2.78.
- **2.5:** jitter-only calibration, 50 copies, median and spread per check, ring exclusion, writes `calibration.json`.
- **CP3:** choose k, the jitter ranges and the spread floor.
- **2.6, 2.7 and 3.1:** normalized-drop fusion, and drops, k and trigger in the results.
- **Cut list item 2** (inpainted fake-missing) is struck through: it's no longer in the plan.

**ARCHITECTURE.md:** the `calibration.json` description now lists, per part and check, the median and spread, the `reliable` and `too_small` flags, and the settings it was made with: number of copies, seed, floor and k.

**AI_COLLAB.md, Decision 8 and Chat excerpt 8:** I added this under your standing rule. "Pins locate, centre decides" was your idea, overriding my suggestion of a fixed 0.90 cut-off plus the histogram. The evidence is UP's ratio (present 1.00, missing 0.33–0.35) and the v2 zero-error result. The wording is mine, so edit or remove anything that isn't how you'd put it.

**Not changed:**
- **The code.** The core-vs-ring check and the drop calculation still live only in [tools/normalized_drop.py](tools/normalized_drop.py). Moving them into `cv/score.py` and `cv/calibrate.py` is step 2.5, and I'll post that plan first.
- **The value of k.** That's for you at CP3.
- **Historical text**, such as the CP2 notes and the run-1/v2 result files, still mentions the histogram.

Suggested commit, covering this and the previous round: `step 2.5 prep: drop histogram for core-vs-ring (DECISIONS #8), park gains + colour_distinct, docs to normalized-drop fusion`

---

## 🧑 User

commit and push, lets continue with 2.5 after

**🔧 PowerShell** — Show changes and size of results folder

```
git status --short; "---"; $f = Get-ChildItem results -Recurse -File; "results files: $($f.Count), total MB: {0:N1}" -f (($f | Measure-Object Length -Sum).Sum / 1MB); $f | Sort-Object Length -Descending | Select-Object -First 3 FullName, @{n='MB';e={[math]::Round($_.Length/1MB,2)}}
```

<details><summary>result</summary>

```
M AI_COLLAB.md
 M ARCHITECTURE.md
 M CLAUDE.md
 M cv/config.py
 M cv/score.py
 M tests/test_score.py
 M tools/score_dump.py
?? cv/parked/
?? data/dev/test_board_1/parts_experiment.json
?? results/
?? tests/test_parked.py
?? tools/make_colour_matched.py
?? tools/normalized_drop.py
---
results files: 57, total MB: 54.1

FullName                                                                                           MB
--------                                                                                           --
C:\Studies\Projects\pcb-inspector\results\normalized_drop\images\cm_same_colour_with_pads_R4.png  2.1
C:\Studies\Projects\pcb-inspector\results\normalized_drop\images\cm_flat_same_colour_C5_top.png  2.09
C:\Studies\Projects\pcb-inspector\results\normalized_drop\images\cm_flat_same_colour_R3_b.png    2.09
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Commit the changes and push to origin main

```
git add AI_COLLAB.md ARCHITECTURE.md CLAUDE.md cv/config.py cv/score.py cv/parked tests/test_score.py tests/test_parked.py tools/score_dump.py tools/make_colour_matched.py tools/normalized_drop.py data/dev/test_board_1/parts_experiment.json results; git status --short | Select-String -NotMatch '^A '; git commit -q -F C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\msg_c.txt; if ($?) { git push origin main }; git log --oneline -2; git status --short
```

<details><summary>result</summary>

```
warning: in the working copy of 'ARCHITECTURE.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/score.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_score.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/score_dump.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/parked/__init__.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/parked/colour_distinct.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/parked/colour_gains.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'data/dev/test_board_1/parts_experiment.json', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_parked.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/make_colour_matched.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/normalized_drop.py', LF will be replaced by CRLF the next time Git touches it

M  AI_COLLAB.md
M  ARCHITECTURE.md
M  CLAUDE.md
M  cv/config.py
M  cv/score.py
M  tests/test_score.py
M  tools/score_dump.py
To https://github.com/Anujamk/Task_B_PCB-inspector.git
   aa64971..634fa0a  main -> main
634fa0a step 2.5 prep: drop histogram for core-vs-ring (DECISIONS #8), normalized-drop experiment
aa64971 step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
```

</details>

### 🤖 Claude

Committed as `634fa0a` and pushed to `main`; the working tree is clean.

The commit adds 54 MB, mostly the 22 generated PNGs. If you'd rather keep the repo lighter, I could re-save them as lossless WebP, which is usually much smaller, but the PNGs stay in this commit's history either way.

# Plan for step 2.5: `cv/calibrate.py`

This moves the v2 method from the experiment into `cv/`.

## `cv/score.py`: add the core-vs-ring check
- `core_vs_ring(image, box, exclude) -> float`: histogram distance between the box's core (middle 60%) and its ring, with the `exclude` rectangles cut out of the ring. Same code as the experiment.
- `exclusion_rects(parts, name)`: every other annotated box, grown by the ring-exclusion margin.
- `PartModel` gains `exclude` (computed once); `PartScore` gains `core` (measured at the match position). `score_part` then returns both checks, so calibration and inspection score exactly the same way.

## `cv/calibrate.py`
- **`calibrate(reference, parts) -> Calibration`:** for each part, 50 jittered copies of its padded crop, pasted into a copy of the reference and scored with `score_part`. The jitter and ranges are the ones from v2.
  - **Per check** (ZNCC and core): `median`, `min`, and `spread = median − min`.
  - **Per part:** `too_small` and `reliable` flags, plus warnings for the UI.
- **`drop(score, stats) = (median − score) / max(spread, SPREAD_FLOOR)`.** It lives here because it's defined by the calibration statistics; step 2.6 uses it.
- **`save_calibration` / `load_calibration`** write and read `calibration.json`:
  ```json
  {"settings": {"n_jitter": 50, "seed": 0, "spread_floor": 0.01, "core_frac": 0.6, "ring_exclude": 4},
   "parts": {"UP": {"zncc": {"median": 0.89, "min": 0.82, "spread": 0.07},
                    "core": {"median": 0.94, "min": 0.93, "spread": 0.01},
                    "too_small": false, "reliable": true, "warnings": []}}}
  ```
- **Config:** the values the app uses move from `EXP_*` to plain names, e.g. `N_JITTER = 50`, `SPREAD_FLOOR = 0.01`, `CORE_FRAC`, `JITTER_*`. The `EXP_*` values stay for `tools/normalized_drop.py`, so the experiment can still be reproduced.

## Check
- **`tools/calib_dump.py <board> [--parts parts_experiment.json] [--k …]`**, for CP3:
  - the calibration table: medians, spreads, floor hits, flags and warnings;
  - the same separation and verdict-per-k tables as v2, now from the production code;
  - calibration time per board at dev size and at 12 MP.
- **`tests/test_calibrate.py`:**
  - the same seed gives the same result;
  - the save/load round-trip is exact;
  - `too_small` is flagged;
  - the floor is applied;
  - the drop formula is right;
  - a featureless patch comes out unreliable;
  - other boxes are cut out of the ring;
  - core is high for a present part and low for a flat-filled one.

## Questions
1. **How should `reliable` be decided?** Inpainting is gone, so I suggest a jitter-only rule. A part is reliable when all of these hold:
   - the core stands out from the board: core median ≥ 0.3;
   - the template has enough structure: ZNCC median ≥ 0.8;
   - the ring keeps at least 30% of its pixels after neighbours are cut out;
   - it isn't `too_small`.
   
   On board #1 all 11 parts would pass: core medians are 0.81–0.99, ZNCC medians 0.88–0.99. Any other rule you'd prefer?
2. **How should the ring-exclusion margin scale?** It's a fixed 4 px in the experiment. I'd make it a fraction of the long side: 0.003, which is 4 px at 1264 and 12 px at 4000, so 12 MP photos behave the same.
3. **Where does k live?** I'd make it a config constant `DROP_K`, set at CP3, used at inspection and not stored in `calibration.json`. ARCHITECTURE.md currently says k is in the file's settings; I'd fix that line.
4. **Seeds:** per part from a hash of the part's name, so adding or reordering parts doesn't change the others' calibration. The experiment seeded by list position, so the numbers will differ slightly from v2. That's expected, and CP3 re-checks them.
5. **Is `tools/calib_dump.py` with the contents above OK?**

---

## 🧑 User

yes to all

### 🤖 Claude

Writing the config first: the values the app now uses get plain names, and the `EXP_*` values stay for the experiment script.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully.
```

</details>

### 🤖 Claude

Now `cv/score.py`: the core-vs-ring check, ring exclusion, and `core` in `PartScore`.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now `cv/calibrate.py`:

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\calibrate.py (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now the tests:

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py`

**🔧 PowerShell** — Run the full test suite

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 25
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
        ...,
        [120, 160,  82],
     ...   ...,
        [ 76,  99,  31],
        [ 75,  99,  34],
        [ 83, 107,  43]]], shape=(848, 1264, 3), dtype=uint8)

    def test_core_vs_ring_high_when_present_low_when_footprint_is_board(parts, reference) -> None:
        up = next(p for p in parts.parts if p.name == "UP")
        assert core_vs_ring(reference, up.box) > 0.8
        # paint the whole box with the ring's median colour: the footprint now looks like board
        (x0, y0, x1, y1), m = ring_mask(reference.shape, up.box)
        board_colour = np.median(reference[y0:y1, x0:x1][m.astype(bool)], axis=0)
        empty = reference.copy()
        x, y, w, h = up.box
        empty[y:y + h, x:x + w] = board_colour.astype(np.uint8)
>       assert core_vs_ring(empty, up.box) < 0.3
E       AssertionError: assert 0.8454064209623314 < 0.3
E        +  where 0.8454064209623314 = core_vs_ring(array([[[112, 149,  93],\n        [ 77, 110,  53],\n        [ 95, 120,  62],\n        ...,\n        [120, 160,  82],\n     ...   ...,\n        [ 76,  99,  31],\n        [ 75,  99,  34],\n        [ 83, 107,  43]]], shape=(848, 1264, 3), dtype=uint8), (64, 186, 342, 348))
E        +    where (64, 186, 342, 348) = Part(name='UP', box=(64, 186, 342, 348)).box

tests\test_calibrate.py:74: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_calibrate.py::test_core_vs_ring_high_when_present_low_when_footprint_is_board
... (1 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py`

**🔧 PowerShell** — Rerun the test suite

```
.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 4
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
........................................................................ [ 75%]
.......................                                                  [100%]
95 passed in 12.58s
```

</details>

### 🤖 Claude

All 95 tests pass. Now the CP3 tool:

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\calib_dump.py`

**🔧 PowerShell** — Run calibration dump on board 1 with all 11 parts

```
.venv\Scripts\python.exe tools\calib_dump.py data\dev\test_board_1 --parts parts_experiment.json --timing
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tools\calib_dump.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
== Calibration (parts_experiment.json, 50 copies per part, 7.0 s) ==
   spread = median - min; '*' = below SPREAD_FLOOR 0.01, floor used

  part    zncc med  zncc spread  core med  core spread  ring kept  too small  reliable  warnings
  ------  --------  -----------  --------  -----------  ---------  ---------  --------  --------
  UP          0.90        0.106      0.94        0.021        92%                  yes          
  U4          0.96        0.055      0.93       0.008*        93%                  yes          
  U2          0.97        0.034      0.81       0.009*       100%                  yes          
  L1          0.97        0.032      0.92        0.023       100%                  yes          
  Y1          0.97        0.021      0.98        0.030        98%                  yes          
  D3          0.99       0.009*      0.97        0.062       100%                  yes          
  C5_top      0.97        0.028      0.95        0.037       100%                  yes          
  C7          0.97        0.028      0.97        0.053       100%                  yes          
  R1          0.98        0.029      0.96        0.058       100%                  yes          
  R3_b        0.97        0.046      0.97        0.051       100%                  yes          
  R4          0.93        0.047      0.89        0.151       100%                  yes          

== Separation per part (40 photos, 387 present / 53 missing rows) ==
   worst present = largest drop on a present row (k must be above it);
   'w/o nbr' = without rows where a missing neighbour overlaps the part's window or ring;
   other columns = smallest drop in that missing set (k must be below it)

  [max]
  part    worst present  w/o nbr  min transplant  min gemini  min flat_same_colour  min same_colour_with_pads
  ------  -------------  -------  --------------  ----------  --------------------  -------------------------
... (65 more lines)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\seed_range.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\seed_range.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Measure zero-error k range across 8 seeds

```
.venv\Scripts\python.exe C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\seed_range.py
```

<details><summary>result</summary>

```
seed  max present (part)    min missing (part)     zero-error k range   UP zncc spread
   0         1.43 U4               2.14 UP                1.43 - 2.14   0.106
   1         1.20 UP               1.89 UP                1.20 - 1.89   0.120
   2         1.37 Y1               2.04 UP                1.37 - 2.04   0.114
   3         1.25 U4               2.04 UP                1.25 - 2.04   0.115
   4         1.47 U4               1.94 UP                1.47 - 1.94   0.115
   5         1.56 U4               2.00 UP                1.56 - 2.00   0.119
   6         1.33 C7               1.79 UP                1.33 - 1.79   0.127
   7         1.30 U2               1.91 UP                1.30 - 1.91   0.127
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

**🔧 PowerShell** — Confirm v2 experiment output is unchanged

```
$s = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\v2_check2"; .venv\Scripts\python.exe tools\normalized_drop.py data\dev\test_board_1 --out $s | Out-Null; "identical to committed v2: " + ((Get-FileHash results\normalized_drop_v2\scores.csv).Hash -eq (Get-FileHash "$s\scores.csv").Hash)
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
identical to committed v2: True
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Step 2.5 is built and all 95 tests pass. On board #1 there's a narrow zero-error range for k on every seed tried, but it's much narrower than v2 suggested, and calibration takes 55 s per 12 MP board. Stopping at ⛔ CP3.

## What changed
- **[cv/score.py](cv/score.py):** core-vs-ring is now part of production scoring.
  - `score_part` returns `zncc` and `core`, with core measured at the match position.
  - Each part's ring has the other boxes cut out; the margin is 0.003 of the long side.
  - Helpers: `core_rect`, `ring_with_exclusion`, `ring_keep_fraction`, `exclusion_rects`.
- **[cv/calibrate.py](cv/calibrate.py):**
  - 50 jittered copies per part, seeded from a hash of the part's name.
  - Per check: median, min, and spread = median − min; `drop()` with the floor applied.
  - `reliable` and `warnings`, using the rule you approved.
  - Saving and loading `calibration.json`, and `is_current` to spot a stale calibration.
- **[cv/config.py](cv/config.py):** calibration values under plain names, `RELIABLE_*`, `RING_EXCLUDE_FRAC`, and `DROP_K = None` until you choose k.
- **[tools/calib_dump.py](tools/calib_dump.py)** for CP3, and [tests/test_calibrate.py](tests/test_calibrate.py) with 13 tests.
- **ARCHITECTURE.md:** the final `calibration.json` layout; k isn't stored in it.
- **v2 experiment:** re-running it still gives a byte-identical `scores.csv`.

**One test fix:** my first core-vs-ring "missing" test filled the box with one flat colour, which doesn't collapse: it lands in a single histogram bin while a real ring has texture. The test now uses a textured synthetic board.

## CP3 numbers (board #1, 11 parts, 40 photos: 387 present and 53 missing checks)

**Calibration (seed 0):**
- All 11 parts are reliable, with no warnings.
- Core medians are 0.81–0.97; ZNCC medians 0.90–0.99.
- Three checks fall back to the floor: U4 core, U2 core and D3 ZNCC.

**Errors per k (seed 0):**

| k | errors |
|---|---|
| 2.0 | none |
| 2.2–3.0 | 1 miss: UP with pads |

UP with pads: ZNCC drop 2.1, core drop −0.7.

**The zero-error range depends on the seed.** I calibrated 8 times:

| seed | zero-error range | UP ZNCC spread |
|---|---|---|
| 0 | 1.43 – 2.14 | 0.106 |
| 1 | 1.20 – 1.89 | 0.120 |
| 2 | 1.37 – 2.04 | 0.114 |
| 3 | 1.25 – 2.04 | 0.115 |
| 4 | 1.47 – 1.94 | 0.115 |
| 5 | 1.56 – 2.00 | 0.119 |
| 6 | 1.33 – 1.79 | 0.127 |
| 7 | 1.30 – 1.91 | 0.127 |

- **Every seed has a zero-error range.** A k between 1.56 and 1.79 works on all 8.
- **The upper end is always UP with pads.** It's the synthetic case where ZNCC alone must catch the miss, because the body colour is unchanged.
- **The lower end comes from a different part on different seeds:** U4, UP, Y1, C7 or U2.
- **v2's 1.12–2.78 was a lucky draw.** Its UP ZNCC spread was 0.07, while the production seeds give 0.106–0.127. Because the spread is median − min, it rests on the single most extreme of 50 copies.

**Calibration time per board** (11 parts × 50 copies):

| image size | time |
|---|---|
| 1264×848 | 7.0 s |
| 4000×2684 | **55 s** |

## Decisions for you (CP3)
1. **k (`DROP_K`).** Only k between 1.56 and 1.79 had zero errors on all 8 seeds. Alternatively, first make the spread steadier (option 2) and choose k afterwards.
2. **Spread statistic.** Keep median − min, or switch to something less dependent on one extreme copy, such as median minus the 5th percentile. I'd simulate a switch across the same 8 seeds before you decide.
3. **12 MP calibration time.** 55 s is likely too slow when you click "save" after annotating. The options are:
   - accept it and show a progress indicator;
   - fewer copies;
   - compute the core-vs-ring histograms on a downscaled copy. My guess is that the full-resolution rings cost the most; I haven't profiled it.
4. **Jitter ranges and spread floor.** Keep v2's values, which these numbers are based on?

Nothing is committed. Suggested message: `step 2.5: cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py`

---

## 🧑 User

<pasted_content id="480c">
Two things, in order. Plan first, wait for OK.

1. PROFILE calibration (currently ~55 s for 11 parts × 50 copies on a 12 MP reference). Break the time down by step: image load/decode, crop extraction, jitter, scaling, ZNCC, core-vs-ring (incl. ring mask), colour-correction gains. Check that jitter runs on the padded, already-scaled crop (DECISIONS #7), not the full image, and that ring masks are built once per part, not per copy. Report the breakdown and the fix you propose. Target: under 5 s for 50 copies. Don't implement the fix until I OK it.

2. SPREAD EXPERIMENT at 50 copies (no extra cost), 8 seeds, ring fix on, same test sets as v2, no cases dropped:
   spreads: (a) median - min, (b) 1.4826*MAD, (c) std, (d) median - 10th percentile; floor 0.01.
   For each spread and seed: zero-error k range (grid 1.0-4.0, step 0.1) and which part/case sets each end.
   Summary per spread: intersection across the 8 seeds, width ratio (upper/lower), std across seeds of each part's spread.
   STOP with the tables. Don't pick the method or k.
</pasted_content id="480c">

### 🤖 Claude

# Plan: profile calibration, then the spread experiment

Two corrections to the brief first; both change what gets profiled.
- **DECISIONS #7 is "keep histogram in fusion"**, not jitter on scaled crops. As built, calibration does not jitter a scaled crop. It jitters the **full-resolution** padded crop, pastes it into a full-resolution copy of the reference, then `score_part` cuts and shrinks the window again for ZNCC. Core-vs-ring then runs at **full resolution**. So "jitter on the padded, already-scaled crop" is a proposal to make, not something to check.
- **Colour-correction gains are no longer in calibration.** They were parked with the histogram score in `cv/parked/`, so there's nothing to time there. Image decode happens once, before calibration, and I'll time it separately.

**Ring masks are built per copy** in the current code: `core_vs_ring` → `ring_with_exclusion` runs on every `score_part` call. That's one of the things the profile will measure.

## 1. Profile (scratchpad script, no repo changes)
- **Setup:** board #1 upscaled to 4000×2684 (the same upscaling as the `--timing` tables), 11 parts × 50 copies, seed 0.
- **Method:** wrap each step with `perf_counter` timers, and run `cProfile` to cross-check.
- **Steps timed:**

  | step | what it covers |
  |---|---|
  | decode | `load_image`, once |
  | padded-crop cut and paste back into the canvas | |
  | jitter | warp, gain and tint, blur, noise |
  | window crop and shrink | `crop_window` + `INTER_AREA` |
  | grayscale conversion and ZNCC | `matchTemplate` |
  | core-vs-ring, split into four | ring mask + exclusion; HSV conversion of core and ring; histogram binning; Bhattacharyya |

- **Output:**
  - one table of total and per-copy time per step;
  - one table per part, since UP's ring at 12 MP is about 1.3 M pixels while a passive's is a few thousand.

**Fix I expect to propose, depending on what the numbers show:**
- **Work in each part's scaled space.** For each part, shrink the padded crop (window plus ring) once by the part's scale s, then jitter that small crop: shifts in scaled pixels, same rotation, gain, blur and noise. ZNCC and core-vs-ring are then computed directly on the shrunk crop, with no paste into a full-size canvas.
  - **This changes inspection too.** Core-vs-ring has to be measured at the same scale at inspection time, so a part's core and ring are compared in the scaled space. Calibration and inspection then match, and inspection gets faster as well.
  - **It also changes the core numbers.** The histograms use fewer pixels, so I'd re-run `calib_dump` to confirm the separation holds.
- **Build ring masks once per part**, in padded-crop coordinates: clipping and exclusions included, sliced per match position.
- **Convert the padded crop to HSV once per copy**, then slice core and ring from it.
- **Target:** under 5 s for the whole board (11 parts × 50 copies) at 12 MP. Please confirm you meant the whole board, not 5 s per part.

## 2. Spread experiment: `tools/spread_experiment.py` → `results/spread_experiment/`
- **Small refactor:** `jitter_scores(reference, canvas, model, seed)` in `cv/calibrate.py` returns the raw 50 ZNCC and core scores per part. `calibrate_part` will use it, so its results don't change. Every spread is computed from the same 50 copies.
- **Seeds:** 0–7, ring fix on, 50 copies, all 11 parts.
- **Test sets:** the same as v2: 18 dev photos and 22 colour-matched images, 387 present and 53 missing checks, none dropped. Test photos are scored once; only the calibration changes with the seed.
- **Spreads, all with floor 0.01:**
  - **(a)** median − min
  - **(b)** 1.4826 × MAD
  - **(c)** standard deviation
  - **(d)** median − 10th percentile
- **For each spread and seed:**
  - the zero-error k range on the grid 1.0–4.0 in steps of 0.1;
  - which part and case sets the lower end (the worst present drop) and which sets the upper end (the smallest missing drop).
- **Summary per spread:**
  - the intersection across the 8 seeds;
  - the width ratio (upper ÷ lower), per seed and for the intersection;
  - a table of each part's spread per check, giving its standard deviation across the 8 seeds.
- **Output:** `summary.md` and a CSV. I'll stop with the tables and won't pick a spread or k.

## Question: in what order?
If the speed fix moves core-vs-ring into the scaled space, every core number changes. A spread experiment run before that fix would have to be repeated. I suggest:
1. profile → you OK a fix → I implement it and re-check separation with `calib_dump`;
2. then the spread experiment, on the final scoring.

The alternative is to run the experiment now on the current full-resolution scoring, accepting that it may need repeating. Which do you prefer?

---

## 🧑 User

can you make a separate branch of the repo and pull the version with ZNCC and histogram after calibration

---

_[Context compacted here: the automatic summary is omitted.]_

**🔧 PowerShell** — Show git status, branches and recent commits

```
git -C "c:\Studies\Projects\pcb-inspector" status --short; git -C "c:\Studies\Projects\pcb-inspector" branch -a; git -C "c:\Studies\Projects\pcb-inspector" log --oneline -20
```

<details><summary>result</summary>

```
M ARCHITECTURE.md
 M cv/config.py
 M cv/score.py
?? cv/calibrate.py
?? tests/test_calibrate.py
?? tools/calib_dump.py
* main
  remotes/origin/main
634fa0a step 2.5 prep: drop histogram for core-vs-ring (DECISIONS #8), normalized-drop experiment
aa64971 step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
8de5fae step 2.3: cv/regions.py part scale, search windows, coordinate maps
204a576 step 2.2: cv/align.py resize-only alignment with sanity checks
4a504cd step 2.1: cv/io.py with EXIF-aware loading, display copy, tests
a7f279e docs: CLAUDE.md uses the roadmap's alignment and fusion terms
a16afcc phase 1: chat log
6f85a8c CP1: document data formats (parts, calibration, labels)
91d0c66 step 1.3: add U4 test image (tp_12_U4)
2777aeb step 1.3: transplant test images instead of inpainting
e30173f step 1.2: test_board_1 images, parts.json and labels.json
6d32f14 phase 0: .gitattributes for line endings, phase 0 chat log
d3b8532 phase 0: hello app, local Konva, run.bat, pinned constraints
8f4bdb0 step 0.1: repo skeleton, pinned requirements
d222e39 Research and early system design decisions
```

</details>

**🔧 PowerShell** — Create branch at the step 2.4 commit without switching

```
git -C "c:\Studies\Projects\pcb-inspector" branch zncc-histogram aa64971; git -C "c:\Studies\Projects\pcb-inspector" branch -v
```

<details><summary>result</summary>

```
* main           634fa0a step 2.5 prep: drop histogram for core-vs-ring (DECISIONS #8), normalized-drop experiment
  zncc-histogram aa64971 step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
```

</details>

### 🤖 Claude

I created a local branch called `zncc-histogram` at commit `aa64971` ("step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py"). That is the last commit where scoring was ZNCC plus the colour-corrected HSV histogram. I haven't switched to it or pushed it.

**There is no committed version with ZNCC and histogram *after* calibration.** The histogram was removed in `634fa0a` before calibration existed. The step 2.5 calibration code (`cv/calibrate.py`) was written for ZNCC and core-vs-ring, and it is still uncommitted on `main`. So the new branch has ZNCC and the histogram scorer, but no jitter calibration and no normalized-drop fusion.

**I stayed on `main`.** Switching branches now would conflict with the uncommitted step 2.5 changes in `cv/score.py`, `cv/config.py` and `ARCHITECTURE.md`. Some ways to use the branch:

1. **Look at it without touching `main`:** I can check it out into a sibling folder (for example `c:\Studies\Projects\pcb-inspector-zncc-histogram`) with `git worktree`.
2. **Commit step 2.5 on `main` first**, then switch to the branch normally.
3. **Build the version you may have meant:** on the new branch, run the 50-copy calibration and normalized-drop fusion on ZNCC plus the histogram score, so it can be compared with core-vs-ring. This would be new code, not an old version.

Which do you want? Also tell me if the branch should be pushed to origin.

---

## 🧑 User

commit the step 2.5 as in progress and  make another branch

**🔧 PowerShell** — Run test suite before committing

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 3
```

<details><summary>result</summary>

```
........................................................................ [ 75%]
.......................                                                  [100%]
95 passed in 13.63s
```

</details>

**🔧 PowerShell** — Commit step 2.5 work in progress on main

```
cd "c:\Studies\Projects\pcb-inspector"; git add ARCHITECTURE.md cv/config.py cv/score.py cv/calibrate.py tests/test_calibrate.py tools/calib_dump.py; git commit -m @'
step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py

Open: calibration speed at 12 MP (~55 s), spread method, k (CP3).

Co-Authored-By: Claude Opus 5.5 <[email redacted]>
'@; git log --oneline -3; git status --short
```

<details><summary>result</summary>

```
warning: in the working copy of 'ARCHITECTURE.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/score.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/calibrate.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_calibrate.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/calib_dump.py', LF will be replaced by CRLF the next time Git touches it
[main 5257f7d] step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py
 6 files changed, 758 insertions(+), 19 deletions(-)
 create mode 100644 cv/calibrate.py
 create mode 100644 tests/test_calibrate.py
 create mode 100644 tools/calib_dump.py
5257f7d step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py
634fa0a step 2.5 prep: drop histogram for core-vs-ring (DECISIONS #8), normalized-drop experiment
aa64971 step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
```

</details>

**🔧 AskUserQuestion**

```
{
 "questions": [
  {
   "question": "Step 2.5 is committed on main as in progress (5257f7d, tests pass). There's already a local branch zncc-histogram at the step 2.4 commit (ZNCC + histogram, no calibration). What should the other branch be?",
   "header": "New branch",
   "multiSelect": false,
   "options": [
    {
     "label": "ZNCC+hist with calibration",
     "description": "New branch from main (5257f7d) where I bring back the histogram score next to ZNCC, calibrated with the same 50-copy jitter and normalized-drop fusion, so it can be compared with core-vs-ring."
    },
    {
     "label": "Just switch to zncc-histogram",
     "description": "No new branch; check out the existing zncc-histogram branch (step 2.4 code) so you can run it."
    },
    {
     "label": "Copy of main for experiments",
     "description": "New branch from main (5257f7d) for the profiling/speed fix and spread experiment, keeping main untouched."
    }
   ]
  }
 ]
}
```

<details><summary>result</summary>

```
The user answered: "Step 2.5 is committed on main as in progress (5257f7d, tests pass). There's already a local branch zncc-histogram at the step 2.4 commit (ZNCC + histogram, no calibration). What should the other branch be?"="make me a branch for experimenting and a branch to load in 2.4 ZNCC histogram versoin as well". Read the answers carefully — they may request clarification, changes, or that you not proceed — and follow what they actually say.
```

</details>

**🔧 PowerShell** — Create experiments branch and check out zncc-histogram in a sibling folder

```
cd "c:\Studies\Projects\pcb-inspector"; git branch experiments main; git worktree add ..\pcb-inspector-zncc-histogram zncc-histogram; git branch -v; git worktree list
```

<details><summary>result</summary>

```
Preparing worktree (checking out 'zncc-histogram')
HEAD is now at aa64971 step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
  experiments    5257f7d step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py
* main           5257f7d [ahead 1] step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py
+ zncc-histogram aa64971 step 2.4: cv/score.py ZNCC + colour-corrected histogram, tools/score_dump.py
C:/Studies/Projects/pcb-inspector                5257f7d [main]
C:/Studies/Projects/pcb-inspector-zncc-histogram aa64971 [zncc-histogram]
```

</details>

**🔧 PowerShell** — Run tests on the step 2.4 checkout

```
cd "c:\Studies\Projects\pcb-inspector-zncc-histogram"; ..\pcb-inspector\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2
```

<details><summary>result</summary>

```
........                                                                 [100%]
80 passed in 3.00s
Shell cwd was reset to c:\Studies\Projects\pcb-inspector
```

</details>

### 🤖 Claude

I committed step 2.5 as in progress and set up both branches. All 95 tests passed before the commit.

| Branch | Commit | Where it lives |
|---|---|---|
| `main` | `5257f7d` "step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py" | `c:\Studies\Projects\pcb-inspector` (stays checked out) |
| `experiments` | `5257f7d`, same as `main` | for the profiling and spread work |
| `zncc-histogram` | `aa64971`, the step 2.4 ZNCC and histogram version | `c:\Studies\Projects\pcb-inspector-zncc-histogram` |

- **The 2.4 version is in its own folder** next to the project, so you can run it without switching branches in your main folder. Its 80 tests pass using the main folder's venv, for example: `..\pcb-inspector\.venv\Scripts\python.exe tools\score_dump.py ...`. This uses `git worktree`; if you'd rather not have the extra folder, I can remove it with `git worktree remove` and leave the branch.
- **Nothing is pushed.** `main` is one commit ahead of origin, and `experiments` and `zncc-histogram` exist only on this machine.
- **Next:** I'll switch the main folder to `experiments` and do the profiling there, once you answer the earlier questions:
  - **Order:** profile and fix the speed first, then run the spread experiment.
  - **Speed target:** confirm "under 5 s" means the whole board (11 parts × 50 copies at 12 MP).

---

## 🧑 User

yes do that

**🔧 PowerShell** — Switch main folder to experiments branch

```
cd "c:\Studies\Projects\pcb-inspector"; git switch experiments; git status --short
```

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
Switched to branch 'experiments'
```

</details>

<details><summary>result</summary>

```
1	"""Per-part scores: how well a test photo matches the reference at each part.
2	
3	- **ZNCC** (``matchTemplate`` with ``TM_CCOEFF_NORMED``) of the part's reference
4	  template slid over its search window in the test photo. Zero-mean and
5	  normalised, so a global brightness/contrast change (another lamp, auto
6	  exposure) leaves it unchanged; only a change in the *pattern* lowers it. The
7	  sliding search absorbs camera drift up to the tolerance and gives the match
8	  position. Computed in **grayscale**: ZNCC judges shape/structure, colour is
9	  compared separately; grayscale is also ~3x faster.
10	
11	- **Core-vs-ring** at the match position: HSV histogram of the box's core
12	  (middle CORE_FRAC) vs the ring of board just outside the box, in the *same*
13	  photo, Bhattacharyya distance. "Pins locate, centre decides": ZNCC finds the
14	  part (pins carry most of its structure), the core decides whether the body
15	  is there. A present part's core differs from the board; a missing part's
16	  footprint looks like board, so the distance collapses. Comparing within one
17	  photo cancels lighting and white balance. Other annotated boxes are cut out
18	  of the ring, so a missing neighbour cannot change it.
19	
20	  Histogram: colourful pixels go into a hue x saturation histogram; greyish
21	  pixels (hue is meaningless for them) go into brightness bins, brightness
22	  relative to the region's median so exposure changes cancel out.
23	
24	The HSV histogram *score* (test box vs reference box) was dropped as a decision
25	signal (DECISIONS #8); its colour correction and colour_distinct are parked in
... (219 more lines)
```

</details>

<details><summary>result</summary>

```
1	"""Per-part calibration: how each check behaves when the part IS present.
2	
3	Runs once per board, at annotation time, on the reference alone. For every
4	part, N_JITTER jittered copies of its padded crop (shift, rotation, brightness,
5	tint, blur, noise) are pasted into a copy of the reference and scored exactly
6	like a test photo (cv/score.score_part). That gives, per check:
7	
8	- ``median``: the typical "present" score;
9	- ``spread = median - min``: how far a present part's score can wobble.
10	
11	Inspection (step 2.6) turns a score into a **normalized drop**:
12	
13	    drop = (median - score) / max(spread, SPREAD_FLOOR)
14	
15	and calls a part MISSING if either check's drop exceeds DROP_K. Normalizing by
16	each part's own spread lets one k work for parts whose scores live on very
17	different scales (U4's core barely moves; UP's ZNCC wobbles by 0.07).
18	
19	Why only "present" copies, no fake-missing ones: inpainted fakes were far too
20	easy to detect (AI_COLLAB decision 5); the spread of present scores is the
21	quantity a cut-off really depends on.
22	
23	Why median - min rather than a standard deviation: chosen in the normalized-
24	drop experiment (results/normalized_drop_v2); with MAD the near-zero spreads
25	of flat parts produced false alarms.
... (211 more lines)
```

</details>

**🔧 Grep**

`def (scaled_board|crop_window|match_to_box)`

<details><summary>result</summary>

```
cv\regions.py:163:def crop_window(image: np.ndarray, region: Region) -> np.ndarray:
cv\regions.py-164-    """The part's search window from ``image`` (aligned to the reference grid), scaled by the part's s."""
cv\regions.py-165-    x0, y0, x1, y1 = region.window
cv\regions.py-166-    crop = image[y0:y1, x0:x1]
cv\regions.py-167-    if region.scaled_size == (x1 - x0, y1 - y0):
cv\regions.py-168-        return crop.copy()
cv\regions.py-169-    # INTER_AREA: averages the full-res pixels under each scaled pixel (no aliasing).
cv\regions.py-170-    return cv2.resize(crop, region.scaled_size, interpolation=cv2.INTER_AREA)
cv\regions.py-171-
cv\regions.py-172-
cv\regions.py-173-def crop_template(reference: np.ndarray, region: Region) -> np.ndarray:
cv\regions.py-174-    """The part itself, cut from the scaled reference window (same scale as the window)."""
cv\regions.py-175-    tx, ty, tw, th = region.template_rect
cv\regions.py-176-    return crop_window(reference, region)[ty:ty + th, tx:tx + tw].copy()
cv\regions.py-177-
cv\regions.py-178-
cv\regions.py-179-def to_scaled(region: Region, points: np.ndarray) -> np.ndarray:
cv\regions.py-180-    """Full-res image points (N x 2, x/y) -> scaled-window coordinates."""
cv\regions.py-181-    pts = np.asarray(points, dtype=np.float64).reshape(-1, 2)
cv\regions.py-182-    x0, y0 = region.window[:2]
cv\regions.py-183-    return np.column_stack([(pts[:, 0] - x0) * region.sx, (pts[:, 1] - y0) * region.sy])
cv\regions.py-184-
cv\regions.py-185-
--
cv\regions.py:193:def match_to_box(region: Region, match_xy: tuple[float, float]) -> tuple[tuple[float, float, float, float], tuple[float, float]]:
... (37 more lines)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\profile_calib.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\profile_calib.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Profile calibration step by step at 12 MP

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\profile_calib.py"
```

<details><summary>result</summary>

```
reference 4000x2684 (10.7 MP), 11 parts x 50 copies
decode (load_image of a 12 MP JPEG, once): 61 ms
prepare_parts (once): 14 ms
instrumented loop: 56.7 s; production calibrate(): 54.8 s; identical results: True

step                                              total s  ms/copy  share
jitter: noise (rng.normal)                          17.71     32.2    32%
core-vs-ring: colourfulness + masks (ring)          15.06     27.4    27%
core-vs-ring: hue x sat histogram2d (ring)           5.48     10.0    10%
jitter: gain + tint (float32)                        4.77      8.7     9%
core-vs-ring: colourfulness + masks (core)           2.76      5.0     5%
jitter: clip + uint8                                 2.24      4.1     4%
core-vs-ring: median + brightness hist (ring)        1.58      2.9     3%
core-vs-ring: median + brightness hist (core)        1.49      2.7     3%
jitter: blur                                         1.09      2.0     2%
jitter: warp                                         0.87      1.6     2%
core-vs-ring: HSV convert (ring)                     0.83      1.5     1%
window crop + INTER_AREA scale                       0.72      1.3     1%
ZNCC: gray + matchTemplate                           0.42      0.8     1%
core-vs-ring: HSV convert (core)                     0.18      0.3     0%
padded crop paste into canvas                        0.18      0.3     0%
core-vs-ring: hue x sat histogram2d (core)           0.17      0.3     0%
core-vs-ring: ring mask + exclusion                  0.08      0.1     0%
core-vs-ring: Bhattacharyya                          0.02      0.0     0%
sum of timed steps                                  55.64    101.2
... (14 more lines)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\bench_fix.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\bench_fix.py (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Profile done (55 s, split about evenly between jitter and core-vs-ring); now timing two candidate fixes to estimate their speed.

**🔧 PowerShell** — Estimate per-copy cost of two candidate fixes

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\bench_fix.py"
```

<details><summary>result</summary>

```
part         s  A ms/copy  B ms/copy
UP       0.089      251.0        2.3
U4       0.115      159.2        2.4
U2       0.157       89.5        2.4
L1       0.184       66.9        2.5
Y1       0.310       44.3        4.7
D3       0.361       33.1        4.7
C5_top   0.866       12.1        8.9
C7       1.000        9.2        9.0
R1       1.000        8.7        8.1
R3_b     1.000        8.1        8.6
R4       1.000        8.7        8.3
whole board x 50 copies (+ ~1.2 s ZNCC/crop as now): A ~34.5 s, B ~3.1 s
```

</details>

### 🤖 Claude

# Calibration profile: where the 55 s goes

**Setup:** board #1 upscaled to 4000×2684, 11 parts × 50 copies, seed 0. This is 10.7 MP rather than 12, because the board's aspect ratio is wider than 4:3. My instrumented copy of the loop gives exactly the same numbers as `calibrate()` and takes about the same time (56.7 s vs 54.8 s).

**The brief's two assumptions don't hold for the current code:**
- **Jitter runs on the full-resolution padded crop**, not on a scaled one. For UP that is 2.6 MP per copy, while the ZNCC search window it is scored on is only 107×108 px after scaling.
- **The ring mask is built again for every copy.** It costs only 0.08 s in total, though. What's slow is the per-pixel work on the ring, which is over 1 M pixels for UP and U4.

## Time per step (all parts)

| Step | Total | ms per copy | Share |
|---|---|---|---|
| Jitter: noise (`rng.normal`, float64) | 17.7 s | 32.2 | 32% |
| Core-vs-ring, ring: colourfulness + masks | 15.1 s | 27.4 | 27% |
| Core-vs-ring, ring: hue × saturation `histogram2d` | 5.5 s | 10.0 | 10% |
| Jitter: gain + tint | 4.8 s | 8.7 | 9% |
| Core-vs-ring, core: colourfulness + masks | 2.8 s | 5.0 | 5% |
| Jitter: clip to uint8 | 2.2 s | 4.1 | 4% |
| Core-vs-ring: median + brightness histograms (core + ring) | 3.1 s | 5.6 | 6% |
| Jitter: blur + warp | 2.0 s | 3.6 | 4% |
| Core-vs-ring: HSV conversion (core + ring) | 1.0 s | 1.8 | 2% |
| Window crop + `INTER_AREA` scaling | 0.7 s | 1.3 | 1% |
| ZNCC: grayscale + `matchTemplate` | 0.4 s | 0.8 | 1% |
| Paste, ring mask, Bhattacharyya | 0.3 s | 0.4 | <1% |
| Decode (12 MP JPEG, once) | 0.06 s | | |
| `prepare_parts` (once) | 0.01 s | | |

- **Jitter: about 28 s (49%). Core-vs-ring: about 27 s (48%). ZNCC: 1%.**
- **Colour-correction gains** are no longer in calibration; they're parked.

## Time per part (50 copies)

| Part | Padded crop | Total |
|---|---|---|
| UP | 2.6 MP | 20.5 s |
| U4 | 1.7 MP | 13.3 s |
| U2 | 0.9 MP | 7.4 s |
| L1 | 0.7 MP | 5.4 s |
| Y1 | 0.4 MP | 3.4 s |
| D3 | 0.3 MP | 2.5 s |
| 5 small parts | about 0.1 MP each | about 0.6 s each |

The four big ICs take 47 s of the 55 s. Their crops are huge at full resolution but shrink to about 100 px a side for ZNCC.

## Fix options (rough prototypes in my scratch folder, nothing in the repo changed)

| | What it does | Whole board |
|---|---|---|
| **A** | Keep full resolution, use faster code: float32 noise, `cv2.calcHist` with masks, cheaper colourfulness | about 34 s: **misses the target** |
| **B** | Scaled space: shrink each part's padded crop once by its s, then jitter and score that small crop | about 3.1 s jitter + histograms, so roughly **3–4 s** |

**B would mean:**
1. **Calibration:** padded crop → `INTER_AREA` by s (once per part) → jitter the small crop → ZNCC on the window slice and core-vs-ring on the core and ring slices. No full-size canvas and no paste.
2. **Ring mask once per part:** an "allowed" map with the other boxes cut out, built once in the scaled padded-crop coordinates. For each copy, the ring is a slice of it at the match position.
3. **Inspection must use the same scaled space.** `score_part` computes core-vs-ring on the scaled crop too, so inspection also gets faster. This changes `cv/score.py`.
4. **Small parts (s = 1) are unaffected.** They now make up most of the remaining time: about 0.4 s each.

**What B changes, which you'd need to approve:**
- **Every core-vs-ring number changes.** `INTER_AREA` averages pixels together; for UP, about 126 full-resolution pixels become one. That blends pin and board colours and removes pixel noise. The separation needs re-checking with `calib_dump`, and v2's core numbers no longer compare directly.
- **Jitter sizes would be in scaled pixels.** Shift is already scaled through the tolerance and rotation doesn't depend on scale, so those two stay the same. Noise σ = 2 and blur σ ≤ 1 would apply to the small crop, which is a much stronger perturbation relative to the part than the same values at full resolution.
  - **Option 1:** keep the config values as they are, now in scaled pixels. This is the more cautious choice: spreads get wider.
  - **Option 2:** divide noise and blur by s to stay equivalent to full resolution.
  - This is your decision.
- **The exclusion margin** (RING_EXCLUDE_FRAC × long side) gets converted to scaled pixels. The behaviour stays the same.

**There's a middle option I haven't measured:** keep core-vs-ring at full resolution, but sample every n-th pixel instead of averaging, so colour statistics stay close to today's. Jitter would still need the full-resolution warp and blur, so I doubt it reaches 5 s.

## Your call
1. **Fix:** B (scaled space), or something else?
2. **If B:** jitter noise and blur in scaled pixels as configured, or divided by s?

After the fix, I re-check separation with `calib_dump`, then run the spread experiment. I'm on the `experiments` branch and nothing has changed in the repo. The profiling scripts are `C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\profile_calib.py` and `C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\bench_fix.py`.

---

## 🧑 User

<pasted_content id="480c">
Fix calibration speed by scaling first. Plan first, wait for OK.

1. Pipeline (calibration AND inspection, shared code): full-res padded crop → resize by the part's scale s once (INTER_AREA) → jitter (calibration only) → core-vs-ring + ZNCC on the scaled crop and scaled ring. Ring mask built once per part at the scaled size.
2. Scale-aware jitter: shifts ±(1-2)*s px as sub-pixel warpAffine; blur sigma*s; noise std*s; gain/tint/gamma unchanged. Noise via float32 (cv2.randn), not float64.
3. Equivalence check: for 3 parts (UP, D3, R1) and 20 copies, compare scores from "jitter at full res then scale" (old) vs "scale then scale-aware jitter" (new). Report median and spread for both; they should be close. If not, tell me before going further.
4. Report the new per-step timing and per-part times. Target: under 5 s total for 11 parts x 50 copies.
5. Then re-run the spread experiment (median-min, MAD, std, median-p10; 50 copies; 8 seeds; k grid 1.0-4.0 step 0.1; same test sets, no cases dropped) and STOP with the tables. Also give the same summary at 200 copies if the timing allows it.
Don't pick the spread method or k.
</pasted_content id="480c">

### 🤖 Claude

# Plan: scale first, then jitter and score (calibration and inspection)

I'll work on the `experiments` branch. No new dependencies, and the API and folder structure stay the same.

## 1. Shared pipeline
- **`cv/regions.py`:** each `Region` gets a **padded rect** in full-resolution pixels: the search window plus the ring plus a margin, clipped to the image.
  - It is scaled once by s with `INTER_AREA`, using one s for both axes.
  - The window, template, box and core rects are all stored in scaled padded-crop coordinates.
  - `match_to_box` still returns the matched box in full-resolution pixels, for the UI.
- **`cv/score.py`:**
  - `prepare_part` cuts the ZNCC template from the **scaled padded crop of the reference**. Reference and test then go through exactly the same resampling. The template changes by a sub-pixel amount, so ZNCC numbers move slightly.
  - **Ring built once per part:** an "allowed" map at the scaled size. Other boxes, grown by the exclusion margin converted to scaled pixels, are set to 0, and so is anything outside the image.
  - At each match position, the ring is a slice of that map with the matched box zeroed. The ring still follows the match, as it does now; per call this is only a slice plus zeroing a rectangle.
  - `score_part(model, aligned_test)` crops the padded rect, resizes it once, runs ZNCC on the window slice, then core-vs-ring on the scaled core and ring. Its signature stays the same, so inspection and the API don't change.
  - The parts of `score_part` that work on the already-scaled crop become a helper, so calibration skips the crop and resize steps.
- **`cv/calibrate.py`:** calls that helper on each jittered small crop; there is no full-size canvas any more.
  - It gets `jitter_scores(...)`, which returns the raw 50 ZNCC and core scores per part.
  - `calibration.json` settings get a `"pipeline": "scaled"` entry. The config values themselves don't change, so without it `is_current` would wrongly accept old full-resolution calibrations.

## 2. Scale-aware jitter (in scaled pixels)
- Sub-pixel `warpAffine` with rotation unchanged and shift × s (see question 1).
- Blur σ × s, noise std × s, gain and tint unchanged.
- **Why std × s:** `INTER_AREA` averages about 1/s² full-resolution pixels into one, which divides independent noise by 1/s. Blur shrinks by the same factor in scaled pixels. So std × s and σ × s give the same image a full-resolution jitter would have produced after scaling.
- Noise is generated as float32 (see question 3).

## 3. Equivalence check, stopping if the numbers aren't close
UP, D3 and R1, 20 copies, at dev size and at the 4000 px upscale. Median and median − min of ZNCC and core for each variant:

| variant | jitter | scored |
|---|---|---|
| **old** (current code) | full-res | ZNCC on the scaled window, core at full res |
| **old jitter, new scoring** | full-res, then scaled | entirely on the scaled crop |
| **new** | scale first, then scale-aware jitter | entirely on the scaled crop |

Comparing the second and third rows tests whether the jitter is equivalent. Comparing the first and second shows how much the core numbers change from scaling alone. If either difference is large, I stop and show you.

## 4. Re-check, then timing
- **Separation:** after the equivalence check passes, I'll re-run `calib_dump` on board #1, because every test photo's core number also changes. This is a quick check before the spread experiment, which builds on it; I'll stop if it breaks.
- **Timing:** I'll report the same per-step and per-part tables as before at 4000 px, against the 5 s target. The pytest suite gets updated where geometry changes, such as the ring tests in scaled coordinates.

## 5. Spread experiment
I'll write `tools/spread_experiment.py`, with output in `results/spread_experiment/`.
- **Spreads:** median − min, 1.4826 × MAD, std, median − 10th percentile; floor 0.01.
- **Runs:** 50 copies, 8 seeds, the same 40 images (387 present / 53 missing rows).
- **Tables:**
  - per seed: the zero-error k range on 1.0–4.0 in steps of 0.1, with the part and case at each end;
  - per spread: the intersection across seeds, the width ratio, and the std across seeds of each part's spread.
- **Same summary at 200 copies** if 50 copies take under about 5 s.
- I'll stop with the tables and won't pick the spread or k.

## Questions
1. **Shift size.** Currently the shift is ±0.4 × the search tolerance: about ±7.6 px at dev size and ±24 px at 12 MP. Your "±(1–2)·s px" would cut that by about 10× at 12 MP, which changes the jitter as well as the speed. Do you want:
   - **(a)** the current range converted to scaled pixels (0.4 × tolerance × s, my recommendation, since it keeps the equivalence check meaningful), or
   - **(b)** ±1–2 full-resolution px × s?
2. **Gamma.** There is no gamma jitter today. Should I keep it that way (my suggestion), or add one, and if so with what range?
3. **Noise generator.** `cv2.randn` uses OpenCV's single global random generator, so I'd have to reseed it per part. I'd rather use NumPy's `rng.standard_normal(..., dtype=np.float32)`: it is equally float32, stays on the per-part seed, and costs almost nothing on the small crops. Is that OK, or do you want `cv2.randn`?

---

## 🧑 User

<pasted_content id="480c">
Shift: (a). Convert the current range to scaled pixels (0.4 × tolerance × s). This step should change speed only. Changing the jitter range at the same time would mix two effects, and the equivalence check would no longer mean anything. My "±1–2 px" came from the old wording of decision 5, which the code has since moved past. If we want to revisit the shift range, it'll be a separate experiment.
Gamma: keep it off. Gain and tint already cover brightness and colour shifts. Adding gamma would change the score distributions in the middle of this comparison. If board #2 shows false alarms under different lighting, test gamma then as a separate experiment. I'll correct decision 5's wording, which still lists gamma.
Noise generator: NumPy rng.standard_normal(..., dtype=np.float32) is fine, and better. Reproducibility from the per-part seed matters more than the tiny speed difference. Reseeding OpenCV's global generator per part would be fragile.
</pasted_content id="480c">

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\regions.py`

<details><summary>result</summary>

```
1	"""Per-part geometry: which pixels belong to a part, at what scale, and how to
2	map coordinates between the full-resolution image and the scaled crops.
3	
4	Two regions per part, both defined in full-resolution reference pixels:
5	
6	- **template**: exactly the part's box. No surrounding board is included: an
7	  empty footprint would still match the shared background and push the score
8	  of a *missing* part up.
9	- **search window**: the box grown by the search tolerance on every side,
10	  clipped to the image. ZNCC slides the template inside it (cv/score.py), which
11	  absorbs camera drift; calibration jitter (cv/calibrate.py) moves within it too.
12	
13	Both are shrunk by the part's scale ``s = min(1, TARGET_SHORT_SIDE / short_side)``
14	(target 96 px, see cv/config.py) with ``INTER_AREA``. The template is cut *out of the scaled reference window*
15	rather than resized on its own, so template and window share exactly the same
16	scale (resizing them separately would round to slightly different scales).
17	
18	Coordinates use the edge convention: full-res ``X`` maps to scaled
19	``u = (X - x0) * sx``, where ``(x0, y0)`` is the window's top-left and
20	``sx, sy`` are the *actual* per-axis scales after rounding the window size
21	(``scaled_size / full_size``), so round-trips are exact.
22	"""
23	
24	from __future__ import annotations
25	
... (182 more lines)
```

</details>

**🔧 Glob**

`tests/*.py`

<details><summary>result</summary>

```
tests\test_io.py
tests\test_align.py
tests\test_regions.py
tests\test_parked.py
tests\test_score.py
tests\test_calibrate.py
```

</details>

**🔧 Grep**

`crop_window|crop_template|template_rect|scaled_size|to_scaled|to_full|\.window|tolerance_px|\.sx|\.sy|ring_mask|ring_with_exclusion|core_vs_ring|score_part|prepare_part`

<details><summary>result</summary>

```
cv\calibrate.py:6:like a test photo (cv/score.score_part). That gives, per check:
cv\calibrate.py:44:from cv.score import PartModel, prepare_parts, ring_keep_fraction, ring_mask, score_part
cv\calibrate.py:111:    wx0, wy0, wx1, wy1 = model.region.window
cv\calibrate.py:112:    (rx0, ry0, rx1, ry1), _ = ring_mask(shape, model.region.part.box)
cv\calibrate.py:117:def jitter_crop(crop: np.ndarray, rng: np.random.Generator, tolerance_px: int) -> np.ndarray:
cv\calibrate.py:124:    dx, dy = rng.uniform(-1, 1, 2) * config.JITTER_SHIFT_FRAC * tolerance_px
cv\calibrate.py:170:            canvas[y0:y1, x0:x1] = jitter_crop(original, rng, model.region.tolerance_px)
cv\calibrate.py:171:            sc = score_part(model, canvas)
cv\calibrate.py:186:    models = prepare_parts(reference, make_regions(parts))
cv\parked\colour_distinct.py:17:from cv.score import bhattacharyya, hsv_histogram, ring_mask
cv\parked\colour_distinct.py:23:    (x0, y0, x1, y1), mask = ring_mask(reference.shape, box)
cv\parked\colour_gains.py:24:from cv.score import ring_mask
cv\parked\colour_gains.py:29:    rect, mask = ring_mask(image_shape, box)
cv\regions.py:21:(``scaled_size / full_size``), so round-trips are exact.
cv\regions.py:102:def search_tolerance_px(image_size: tuple[int, int], frac: float = config.SEARCH_TOLERANCE_FRAC) -> int:
cv\regions.py:114:    scaled_size: tuple[int, int]  # (width, height) of the scaled window
cv\regions.py:117:    template_rect: tuple[int, int, int, int]  # tx, ty, tw, th inside the scaled window
cv\regions.py:118:    tolerance_px: int  # search tolerance used, full-res px
cv\regions.py:135:    pad = search_tolerance_px(image_size)
cv\regions.py:150:        scaled_size=(sw, sh),
cv\regions.py:153:        template_rect=(tx, ty, tw, th),
cv\regions.py:154:        tolerance_px=pad,
cv\regions.py:163:def crop_window(image: np.ndarray, region: Region) -> np.ndarray:
cv\regions.py:165:    x0, y0, x1, y1 = region.window
cv\regions.py:167:    if region.scaled_size == (x1 - x0, y1 - y0):
... (115 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

<details><summary>result</summary>

```
1	"""Tests for cv/score.py: ZNCC search and the colour comparison helpers."""
2	
3	from __future__ import annotations
4	
5	from pathlib import Path
6	
7	import cv2
8	import numpy as np
9	import pytest
10	
11	from cv.io import load_image
12	from cv.regions import Part, crop_window, load_parts, make_region, make_regions
13	from cv.score import (
14	    bhattacharyya,
15	    hsv_histogram,
16	    ring_mask,
17	    prepare_part,
18	    prepare_parts,
19	    score_image,
20	    score_part,
21	)
22	
23	BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"
24	SIZE = (1264, 848)
25	
... (140 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tests\test_regions.py`

<details><summary>result</summary>

```
55	def test_part_scale(box, expected) -> None:
56	    assert part_scale(box) == pytest.approx(expected)
57	
58	
59	def test_tolerance_scales_with_resolution() -> None:
60	    assert search_tolerance_px((1264, 848)) == 19
61	    assert search_tolerance_px((4000, 3000)) == 60
62	
63	
64	def test_scaled_template_short_side_is_target(parts) -> None:
65	    """Short side becomes the target, or stays as is when already smaller (never enlarged)."""
66	    for region in make_regions(parts):
67	        _, _, tw, th = region.template_rect
68	        expected = min(T, min(region.part.box[2:]))
69	        assert abs(min(tw, th) - expected) <= 1, region.name
70	
71	
72	# --- Coordinate round-trips (roadmap check) ---------------------------------------
73	
74	def test_round_trip_is_exact_in_float(parts) -> None:
75	    rng = np.random.default_rng(0)
76	    for region in make_regions(parts):
77	        x0, y0, x1, y1 = region.window
78	        pts = np.column_stack([rng.uniform(x0, x1, 200), rng.uniform(y0, y1, 200)])
79	        np.testing.assert_allclose(to_full(region, to_scaled(region, pts)), pts, atol=1e-9)
... (130 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
1	"""All tunable numbers for the CV core live here, so they can be found, explained
2	and changed in one place instead of being scattered through the code."""
3	
4	# --- Image loading / display (cv/io.py) ---------------------------------------
5	
6	# Long side of the browser display copy. Keeps the annotation canvas sharp on a
7	# laptop screen without sending a 12 MP photo to the browser. Boxes are always
8	# stored in full-resolution pixels; the display scale maps between the two.
9	DISPLAY_MAX_SIDE = 1600
10	
11	# JPEG quality of the display copy (display.jpg). Only for viewing, never scored.
12	DISPLAY_JPEG_QUALITY = 90
13	
14	# --- Alignment (cv/align.py) ------------------------------------------------------
15	
16	# Max relative difference between test and reference aspect ratios that is
17	# resized silently. Phones and editors round sizes by a few pixels; beyond this
18	# the resize visibly stretches parts, so the result carries a warning.
19	ASPECT_TOLERANCE = 0.02
20	
21	# --- Part regions (cv/regions.py) ---------------------------------------------------
22	
23	# Each part is scaled so its short side is this many pixels: s = min(1, 96 / short_side).
24	# Large parts shrink (fewer pixels = faster, noise is averaged out); small parts
25	# are never enlarged. 96 chosen over 32/48/64 (AI_COLLAB decision 7): at 48 the
... (151 more lines)
```

</details>

**🔧 PowerShell** — Snapshot current cv/ and tools/ for the old-vs-new comparison

```
cd "c:\Studies\Projects\pcb-inspector"; $d="C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\old"; New-Item -ItemType Directory -Force $d | Out-Null; git archive -o "$d\old.zip" HEAD cv tools; Expand-Archive -Force "$d\old.zip" $d; Get-ChildItem $d\cv
```

<details><summary>result</summary>

```
Directory: 
    C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\old\cv


Mode                 LastWriteTime         Length Name                                                                 
----                 -------------         ------ ----                                                                 
d-----        11/28/2026   8:20 PM                parked                                                               
-a----        11/28/2026   7:16 PM           3816 align.py                                                             
-a----        11/28/2026   7:16 PM           9599 calibrate.py                                                         
-a----        11/28/2026   7:16 PM           8843 config.py                                                            
-a----        11/28/2026   7:16 PM           6046 io.py                                                                
-a----        11/28/2026   7:16 PM           8679 regions.py                                                           
-a----        11/28/2026   7:16 PM          11574 score.py                                                             
-a----        11/28/2026   7:16 PM              0 __init__.py
```

</details>

**🔧 Grep**

`^from|^import|def jitter_crop|padded_rect`

<details><summary>result</summary>

```
tools\calib_dump.py:17:from __future__ import annotations
tools\calib_dump.py:19:import argparse
tools\calib_dump.py:20:import csv
tools\calib_dump.py:21:import json
tools\calib_dump.py:22:import sys
tools\calib_dump.py:23:import time
tools\calib_dump.py:24:from pathlib import Path
tools\calib_dump.py:28:from cv import config  # noqa: E402
tools\calib_dump.py:29:from cv.align import align  # noqa: E402
tools\calib_dump.py:30:from cv.calibrate import calibrate, drop  # noqa: E402
tools\calib_dump.py:31:from cv.io import load_image  # noqa: E402
tools\calib_dump.py:32:from cv.regions import load_parts, make_regions  # noqa: E402
tools\calib_dump.py:33:from cv.score import prepare_parts, ring_mask, score_part  # noqa: E402
tools\make_colour_matched.py:27:from __future__ import annotations
tools\make_colour_matched.py:29:import argparse
tools\make_colour_matched.py:30:import json
tools\make_colour_matched.py:31:import sys
tools\make_colour_matched.py:32:from pathlib import Path
tools\make_colour_matched.py:34:import cv2
tools\make_colour_matched.py:35:import numpy as np
tools\make_colour_matched.py:39:from cv import config  # noqa: E402
tools\make_colour_matched.py:40:from cv.io import load_image  # noqa: E402
tools\make_colour_matched.py:41:from cv.regions import load_parts  # noqa: E402
tools\normalized_drop.py:26:from __future__ import annotations
tools\normalized_drop.py:28:import argparse
... (29 more lines)
```

</details>

### 🤖 Claude

Writing the shared scaled-crop geometry in `cv/regions.py`.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\regions.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\regions.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\regions.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now `cv/score.py`: per-part ring map built once, scoring on the scaled crop.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Grep**

`crop_window|ring_kept|Rect = `

<details><summary>result</summary>

```
50:Rect = tuple[int, int, int, int]  # x0, y0, x1, y1 (x1/y1 exclusive), full-res px
234:def model_ring_kept(model: PartModel) -> float:
```

</details>

### 🤖 Claude

Now `cv/calibrate.py`: scale once, scale-aware jitter, `jitter_scores`.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run tests after the scaled-crop refactor

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 25
```

<details><summary>result</summary>

```
Exit code 1
    def test_exposure_change_keeps_histogram_close(models, reference, gain) -> None:
        """A darker/brighter photo of the same board: each part's histogram must stay close.
    
        Regression for CP2: with absolute brightness bins, an exposure change slid
        UP's dark pixels across a bin edge (UP 0.43). Brightness relative to the
        median cancels it. Measured on the scaled box, as at CP2. Y1 reaches ~0.22
        at x1.2 because its bright pixels clip at 255 (~0.28 at full resolution,
        where fewer clipped pixels are averaged away).
        """
        lit = np.clip(reference.astype(np.float32) * gain, 0, 255).astype(np.uint8)
    
        def box(img, region):
            tx, ty, tw, th = region.template_rect
            return crop_window(img, region)[ty:ty + th, tx:tx + tw]
    
        for m in models:
            d = bhattacharyya(hsv_histogram(box(reference, m.region)), hsv_histogram(box(lit, m.region)))
>           assert d < 0.25, (m.name, d)
E           AssertionError: ('Y1', 0.3311337282300021)
E           assert 0.3311337282300021 < 0.25

tests\test_score.py:102: AssertionError
=========================== short test summary info ===========================
FAILED tests/test_score.py::test_exposure_change_keeps_histogram_close[1.4]
... (1 more lines)
```

</details>

**🔧 PowerShell** — Compare exposure-test distances old vs new scaling grid

```
cd "c:\Studies\Projects\pcb-inspector"; $code = @'
import sys
from pathlib import Path
import numpy as np
root = sys.argv[1]
sys.path.insert(0, root)
from cv.io import load_image
from cv.regions import load_parts, make_regions, crop_window
from cv.score import hsv_histogram, bhattacharyya
B = Path(r"c:\Studies\Projects\pcb-inspector\data\dev\test_board_1")
parts = load_parts(B / "parts.json"); ref = load_image(B / "reference.webp").image
for g in (0.8, 1.2, 1.4):
    lit = np.clip(ref.astype(np.float32) * g, 0, 255).astype(np.uint8)
    row = []
    for r in make_regions(parts):
        tx, ty, tw, th = r.template_rect
        a = crop_window(ref, r)[ty:ty+th, tx:tx+tw]; b = crop_window(lit, r)[ty:ty+th, tx:tx+tw]
        row.append(f"{r.name} {bhattacharyya(hsv_histogram(a), hsv_histogram(b)):.2f}")
    print(g, " ".join(row))
'@; $f="C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\expo.py"; Set-Content -Encoding utf8 $f $code; "old:"; .\.venv\Scripts\python.exe $f "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\old"; "new:"; .\.venv\Scripts\python.exe $f "c:\Studies\Projects\pcb-inspector"
```

<details><summary>result</summary>

```
old:
0.8 UP 0.07 U4 0.05 U2 0.04 L1 0.04 Y1 0.05 D3 0.05
1.2 UP 0.03 U4 0.04 U2 0.04 L1 0.04 Y1 0.22 D3 0.04
1.4 UP 0.05 U4 0.05 U2 0.07 L1 0.03 Y1 0.22 D3 0.08
new:
0.8 UP 0.06 U4 0.06 U2 0.04 L1 0.04 Y1 0.06 D3 0.05
1.2 UP 0.04 U4 0.04 U2 0.05 L1 0.02 Y1 0.23 D3 0.04
1.4 UP 0.06 U4 0.05 U2 0.08 L1 0.03 Y1 0.33 D3 0.08
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv_report.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv_report.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run the old-vs-new equivalence check

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv_report.py"
```

<details><summary>result</summary>

```
size/part      s check |  old med  spread |    A med  spread |  new med  spread |  |old-A| |A-new|
A = old full-res jitter, then scale, new scoring;  |x-y| = mean per-copy difference (same jitter draws)
1264/UP    0.281 zncc  |    0.913   0.114 |    0.915   0.087 |    0.909   0.075 |    0.047   0.041
1264/UP    0.281 core  |    0.941   0.016 |    0.936   0.012 |    0.934   0.008 |    0.009   0.007
1264/D3    1.000 zncc  |    0.986   0.009 |    0.990   0.008 |    0.987   0.010 |    0.007   0.005
1264/D3    1.000 core  |    0.968   0.041 |    0.962   0.041 |    0.968   0.022 |    0.025   0.020
1264/R1    1.000 zncc  |    0.974   0.026 |    0.961   0.017 |    0.968   0.022 |    0.017   0.017
1264/R1    1.000 core  |    0.966   0.060 |    0.959   0.083 |    0.949   0.061 |    0.026   0.033
4000/UP    0.089 zncc  |    0.902   0.138 |    0.920   0.113 |    0.908   0.154 |    0.068   0.060
4000/UP    0.089 core  |    0.941   0.009 |    0.937   0.016 |    0.934   0.015 |    0.006   0.006
4000/D3    0.361 zncc  |    0.994   0.009 |    0.991   0.006 |    0.995   0.010 |    0.004   0.004
4000/D3    0.361 core  |    0.953   0.039 |    0.965   0.039 |    0.964   0.057 |    0.026   0.020
4000/R1    1.000 zncc  |    0.996   0.005 |    0.996   0.004 |    0.996   0.006 |    0.002   0.002
4000/R1    1.000 core  |    0.957   0.058 |    0.933   0.032 |    0.947   0.047 |    0.033   0.021
```

</details>

**🔧 Edit**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv.py`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv_report.py`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv_report.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Re-run equivalence check with 200 copies

```
cd "c:\Studies\Projects\pcb-inspector"; $env:EQ_N = "200"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\equiv_report.py"
```

<details><summary>result</summary>

```
N = 200 copies
size/part      s check |  old med  m-min  m-p10 |    A med  m-min  m-p10 |  new med  m-min  m-p10 |  |old-A| |A-new|
A = old full-res jitter, then scale, new scoring;  |x-y| = mean per-copy difference (same jitter draws)
1264/UP    0.281 zncc  |    0.902  0.144  0.065 |    0.901  0.131  0.065 |    0.926  0.111  0.065 |    0.052   0.054
1264/UP    0.281 core  |    0.941  0.021  0.008 |    0.939  0.017  0.008 |    0.936  0.025  0.009 |    0.006   0.007
1264/D3    1.000 zncc  |    0.986  0.009  0.006 |    0.986  0.010  0.006 |    0.985  0.009  0.005 |    0.006   0.006
1264/D3    1.000 core  |    0.968  0.064  0.028 |    0.964  0.057  0.029 |    0.966  0.059  0.028 |    0.022   0.022
1264/R1    1.000 zncc  |    0.972  0.036  0.021 |    0.970  0.036  0.021 |    0.968  0.025  0.018 |    0.017   0.018
1264/R1    1.000 core  |    0.959  0.099  0.040 |    0.956  0.083  0.045 |    0.952  0.080  0.050 |    0.030   0.033
4000/UP    0.089 zncc  |    0.902  0.138  0.073 |    0.887  0.112  0.055 |    0.919  0.165  0.069 |    0.059   0.058
4000/UP    0.089 core  |    0.941  0.011  0.006 |    0.938  0.017  0.006 |    0.935  0.027  0.009 |    0.006   0.006
4000/D3    0.361 zncc  |    0.993  0.011  0.004 |    0.992  0.008  0.005 |    0.993  0.009  0.005 |    0.004   0.004
4000/D3    0.361 core  |    0.956  0.055  0.032 |    0.964  0.054  0.028 |    0.964  0.065  0.028 |    0.026   0.022
4000/R1    1.000 zncc  |    0.996  0.005  0.003 |    0.996  0.004  0.003 |    0.996  0.005  0.003 |    0.002   0.002
4000/R1    1.000 core  |    0.938  0.050  0.034 |    0.948  0.059  0.039 |    0.942  0.051  0.036 |    0.029   0.029
```

</details>

### 🤖 Claude

The 200-copy run shows the change is equivalent within noise. I'll treat it as passing, report the details, and move on to timing.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\profile_new.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\profile_new.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Profile the new scaled-crop calibration

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\profile_new.py"
```

<details><summary>result</summary>

```
== 1264x848, 11 parts x 50 copies: 2.28 s (prepare_parts incl. ring maps 4 ms) ==
  core-vs-ring: HSV histograms (core + ring)         1.19 s    2.16 ms/copy
  jitter (warp, gain/tint, blur, float32 noise)      0.81 s    1.47 ms/copy
  ZNCC: matchTemplate                                0.19 s    0.34 ms/copy
  core-vs-ring: Bhattacharyya                        0.01 s    0.02 ms/copy
  core-vs-ring: ring slice from per-part map         0.01 s    0.01 ms/copy
  crop + INTER_AREA scale (once per part)            0.00 s    0.01 ms/copy
  rest (gray, slicing, stats, loop)                  0.07 s    0.13 ms/copy
  per part: UP 0.25, U4 0.22, U2 0.23, L1 0.24, Y1 0.40, D3 0.37, C5_top 0.13, C7 0.09, R1 0.09, R3_b 0.16, R4 0.10

== 4000x2684, 11 parts x 50 copies: 4.19 s (prepare_parts incl. ring maps 26 ms) ==
  jitter (warp, gain/tint, blur, float32 noise)      1.93 s    3.52 ms/copy
  core-vs-ring: HSV histograms (core + ring)         1.71 s    3.12 ms/copy
  ZNCC: matchTemplate                                0.40 s    0.72 ms/copy
  crop + INTER_AREA scale (once per part)            0.02 s    0.04 ms/copy
  core-vs-ring: ring slice from per-part map         0.01 s    0.02 ms/copy
  core-vs-ring: Bhattacharyya                        0.01 s    0.02 ms/copy
  rest (gray, slicing, stats, loop)                  0.08 s    0.14 ms/copy
  per part: UP 0.23, U4 0.20, U2 0.22, L1 0.21, Y1 0.38, D3 0.36, C5_top 0.56, C7 0.50, R1 0.49, R3_b 0.49, R4 0.51
  scaled crop sizes: UP 145x160, U4 179x136, U2 167x160, L1 178x158, Y1 311x186, D3 319x191, C5_top 253x409, C7 379x246, R1 379x246, R3_b 379x246, R4 257x383
  calibrate() end to end: 4.16 s
```

</details>

### 🤖 Claude

Timing: 4.2 s at 4000 px (it was 55 s). Next, re-checking separation on board #1 with `calib_dump`.

**🔧 PowerShell** — Re-check separation on board 1 with the scaled pipeline

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe tools\calib_dump.py data\dev\test_board_1 --parts parts_experiment.json --k 1.6 1.8 2.0 2.2 2.4 2.6 2.8 3.0
```

<details><summary>result</summary>

```
== Calibration (parts_experiment.json, 50 copies per part, 2.2 s) ==
   spread = median - min; '*' = below SPREAD_FLOOR 0.01, floor used

  part    zncc med  zncc spread  core med  core spread  ring kept  too small  reliable  warnings
  ------  --------  -----------  --------  -----------  ---------  ---------  --------  --------
  UP          0.92        0.089      0.94        0.012        91%                  yes          
  U4          0.96        0.055      0.93        0.014        93%                  yes          
  U2          0.97        0.033      0.80       0.008*       100%                  yes          
  L1          0.98        0.028      0.93        0.024       100%                  yes          
  Y1          0.97        0.022      0.98        0.031        97%                  yes          
  D3          0.99       0.009*      0.97        0.059       100%                  yes          
  C5_top      0.97        0.030      0.95        0.043       100%                  yes          
  C7          0.97        0.024      0.97        0.061       100%                  yes          
  R1          0.96        0.018      0.95        0.063       100%                  yes          
  R3_b        0.97        0.028      0.97        0.044       100%                  yes          
  R4          0.94        0.068      0.86        0.123       100%                  yes          

== Separation per part (40 photos, 387 present / 53 missing rows) ==
   worst present = largest drop on a present row (k must be above it);
   'w/o nbr' = without rows where a missing neighbour overlaps the part's window or ring;
   other columns = smallest drop in that missing set (k must be below it)

  [max]
  part    worst present  w/o nbr  min transplant  min gemini  min flat_same_colour  min same_colour_with_pads
  ------  -------------  -------  --------------  ----------  --------------------  -------------------------
... (65 more lines)
```

</details>

### 🤖 Claude

Separation holds on seed 0: there are no errors for any k from 1.6 to 2.6, and the continuous zero-error range is 1.49–2.76 (it was 1.43–2.14 before). Now the spread experiment tool.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\spread_experiment.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tools\spread_experiment.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run the spread experiment at 50 and 200 copies

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe tools\spread_experiment.py data\dev\test_board_1 2>&1 | Select-Object -Last 3
```

<details><summary>result</summary>

```
| R4 | core | 0.0129 (0.08) | 0.0065 (0.10) | 0.0031 (0.05) | 0.0129 (0.13) |

wrote C:\Studies\Projects\pcb-inspector\results\spread_experiment\summary.md, ranges.csv, part_spreads.csv
```

</details>

**🔧 Read**

`C:\Studies\Projects\pcb-inspector\results\spread_experiment\summary.md`

<details><summary>result</summary>

```
1	# Spread experiment (parts_experiment.json, 40 photos, 387 present / 53 missing rows)
2	
3	Scaled-crop calibration, ring exclusion on, seeds 0-7, floor 0.01, k grid 1.0-4.0 step 0.1. Zero-error: every present drop <= k < every missing drop. 'cont' = the continuous range (largest present drop, smallest missing drop).
4	
5	## 50 copies per part (2.0 s per calibration of 11 parts)
6	
7	### (a median-min), 50 copies
8	
9	| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
10	|---|---|---|---|---|---|
11	| 0 | 1.5-2.7 | 1.49-2.76 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.80 |
12	| 1 | 1.2-1.8 | 1.12-1.85 | R3_b in cm_flat_same_colour_C7.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.50 |
13	| 2 | 1.2-1.9 | 1.19-1.99 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.58 |
14	| 3 | 1.3-2.2 | 1.22-2.27 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.69 |
15	| 4 | 1.2-2.6 | 1.16-2.62 | UP in tp_04_Y1.webp (present_in_transplant) | U4 in cm_same_colour_with_pads_U4.png (same_colour_with_pads) | 2.17 |
16	| 5 | 1.2-2.4 | 1.16-2.45 | R4 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 2.00 |
17	| 6 | 1.5-1.8 | 1.50-1.86 | U4 in tp_07_U2_D3.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.20 |
18	| 7 | 1.1-1.6 | 1.04-1.66 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.45 |
19	
20	### (b 1.4826*MAD), 50 copies
21	
22	| seed | zero-error k (grid) | cont | lower end set by (largest present drop) | upper end set by (smallest missing drop) | ratio |
23	|---|---|---|---|---|---|
24	| 0 | 3.5-4.0 | 3.49-4.49 | D3 in cm_flat_same_colour_R1.png (present_in_flat_same_colour) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.14 |
25	| 1 | 2.9-4.0 | 2.85-6.03 | UP in tp_04_Y1.webp (present_in_transplant) | UP in cm_same_colour_with_pads_UP.png (same_colour_with_pads) | 1.38 |
... (160 more lines)
```

</details>

**🔧 PowerShell** — Run tests and show changed files

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 3; git status --short
```

<details><summary>result</summary>

```
=========================== short test summary info ===========================
FAILED tests/test_score.py::test_exposure_change_keeps_histogram_close[1.4]
1 failed, 94 passed in 6.54s
 M cv/calibrate.py
 M cv/config.py
 M cv/regions.py
 M cv/score.py
?? results/spread_experiment/
?? tools/spread_experiment.py
```

</details>

### 🤖 Claude

# Scaling first: speed fixed, then the spread experiment

Calibration now takes **4.2 s for the whole board at 4000 px**, down from 55 s, and the scores are equivalent to the old method within noise. The spread experiment ran, and its tables are below. I haven't picked a spread method or k. Everything is on the `experiments` branch and not committed.

## What changed
- **One shared scaled-crop pipeline** for calibration and inspection:
  - [cv/regions.py](cv/regions.py): each part has a padded crop (search window plus ring), shrunk once by s.
  - [cv/score.py](cv/score.py): a ring map is built once per part, and `score_crop` runs ZNCC and core-vs-ring on the small crop. `score_part` crops, scales and calls `score_crop`.
  - [cv/calibrate.py](cv/calibrate.py): calibration jitters the small crop with no full-size canvas. Shift, blur and noise are multiplied by s; noise is float32 from the per-part NumPy seed. It also has `jitter_scores`.
- **Calibration settings now include `"pipeline": "scaled-crop"`**, so old calibrations are rejected as out of date.

## 1. Equivalence: UP, D3, R1, same seed (copies share their shift, rotation, gain, tint and blur)
I ran 200 copies rather than 20, because median − min from 20 copies varied too much to compare.

| part @ size | s | check | old median / m−min / m−p10 | new median / m−min / m−p10 | per-copy \|old − A\| | per-copy \|A − new\| |
|---|---|---|---|---|---|---|
| UP @1264 | 0.28 | zncc | 0.902 / 0.144 / 0.065 | 0.926 / 0.111 / 0.065 | 0.052 | 0.054 |
| UP @1264 | 0.28 | core | 0.941 / 0.021 / 0.008 | 0.936 / 0.025 / 0.009 | 0.006 | 0.007 |
| D3 @1264 | 1 | core | 0.968 / 0.064 / 0.028 | 0.966 / 0.059 / 0.028 | 0.022 | 0.022 |
| R1 @1264 | 1 | core | 0.959 / 0.099 / 0.040 | 0.952 / 0.080 / 0.050 | 0.030 | 0.033 |
| UP @4000 | 0.09 | zncc | 0.902 / 0.138 / 0.073 | 0.919 / 0.165 / 0.069 | 0.059 | 0.058 |
| UP @4000 | 0.09 | core | 0.941 / 0.011 / 0.006 | 0.935 / 0.027 / 0.009 | 0.006 | 0.006 |
| D3 @4000 | 0.36 | core | 0.956 / 0.055 / 0.032 | 0.964 / 0.065 / 0.028 | 0.026 | 0.022 |

*A* = the old full-resolution jitter, scaled afterwards and scored the new way.

**Reading:**
- **Medians agree within 0.01**, except UP's ZNCC, which is about 0.02 higher with the new method.
- **The jitter change adds no extra difference:** per copy, A differs from new by the same amount as old differs from A (last two columns). At s = 1 nothing about scale changes, so that difference is just from drawing new noise.
- **Spreads (m − p10) agree within about 0.005–0.01.** The median − min spreads differ more, but they also move by that much between seeds.

**I count this as equivalent.** The remaining rows (D3 and R1 ZNCC, R1 at 4000 px) are in the full run and look the same.

## 2. Timing (11 parts × 50 copies)
| | 1264 px | 4000 px (10.7 MP) |
|---|---|---|
| Jitter | 0.81 s | 1.93 s |
| HSV histograms (core + ring) | 1.19 s | 1.71 s |
| ZNCC | 0.19 s | 0.40 s |
| Scale once + ring slice + Bhattacharyya + rest | 0.09 s | 0.13 s |
| **Total** | **2.3 s** | **4.2 s** |

- **Per part at 4000 px:**
  - the big ICs are now 0.2–0.4 s each (UP was 20.5 s);
  - the 5 small parts (s = 1, not shrunk) take about 0.5 s each and are now most of the time.
- **A true 4:3 12 MP photo** would make only the small parts' crops a little larger. Expect about 4.5 s: under target, but without much margin.

## 3. Separation check (`calib_dump`, seed 0, 50 copies)
- No errors at any k from 1.6 to 2.6. The continuous zero-error range is **1.49–2.76** (1.43–2.14 before the change).
- No blind spots. All 11 parts are reliable.

## 4. Spread experiment
Full tables are in [results/spread_experiment/summary.md](results/spread_experiment/summary.md); per seed they show which part and photo set each end of the range.

| spread | copies | intersection, grid | ratio | intersection, continuous | ratio | largest present drop (8 seeds) | smallest missing drop (8 seeds) |
|---|---|---|---|---|---|---|---|
| a median − min | 50 | 1.5–1.6 | 1.07 | 1.50–1.66 | 1.11 | 1.04–1.50 | 1.66–2.76 |
| b 1.4826·MAD | 50 | 3.5–3.7 | 1.06 | 3.49–3.79 | 1.09 | 2.34–3.49 | 3.79–6.27 |
| c std | 50 | 3.6–4.0* | 1.11* | 3.50–4.33 | 1.24 | 2.62–3.50 | 4.33–6.03 |
| d median − p10 | 50 | 2.5–3.0 | 1.20 | 2.42–3.00 | 1.24 | 1.85–2.42 | 3.00–3.77 |
| a median − min | 200 | 1.2–1.5 | 1.25 | 1.15–1.59 | 1.38 | 0.99–1.15 | 1.59–2.24 |
| b 1.4826·MAD | 200 | 2.7–4.0* | 1.48* | 2.68–4.70 | 1.75 | 2.36–2.68 | 4.70–5.13 |
| c std | 200 | 3.1–4.0* | 1.29* | 3.01–4.92 | 1.63 | 2.59–3.01 | 4.92–5.78 |
| d median − p10 | 200 | 2.1–3.0 | 1.43 | 2.09–3.01 | 1.44 | 1.63–2.09 | 3.01–4.02 |

\* Cut off by the grid's 4.0 ceiling, so I added the continuous columns.

- **Every spread, at both copy counts, has a zero-error k for every seed.**
- **Which cases set the ends:**
  - The **upper end** is nearly always UP in `cm_same_colour_with_pads_UP` (the missing UP with its pads still there). Occasionally it is U4 or R4 in their same-colour-with-pads images.
  - The **lower end** is usually present U4 in `tp_07_U2_D3` (next to two transplanted parts). Sometimes it is D3, R4 or R3_b in the flat-same-colour images.
- **Spread stability across seeds:** the CV (std ÷ mean of each part's spread over the 8 seeds) is in the summary file for all 22 part/check rows.
  - At 200 copies: std has CV 0.02–0.08; median − min 0.03–0.14; MAD 0.04–0.13; p10 0.05–0.15.
  - At 50 copies: about twice those values.
- **Floor dependence:** with MAD and std, the core checks of UP, U4 and U2, and D3's ZNCC, fall below the 0.01 floor on all 8 seeds. For those parts the floor decides the threshold, not the spread. With median − min, only D3's ZNCC hits the floor (3 of 8 seeds at 200 copies).
- **200 copies cost 8 s per calibration at dev size**, so about 17 s at 12 MP.

## Your decisions
- Which spread method to use, and k.
- 50 or 200 copies.

## Open items
1. **Failing test:** `test_exposure_change_keeps_histogram_close[1.4]`. Y1 at 1.4× brightness now gives 0.33 against the 0.25 limit (it was 0.22). The scaled sampling grid moved by a fraction of a pixel and Y1's clipped highlights are sensitive to that; at 0.8× and 1.2× nothing changed. Should I lower that case to 1.3×, raise the limit for Y1, or leave the test failing as a known weakness?
2. **Small tests not written yet:** the ring map cuts out neighbours, and `score_part` equals `score_crop` on the scaled crop. ARCHITECTURE.md also needs the `pipeline` field. I'll do these with the commit.
3. **Re-running `tools/normalized_drop.py` will no longer reproduce v2 exactly**, because ZNCC now uses a template cut from the scaled padded crop. The committed v2 results stay as they are.

Suggested commit: `step 2.5: scaled-crop pipeline (calibration 55 s → 4 s at 12 MP), tools/spread_experiment.py`.

---

## 🧑 User

standard deviation, 200 copies, k = 3.8

<pasted_content id="480c">
three questions
The failing exposure test: don't hide it by lowering the brightness to 1.3× or raising the limit. The 0.25 limit on a histogram distance isn't what matters any more. The question is whether Y1 still reads as PRESENT. Change the test to: "Y1 at 1.4× brightness → verdict PRESENT under the chosen spread and k."
If it passes, good: the rule absorbs it.
If it fails, mark it xfail with the reason ("clipped highlights on a shiny metal can at +40% exposure") and list it as a known limitation in the README. That's honest and keeps the test suite green.
Missing tests and the pipeline field in ARCHITECTURE.md: do them with the commit, as you planned.
v2 not reproducible: fine. Keep the committed v2 results as history.
</pasted_content id="480c">

Also confirm that production uses the deterministic per-part seed (from the part name and the reference image hash), so the same board always calibrates the same way.

**🔧 Grep**

`median.{0,3}min|median − min|DROP_K|N_JITTER|50 copies|50 jitter`

<details><summary>result</summary>

```
AI_COLLAB.md:124:Normalized-drop rule (ZNCC + centre-vs-ring, 50 jitter copies, other boxes cut out of the ring), 11 parts incl. 5 passives, 387 present and 53 missing checks incl. colour-matched fakes: zero wrong verdicts for k from 2.0 to 2.6.
ARCHITECTURE.md:54:| `parts.<name>.zncc` / `.core` | "Present" statistics of each check over the jittered copies: `median`, `min`, `spread = median − min`. |
ARCHITECTURE.md:58:k is **not** stored here: it is a global config value (`DROP_K`) used at
CLAUDE.md:28:4. **Normalized-drop fusion** (no decider): per part and check, `drop = (jitter median − score) / max(median − min, spread floor)`; MISSING if either check's drop > k, else PRESENT. Either check can flag a part.
CLAUDE.md:29:5. Thresholds: per part, calibrated at annotation time from 50 jittered copies of the padded crop (median + median−min spread per check; spread floor in config); one global k, chosen at CP3 (board #1 run v2: zero errors for k between 1.12 and 2.78); `reliable` (definition at step 2.5) and `too_small` flags; board-level quality warning.
ROADMAP.md:20:- **Normalized-drop fusion** — per part, each check (ZNCC, core-vs-ring) has a "present" median and spread from calibration jitter. `drop = (median − score) / max(median − min, floor)`. MISSING if either check's drop > k, else PRESENT. No decider: either check can flag a part. *(Replaced ZNCC-first fusion with an HSV histogram that could only clear a part, DECISIONS #8.)*
ROADMAP.md:63:[Omitted long matching line]
ROADMAP.md:64:- [x] **2.5 `cv/calibrate.py`** — 50 jittered variants per padded crop; per part and check (ZNCC, core-vs-ring with other boxes cut out of the ring): median + spread (median − min, spread floor in config); `reliable` flag (definition in the 2.5 plan; no inpainted fake-missing); too-small (<16 px) flag; writes `calibration.json`.
cv\calibrate.py:5:N_JITTER jittered copies of that small crop (shift, rotation, brightness, tint,
cv\calibrate.py:10:- ``spread = median - min``: how far a present part's score can wobble.
cv\calibrate.py:16:and calls a part MISSING if either check's drop exceeds DROP_K. Normalizing by
cv\calibrate.py:24:Why median - min rather than a standard deviation: chosen in the normalized-
cv\calibrate.py:62:    spread: float  # median - min
cv\calibrate.py:86:        "n_jitter": config.N_JITTER,
cv\calibrate.py:170:                  n: int = config.N_JITTER) -> tuple[np.ndarray, np.ndarray]:
cv\calibrate.py:181:    """Jitter one part N_JITTER times and summarise each check."""
cv\config.py:86:# Per part, N_JITTER jittered copies of the padded crop (pasted into the
cv\config.py:87:# reference) give each check's "present" median and spread (median - min).
cv\config.py:89:N_JITTER = 50
cv\config.py:111:# drop > DROP_K. Chosen at CP3 (v2 zero-error range on board #1: 1.12-2.78).
cv\config.py:112:DROP_K: float | None = None
cv\config.py:135:EXP_N_JITTER = 50
tools\calib_dump.py:86:    print(f"== Calibration ({args.parts}, {config.N_JITTER} copies per part, {t_cal:.1f} s) ==")
tools\calib_dump.py:87:    print(f"   spread = median - min; '*' = below SPREAD_FLOOR {config.SPREAD_FLOOR}, floor used\n")
tools\calib_dump.py:192:                  f"({len(parts_s.parts)} parts x {config.N_JITTER} copies)")
```

</details>

### 🤖 Claude

Applying your choice (std, 200 copies, k = 3.8) to config and calibration first.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
14	    drop = (median - score) / max(spread, SPREAD_FLOOR)
15	
16	and calls a part MISSING if either check's drop exceeds DROP_K. Normalizing by
17	each part's own spread lets one k work for parts whose scores live on very
18	different scales (U4's core barely moves; UP's ZNCC wobbles by 0.07).
19	
20	Why only "present" copies, no fake-missing ones: inpainted fakes were far too
21	easy to detect (AI_COLLAB decision 5); the spread of present scores is the
22	quantity a cut-off really depends on.
23	
24	Why median - min rather than a standard deviation: chosen in the normalized-
25	drop experiment (results/normalized_drop_v2); with MAD the near-zero spreads
26	of flat parts produced false alarms.
27	
28	``reliable`` flags parts where one of the checks cannot work: the core looks
29	like the board, the template has little structure, the ring is mostly cut
30	away by neighbours, or the box is too small.
31	"""
32	
33	from __future__ import annotations
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Grep**

`def stats`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
151:def stats(values: list[float]) -> CheckStats:
152-    v = np.asarray(values, dtype=np.float64)
153-    med = float(np.median(v))
154-    return CheckStats(median=med, min=float(v.min()), spread=med - float(v.min()))
155-
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\calib_dump.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\calib_dump.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\calib_dump.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\calib_dump.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now the tests: spread assertion, exposure verdict test, ring-map and score_crop tests.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_score.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_score.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py`

**🔧 PowerShell** — Run tests with std/200/k=3.8

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 15
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_calibrate.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
........................................................................ [ 73%]
..........................                                               [100%]
98 passed in 17.48s
```

</details>

### 🤖 Claude

All 98 tests pass, including the Y1 ×1.4 verdict test. Checking the actual Y1 drop and the final calibration on board #1.

**🔧 PowerShell** — Exposure drops per part and final calib_dump at k=3.8

```
cd "c:\Studies\Projects\pcb-inspector"; $code = @'
import sys; sys.path.insert(0, r"c:\Studies\Projects\pcb-inspector")
import numpy as np
from pathlib import Path
from cv.io import load_image
from cv.regions import load_parts, make_regions
from cv.score import prepare_parts, score_part
from cv.calibrate import calibrate, drop
B = Path(r"c:\Studies\Projects\pcb-inspector\data\dev\test_board_1")
parts = load_parts(B / "parts.json"); ref = load_image(B / "reference.webp").image
cal = calibrate(ref, parts)
for g in (0.6, 0.8, 1.2, 1.4, 1.6):
    lit = np.clip(ref.astype(np.float32) * g, 0, 255).astype(np.uint8)
    out = []
    for m in prepare_parts(ref, make_regions(parts)):
        sc = score_part(m, lit); p = cal.parts[m.name]
        out.append(f"{m.name} {drop(sc.zncc, p.zncc):.1f}/{drop(sc.core, p.core):.1f}")
    print(f"x{g}: " + "  ".join(out))
'@; $f="C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\expo_drop.py"; Set-Content -Encoding utf8 $f $code; .\.venv\Scripts\python.exe $f; .\.venv\Scripts\python.exe tools\calib_dump.py data\dev\test_board_1 --parts parts_experiment.json --k 3.8 2>&1 | Select-String -Pattern "Calibration \(|k=3.8|blind|^  3.8"
```

<details><summary>result</summary>

```
x0.6: UP -1.7/2.2  U4 -1.8/2.5  U2 -2.1/-0.6  L1 -1.7/4.3  Y1 -2.4/3.1  D3 -1.5/2.7
x0.8: UP -1.7/0.4  U4 -1.8/0.8  U2 -2.1/-0.3  L1 -1.7/1.5  Y1 -2.4/0.9  D3 -1.5/1.0
x1.2: UP -1.7/-0.4  U4 -1.7/-0.5  U2 -1.9/0.9  L1 -1.5/-1.5  Y1 -1.8/-0.9  D3 -1.1/-1.3
x1.4: UP -1.5/0.4  U4 -1.4/-0.8  U2 -1.2/-0.6  L1 -0.8/-1.1  Y1 0.3/-1.4  D3 -0.1/-0.5
x1.6: UP -1.3/1.6  U4 -1.0/1.8  U2 -0.1/-0.5  L1 0.4/-0.3  Y1 3.8/2.1  D3 1.2/-0.4

== Calibration (parts_experiment.json, 200 copies per part, 8.4 s) ==
  3.8        0/33                 0/8                           0/110                  0/18                            
    0/110                     0/108             0/24          0/7                   0/11                        0/11   
      0%        26%   74%
  k=3.8: no errors
  blind spots (no k separates them): none
```

</details>

### 🤖 Claude

Y1 at ×1.4 gives drops of 0.3 (ZNCC) and −1.4 (core), well below k = 3.8, so it reads PRESENT and needs no xfail. Updating the docs now.

**🔧 PowerShell** — Show doc tails and roadmap CP3 lines

```
cd "c:\Studies\Projects\pcb-inspector"; Get-Content AI_COLLAB.md | Select-Object -Last 40; "-----"; Get-Content DECISIONS.md | Select-Object -Last 15; "-----"; Select-String -Path ROADMAP.md -Pattern "CP3|2\.5|spread" | ForEach-Object { "$($_.LineNumber): $($_.Line.Substring(0, [Math]::Min(300, $_.Line.Length)))" }
```

<details><summary>result</summary>

```
|---|---|---|
| 32 | 2.0 ms | 14.2 ms |
| 48 | 2.8 ms | 14.3 ms |
| 64 | 4.2 ms | 14.7 ms |
| 96 | 7.2 ms | 19.1 ms |
| full-res | 21.6 ms | 202 ms |
| 96, grayscale (re-measured in step 2.4, `tools/score_dump.py --timing`) | 3.7 ms | 15.3 ms |


## CHAT EXCERPT 7:
AI: At 48 px, UP, the large chip with many pins, scores 0.57 with nothing missing. Its pin spacing is close to one shrunk pixel, so a fractional-pixel shift changes how the pins blur together.
Me: how much time does it takes for ZNCC to process each target short side
AI: Going from 48 to 64 or 96 costs only a few milliseconds. On the dev images 96 takes about 2.5Ã— as long as 48, but that's still only 7 ms.
Me: 96 works as 19 ms is not much, and it saves the most details for more accurate ZNCC scores.


## DECISION 8:
AI suggested: keep the colour histogram, and fix the big chip UP (present 0.813 vs missing 0.766 on ZNCC) by giving colour-distinct parts a fixed strict ZNCC cut-off of 0.90 and letting the histogram clear the present ones.
I decided: "pins locate, centre decides": keep the whole-box ZNCC search only to find the part, then compare the box's centre with the ring of board around it in the same photo, and flag MISSING if either ZNCC or that centre-vs-ring check drops too far. The colour histogram is dropped.
Why: UP's missing version still had all its pins, and the pins carried 92% of the ZNCC score, so ZNCC alone could not tell it apart. The histogram could only clear false alarms, but the real failure was misses on large ICs. The centre-vs-ring check compares colour within one photo, so lighting cancels out, and it can flag a missing part.
Evidence: Chat excerpt 8, and the numbers below (test_board_1).

UP, centre-vs-ring difference as a fraction of the reference's:

| photo | UP | ratio |
... (36 more lines)
```

</details>

**🔧 PowerShell** — Print real calibration.json settings and UP entry

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -c "import sys,json; sys.path.insert(0,'.'); from pathlib import Path; from cv.io import load_image; from cv.regions import load_parts; from cv.calibrate import calibrate, to_dict; B=Path('data/dev/test_board_1'); p=load_parts(B/'parts.json'); d=to_dict(calibrate(load_image(B/'reference.webp').image, p)); print(json.dumps(d['settings'])); print(json.dumps(d['parts']['UP']))"
```

<details><summary>result</summary>

```
{"pipeline": "scaled-crop", "spread": "std", "n_jitter": 200, "seed": 0, "spread_floor": 0.01, "core_frac": 0.6, "ring_width_frac": 0.25, "ring_exclude_frac": 0.003, "target_short_side": 96, "search_tolerance_frac": 0.015, "jitter": {"shift_frac": 0.4, "rot_deg": 0.5, "brightness": 0.15, "tint": 0.05, "blur_max": 1.0, "noise": 2.0}}
{"zncc": {"median": 0.9255488216876984, "min": 0.8144848942756653, "spread": 0.04303736294858711}, "core": {"median": 0.9163958145946903, "min": 0.8916162431463536, "spread": 0.007424253721421617}, "ring_kept": 0.9581005586592178, "too_small": false, "reliable": true, "warnings": []}
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

### 🤖 Claude

Now ROADMAP, DECISIONS and AI_COLLAB.

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
18	- **Feature-based alignment** — match keypoints between test and reference → fit a homography → refine with ECC; falls back to resize-only if the fit looks wrong.
19	- **Core-vs-ring** — at the ZNCC match position, compare the colours of the box's core (middle 60%) with the ring of board just outside the box, in the same photo (other annotated boxes cut out of the ring). A present part's core differs from the board; a missing part's footprint looks like board, so the difference collapses. "Pins locate, centre decides."
20	- **Normalized-drop fusion** — per part, each check (ZNCC, core-vs-ring) has a "present" median and spread from calibration jitter. `drop = (median − score) / max(median − min, floor)`. MISSING if either check's drop > k, else PRESENT. No decider: either check can flag a part. *(Replaced ZNCC-first fusion with an HSV histogram that could only clear a part, DECISIONS #8.)*
21
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
63	  - *Experiment before 2.5 (normalized drop, `tools/normalized_drop.py`, `results/normalized_drop*/`): ZNCC + core-vs-ring, drop normalised by each part's jitter spread, MISSING if either drop > k. Test sets add 5 passives (`parts_experiment.json`) and two colour-matched missing sets (`tools/make_colour_matched.py`: flat body colour; flat colour + silver pads). Run 1 (20 copies, no ring fix): no single k worked (U4's ring reached into Y1's box, present U4 drop 4.52; pads cases need k < 2.7). Run v2 (50 copies, other boxes cut out of rings, spread median−min): zero errors on all 440 rows for k 2.0–2.6 (zero-error range 1.12–2.78); 1 miss (U4 with pads) at k 2.8–3.0; no blind spots.*
64	- [x] **2.5 `cv/calibrate.py`** — 50 jittered variants per padded crop; per part and check (ZNCC, core-vs-ring with other boxes cut out of the ring): median + spread (median − min, spread floor in config); `reliable` flag (definition in the 2.5 plan; no inpainted fake-missing); too-small (<16 px) flag; writes `calibration.json`.
65	- ⛔ **CP3:** review per-part medians/spreads on board #1; choose k (one value for all parts); set jitter ranges and spread floor.
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\DECISIONS.md has been updated successfully.
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
14	| 9 | CP3: spread = standard deviation of 200 jittered copies; k = 3.8; calibration scales the padded crop first | Over 8 calibration seeds std was the most repeatable spread (CV of a part's spread 0.02-0.08 at 200 copies); zero errors on board #1 for every seed with k 3.01-4.92, 3.8 sits inside with room both sides; scaling first: 55 s -> ~4 s per 50 copies at 12 MP with equivalent scores | median - min (rests on one extreme copy, CV up to 0.14, k range moved per seed), 1.4826*MAD, median - p10; 50 copies (spreads vary twice as much) |
15	| 8 | Drop the colour histogram; the core-vs-ring check replaces it | The histogram could only clear ZNCC false alarms, but the real failure was misses on large ICs; core-vs-ring compares colour within the same photo and can flag a missing part; zero errors on board #1 without the histogram | Histogram as a third signal, histogram as clear-only backup |
16
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\DECISIONS.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

<details><summary>result</summary>

```
118	| photo | UP | ratio |
119	|---|---|---|
120	| complete_01 / 02 / 03 | present | 1.00 / 1.00 / 1.00 |
121	| missing_UP_Y1_D3_lighting | missing | 0.33 |
122	| tp_01_UP / tp_11 | missing | 0.35 / 0.34 |
123	
124	Normalized-drop rule (ZNCC + centre-vs-ring, 50 jitter copies, other boxes cut out of the ring), 11 parts incl. 5 passives, 387 present and 53 missing checks incl. colour-matched fakes: zero wrong verdicts for k from 2.0 to 2.6.
125	
126	
127	## CHAT EXCERPT 8:
128	AI: Fixed 0.90 ZNCC cut-off for colour-distinct parts, with the learned cut-off for the others. This is the only option that gets board #1 fully right, but it relies on the histogram.
129	Me: why is UP's missing part scoring so high?
130	AI: The Gemini-generated "missing UP" removed only the chip's body; all its pins are still there. 92% of the template's structure is in the pin rows.
131	Me: Pins locate, centre decides. Keep the whole-box ZNCC search to find the match position. Then, at that position, compare how much the centre differs from the ring of board around the box, against the same comparison in the reference. Flag MISSING if the whole-box ZNCC fails, or if that centre-vs-ring difference has collapsed.
132	
133	
134
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully.
```

</details>

### 🤖 Claude

Docs are updated. Running the tests once more, then committing on `experiments`.

**🔧 PowerShell** — Final test run and status before commit

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2; git status --short
```

<details><summary>result</summary>

```
..........................                                               [100%]
98 passed in 16.96s
 M AI_COLLAB.md
 M ARCHITECTURE.md
 M CLAUDE.md
 M cv/calibrate.py
 M cv/config.py
 M cv/regions.py
 M cv/score.py
 M tests/test_calibrate.py
 M tests/test_score.py
 M tools/calib_dump.py
?? results/spread_experiment/
?? tools/spread_experiment.py
```

</details>

**🔧 PowerShell** — Commit scaled-crop pipeline and CP3 decisions on experiments

```
cd "c:\Studies\Projects\pcb-inspector"; git add AI_COLLAB.md ARCHITECTURE.md CLAUDE.md cv tests tools results/spread_experiment; git commit -q -m @'
step 2.5 + CP3: scaled-crop calibration, spread = std, 200 copies, k = 3.8

- Calibration and inspection share one scaled-crop path: padded crop scaled
  by s once, ZNCC and core-vs-ring on the small crop, ring map per part.
  Jitter converted to scaled px (shift, blur, noise x s; float32 noise).
  55 s -> 4.2 s for 11 parts x 50 copies at 4000 px; equivalent scores.
- tools/spread_experiment.py + results/spread_experiment: 4 spreads x 8 seeds.
- CP3: spread = std (ddof=1), N_JITTER = 200, DROP_K = 3.8.
- Tests: Y1 at 1.4x exposure judged by verdict (PRESENT), ring map,
  score_part == score_crop, per-part seed.

Co-Authored-By: Claude Opus 5.5 <[email redacted]>
'@; git log --oneline -3
```

<details><summary>result</summary>

```
warning: in the working copy of 'ARCHITECTURE.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/calibrate.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/config.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/regions.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/score.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_calibrate.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_score.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/calib_dump.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/spread_experiment.py', LF will be replaced by CRLF the next time Git touches it
df09746 step 2.5 + CP3: scaled-crop calibration, spread = std, 200 copies, k = 3.8
5257f7d step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py
634fa0a step 2.5 prep: drop histogram for core-vs-ring (DECISIONS #8), normalized-drop experiment
```

</details>

### 🤖 Claude

Calibration now uses your choices (standard deviation as the spread, 200 copies, k = 3.8), and it's committed on `experiments` as `df09746`. All 98 tests pass. One correction first: the per-part seed does not use the reference image hash.

## The seed
Production uses `part_seed(name, seed) = crc32(part name) XOR seed`, with seed 0. It's in [cv/calibrate.py](cv/calibrate.py), and there is no image hash in it.
- **The same board still always calibrates the same way.** The same reference and parts give the same numbers, and adding or reordering parts doesn't change the others. Existing tests check both, and a new test pins the per-part seed.
- **An image hash wouldn't add anything.** It would only give different reference photos different random draws. I didn't add it, and CLAUDE.md now says "deterministic per-part seed" without mentioning a hash. If you want one, it's a small change, but k = 3.8 was chosen with the current seeding.

## The exposure test
I replaced the histogram-limit case with a verdict test: Y1 at 1.4× brightness must read PRESENT.
- **It passes easily:** Y1's drops are 0.3 for ZNCC and −1.4 for core-vs-ring, against k = 3.8. No xfail or README entry was needed.
- **Your other two exposure cases (0.8× and 1.2×) still pass** with the old histogram limit.

I also checked how far brightness changes go before something breaks. These aren't in the tests:
- At **0.6×** (40% darker), L1's core-vs-ring drop is 4.3, so it would be a false alarm.
- At **1.6×**, Y1's ZNCC drop is 3.8, exactly at k.

Both are outside the ±15% brightness the jitter covers. They could go on the README's known-limitations list if you want them recorded.

## Other changes in the commit
- **Config:** `N_JITTER = 200`, `DROP_K = 3.8`, and the spread is the sample standard deviation. Calibration settings now record `"spread": "std"` and `"pipeline": "scaled-crop"`, so older calibrations are rejected as out of date.
- **Board #1 check:** `calib_dump` with the final settings gives no errors and no blind spots at k = 3.8.
- **New tests:**
  - the ring map cuts out neighbouring parts;
  - `score_part` gives exactly what `score_crop` gives on the scaled crop;
  - the per-part seed is deterministic.
- **Docs:**
  - ARCHITECTURE.md: the `pipeline` and `spread` fields, plus a real UP example.
  - CLAUDE.md: locked decisions 4 and 5.
  - ROADMAP: 2.5 and CP3 ticked.
  - DECISIONS.md #9 (gitignored, so not in the commit).
  - AI_COLLAB.md: Decision 9 and Chat excerpt 9.

## Calibration time
200 copies take about 8 s per board at dev size and about 16 s at 12 MP. That's above the 5 s target, which was set for 50 copies; you picked 200 knowing this. It runs once, when you save the part boxes.

## Next
- **Merging:** `main` is still at the in-progress 2.5 commit. Should I fast-forward `main` to `experiments` and push both?
- **Then step 2.6** (`cv/inspect.py`), plan first.

---

## 🧑 User

just re-run everything once and check if the implementation gives the right verdict on every part

**🔧 PowerShell** — Re-run tests and calibration/verdict dump on both part sets

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2; foreach ($p in "parts.json","parts_experiment.json") { "===== $p ====="; .\.venv\Scripts\python.exe tools\calib_dump.py data\dev\test_board_1 --parts $p --k 3.8 --csv "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\verdicts_$p.csv" }
```

<details><summary>result</summary>

```
..........................                                               [100%]
98 passed in 17.64s
===== parts.json =====
== Calibration (parts.json, 200 copies per part, 6.6 s) ==
   spread = std of the copies; '*' = below SPREAD_FLOOR 0.01, floor used

  part  zncc med  zncc spread  core med  core spread  ring kept  too small  reliable  warnings
  ----  --------  -----------  --------  -----------  ---------  ---------  --------  --------
  UP        0.93        0.043      0.92       0.007*        96%                  yes          
  U4        0.95        0.026      0.93       0.007*        93%                  yes          
  U2        0.97        0.012      0.80       0.005*       100%                  yes          
  L1        0.98        0.013      0.93        0.011       100%                  yes          
  Y1        0.97        0.013      0.98        0.011        97%                  yes          
  D3        0.98       0.005*      0.97        0.019       100%                  yes          

== Separation per part (40 photos, 197 present / 43 missing rows) ==
   worst present = largest drop on a present row (k must be above it);
   'w/o nbr' = without rows where a missing neighbour overlaps the part's window or ring;
   other columns = smallest drop in that missing set (k must be below it)

  [max]
  part  worst present  w/o nbr  min transplant  min gemini  min flat_same_colour  min same_colour_with_pads
  ----  -------------  -------  --------------  ----------  --------------------  -------------------------
  UP             2.63     2.63           55.35       59.76                 13.38                       5.78
  U4             2.98     2.98           26.69           -                 22.42                       7.17
... (115 more lines)
```

</details>

### 🤖 Claude

Every part in every test photo gets the right verdict at k = 3.8, and all 98 tests pass. This covers both the 6-part board file and the 11-part experiment file, with calibration and scoring run fresh from the committed code.

| Part set | Photos | Present checks wrong | Missing checks wrong |
|---|---|---|---|
| `parts.json` (6 parts) | 40 | 0 of 197 | 0 of 43 |
| `parts_experiment.json` (11 parts) | 40 | 0 of 387 | 0 of 53 |

Margins at k = 3.8:
- **Closest present part:** U4 in `tp_07_U2_D3`, with a drop of 2.98 (it must stay at or below k).
- **Closest missing part:** UP in `cm_same_colour_with_pads_UP`, the missing UP with its pads still there, with a drop of 5.78 (it must stay above k).
- **Spare room:** that leaves about 0.8 below k and 2.0 above it. Real missing parts (transplants and Gemini edits) all have drops of 26 or more.

**Calibration:** all 11 parts are marked reliable and none is too small. A few spreads use the 0.01 floor: the core-vs-ring check of UP, U4 and U2, and D3's pattern-match check.

**Which check flagged the missing parts:** both checks together for 74%, pattern match only for 26%, and core-vs-ring alone for none.

**These verdicts come from `tools/calib_dump.py`.** There's no `cv/inspect.py` yet (step 2.6), so the dump applies the same rule using the production `calibrate`, `score_part` and `drop`. Step 2.6 will put that rule in `cv/inspect.py`.

Nothing changed in the repo during this run. Should I fast-forward `main` to `experiments` and push, then plan step 2.6?

---

## 🧑 User

merge to main and then push. plan 2.6 after

**🔧 PowerShell** — Fast-forward main to experiments and push

```
cd "c:\Studies\Projects\pcb-inspector"; git switch main; git merge --ff-only experiments; git push origin main; git log --oneline -3; git status --short
```

<details><summary>result</summary>

```
Switched to branch 'main'
Your branch is ahead of 'origin/main' by 1 commit.
  (use "git push" to publish your local commits)
Updating 5257f7d..df09746
Fast-forward
 AI_COLLAB.md                               |  23 ++++
 ARCHITECTURE.md                            |  17 +--
 CLAUDE.md                                  |   4 +-
 cv/calibrate.py                            | 112 ++++++++--------
 cv/config.py                               |  28 +++-
 cv/regions.py                              |  93 +++++++++----
 cv/score.py                                | 105 ++++++++++++---
 results/spread_experiment/part_spreads.csv | 177 +++++++++++++++++++++++++
 results/spread_experiment/ranges.csv       |  65 ++++++++++
 results/spread_experiment/summary.md       | 184 ++++++++++++++++++++++++++
 tests/test_calibrate.py                    |  59 ++++++++-
 tests/test_score.py                        |   9 +-
 tools/calib_dump.py                        |   4 +-
 tools/spread_experiment.py                 | 202 +++++++++++++++++++++++++++++
 14 files changed, 963 insertions(+), 119 deletions(-)
 create mode 100644 results/spread_experiment/part_spreads.csv
 create mode 100644 results/spread_experiment/ranges.csv
 create mode 100644 results/spread_experiment/summary.md
 create mode 100644 tools/spread_experiment.py
To https://github.com/Anujamk/Task_B_PCB-inspector.git
... (4 more lines)
```

</details>

### 🤖 Claude

Merged and pushed (`main` = `df09746`). Now reading the roadmap and alignment code for the 2.6 plan.

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
55	  - *U4 recall rests on a single case (`tp_12_U4`, source `transplant`, diff 91.0); every other part has 5+ missing cases. Treat U4's numbers as thin evidence.*
56	  - *`complete_01/02/03` change 20–43 everywhere (global camera/lighting shift, no parts missing). They are the false-alarm test: present parts must stay PRESENT on all three.*
57	  - *From step 2.3 (target scale): worst ZNCC of a **present** part after a pure shift of the reference (5 shifts up to 18 px), per target short side:*
58	    *32 → UP .85 U4 .79 U2 .86 L1 .78 Y1 .93 D3 .98 · **48 → UP .57** U4 .90 U2 .89 L1 .89 Y1 .92 D3 .99 · 64 → UP .79 U4 .89 U2 .96 L1 .96 Y1 .96 D3 .99 · 96 → UP .91 U4 .90 U2 .94 L1 .93 Y1 .97 D3 1.00.*
59	    *UP at 48 drops to 0.57 with no part missing: likely its pin pitch aliasing at that scale (sampling phase changes with sub-pixel drift).*
60	  - *From step 2.4 (histogram): with HSV saturation >= 40 + absolute brightness bins, present U4 in the lighting photo scored 0.80, above missing U4 (0.74). Switched to colourfulness (max-min of B,G,R) >= 25 + brightness relative to the box median: worst margin of a colour-distinct part went from -0.06 to +0.32 (present max 0.30, missing min 0.47). Exposure changes x0.8-x1.4 now stay <= 0.22. **Not handled: white-balance tints** (+-10% R/B gives 0.22-0.75 on present parts).*
61	  - *Tint fix: per-part colour correction, B,G,R gains = reference ring mean / test ring mean, clamped 0.5-2. +-10% tints now <= 0.04 (was 0.60-0.75). Global mean gains raised present Y1 to 0.31 (uneven light); global median failed (margin -0.26). Dev margins with ring correction: UP .43 U4 .50 L1 .56 Y1 .32 D3 .40 (U2 not distinct .24). Full score_image: 29 ms dev / 166 ms at 12 MP per photo.*
62	  - ***Target scale decided early: 96*** *(AI_COLLAB decision 7). Every present part ≥ 0.90 after shifts; ZNCC ~7 ms (dev) / ~19 ms (12 MP) per photo. CP2 still confirms it on the present-vs-missing numbers; `tools/score_dump.py` re-measures the timing.*
63	  - *Experiment before 2.5 (normalized drop, `tools/normalized_drop.py`, `results/normalized_drop*/`): ZNCC + core-vs-ring, drop normalised by each part's jitter spread, MISSING if either drop > k. Test sets add 5 passives (`parts_experiment.json`) and two colour-matched missing sets (`tools/make_colour_matched.py`: flat body colour; flat colour + silver pads). Run 1 (20 copies, no ring fix): no single k worked (U4's ring reached into Y1's box, present U4 drop 4.52; pads cases need k < 2.7). Run v2 (50 copies, other boxes cut out of rings, spread median−min): zero errors on all 440 rows for k 2.0–2.6 (zero-error range 1.12–2.78); 1 miss (U4 with pads) at k 2.8–3.0; no blind spots.*
64	- [x] **2.5 `cv/calibrate.py`** — 200 jittered variants per padded crop (crop scaled by s first: 55 s → ~4 s per 50 copies at 12 MP); per part and check (ZNCC, core-vs-ring with other boxes cut out of the ring): median + spread (std, floor 0.01); `reliable` flag (definition in the 2.5 plan; no inpainted fake-missing); too-small (<16 px) flag; writes `calibration.json`.
65	- [x] ⛔ **CP3:** spread = std, 200 copies, k = 3.8 (`results/spread_experiment/`: zero errors for all 8 seeds, k 3.01–4.92); jitter ranges and floor 0.01 kept as in v2.
66	- [ ] **2.6 `cv/inspect.py`** — normalized-drop fusion (MISSING if either drop > k; record which check triggered); board-level quality warning (low median ZNCC / matches at window edge); result dataclasses.
67	- [ ] **2.7 `tools/eval.py`** — runs all of `data/dev/`, prints per-part table (scores, drops, k, verdict vs label), precision/recall, timing; saves CSV.
68	- ⛔ **CP4:** go / no-go on the CV approach. Save the table as evidence.
69	
70	## Phase 3 — API (Fri 27 – Sat 28 noon)
71	
72	- [ ] **3.1 Schemas** (Pydantic): Profile, Part, CalibrationReport, InspectResult (overall verdict, alignment/quality status, per-part name/box/verdict/zncc/core-vs-ring/drops/k/trigger).
73	- ⛔ **CP5:** review the JSON contract — the UI is built on it.
74	- [ ] **3.2 Profile storage** — `profiles/<id>/reference.jpg`, `display.jpg`, `parts.json`.
75	- [ ] **3.3 Endpoints** — `POST /profiles`, `GET /profiles`, `GET /profiles/{id}`, `PUT /profiles/{id}/parts` (→ calibration), `POST /profiles/{id}/inspect` (≤3 photos), image routes.
76	- [ ] **3.4 API tests** — pytest + TestClient on dev images; check via `/docs`.
77	- 🎯 **Backend done by Sat noon.**
78	
79	## Phase 4 — Frontend (Sat 28 – Sun 29)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

<details><summary>result</summary>

```
1	"""Bring a test photo into the reference image's pixel grid.
2	
3	Current method: **resize-only alignment**. The test photo is resized to the
4	reference size; nothing is warped. This works because the task assumes the
5	same board shot from the same camera position: what remains is small drift
6	(a few pixels of shift or a fraction of a degree of rotation), and that is
7	absorbed later by searching a small window around each part (cv/score.py)
8	instead of by a global transform.
9	
10	Why not a global warp right away: feature-based alignment (keypoints ->
11	homography -> ECC) can fail badly on repetitive PCB patterns and costs time.
12	It is planned for Phase 5 behind this same interface; it will return a full
13	homography in ``AlignInfo.matrix`` and nothing downstream has to change.
14	"""
15	
16	from __future__ import annotations
17	
18	from dataclasses import dataclass, field
19	
20	import cv2
21	import numpy as np
22	
23	from cv import config
24	
25	STATUS_OK = "ok"
... (63 more lines)
```

</details>

### 🤖 Claude

`main` is now at `df09746` and pushed to origin; the `experiments` branch points to the same commit.

# Plan: step 2.6, `cv/inspect.py`

## Files
- **New `cv/inspect.py`:** pure Python, no FastAPI.
- **New `tests/test_inspect.py`.**
- **A few new numbers in `cv/config.py`** for the photo-quality warning.

No API, folder or dependency changes.

## Result types
- **`PartResult`**, one per part:
  - name and verdict (`PRESENT` or `MISSING`);
  - the annotated box, and the box where the match was found (both in full-resolution pixels);
  - ZNCC and core-vs-ring scores, both drops, and k;
  - `trigger`: which check flagged it (`zncc`, `core`, `both`, or none);
  - `at_edge`, `reliable`, and the calibration warnings.
- **`PhotoResult`**, one per photo:
  - overall verdict: `OK`, `MISSING`, or `NOT_INSPECTED` (when alignment fails, which only happens after Phase 5);
  - the list of missing names;
  - alignment info (method, status, message);
  - photo quality: status plus plain-language messages;
  - the part results and the time taken in ms.

These fields cover what the API contract lists for inspect.

## Functions
- **`Inspector(reference, parts, calibration, k=config.DROP_K)`:** prepares the part models once.
  - Raises `CalibrationError` if the calibration is out of date (`is_current` fails) or a part has no calibration entry.
- **`Inspector.inspect(photo) -> PhotoResult`:** align → `score_part` for each part → drops → verdict, using MISSING if either drop > k.
- **`inspect_photos(...)`:** a thin loop over several photos. The 3-photo limit belongs in the API layer, as the contract describes.

## Photo-quality warning
The photo-level warning that ROADMAP 2.6 calls a "board-level quality warning". Verdicts are still shown; the warning tells you not to trust them blindly. It is raised when any of these hold:
1. Alignment returned a warning, for example a photo of a different shape that had to be stretched.
2. Several parts matched at the edge of their search window, which suggests the camera moved more than the tolerance. Proposed rule: 2 or more parts, or at least 30% of them.
3. The median ZNCC across parts is low, which suggests the wrong board or a very bad photo. I'll measure per-photo medians on the dev set and propose a threshold from the numbers. No threshold until you've seen them.

I'll also record whether "more than half the parts MISSING" happens in the dev data, as a possible fourth sign.

## Tests
- `complete_*` photos give `OK`. Each transplant and Gemini photo gives MISSING for exactly its labelled parts, with the trigger recorded.
- The quality warning fires on a synthetic shift past the tolerance and on an aspect-ratio mismatch, and stays quiet on the dev photos.
- An out-of-date or incomplete calibration raises an error.
- The `reliable` flag and warnings are passed through to the result.

## Questions
1. **Unreliable or too-small parts.** Should they get a verdict as usual, flagged "unreliable" in the result (my suggestion: you still see something, with a caveat)? Or should they get a third verdict, `UNCHECKED`, and be left out of the overall OK/MISSING?
2. **Out-of-date calibration.** Should `Inspector` raise an error so the API can recalibrate automatically before inspecting (my suggestion; it takes about 8–16 s)? Or should it raise and make the user re-save the parts?
3. **Box shown for a MISSING part.** For a missing part, the match position is meaningless. I'd send both boxes and have the UI draw the annotated box for MISSING parts and the matched box for PRESENT ones. OK?

---

## 🧑 User

<pasted_content id="480c">
A missed part is the expensive error, so never discard a MISSING. And don't show a plain green OK that hides an unreliable check. The brief's green OK is still there. This is also rare in practice: the warning appears at annotation time, so the user can redraw the box first, and all 11 parts on board #1 were reliable.

2. Calibration out of date

Agree with automatic recalibration, with two additions:

Tell the user: show "Board recalibrated (settings changed)" and save the new calibration, so it only happens once.
Start it when the board profile is loaded, in the background, not only when Inspect is pressed. Inspect then waits only if recalibration is still running, and shows progress.

Forcing the user to re-save their parts is a bad experience, especially if it happens in front of the judges.

3. Boxes for missing parts

Agree: draw the annotated box for MISSING parts and the matched box for PRESENT ones, and have the API send both, plus the offset.

One thing to get right now: the "annotated box" has to be drawn in test-photo coordinates, i.e. the reference box passed through the alignment transform. Today that's only the resize, but once global alignment (homography) is added it'll be a real warp. Send expected_box already transformed into the test photo, so the UI never has to know about alignment.
</pasted_content id="480c">

let me know if you agree

### 🤖 Claude

Yes, I agree with all three. Here is how each would work, plus three details to settle before I start.

**1. Unreliable parts.** Every part gets a normal verdict, and a MISSING always counts, whether or not the part is reliable.
- **Overall result:**
  - `MISSING` if any part is missing.
  - `OK` if all parts are present, with a list of caveats.
- **Caveats:** each unreliable part with its reason (for example, "R4: body looks like the board, colour check is weak"), and any photo-quality warning.
- **Colour:** plain green only when there are no caveats. Otherwise the UI shows an amber "OK, with notes".

**2. Automatic recalibration.**
- **The background job and progress display are Phase 3 work.** In 2.6, `Inspector` raises a dedicated `StaleCalibrationError` with the reason ("settings changed"), so the API can tell it apart from a broken file.
- **I'd add one thing to `cv/` now:** an optional `progress(done, total)` callback in `calibrate()`, called once per part. It changes no results, and it lets Phase 3 show "recalibrating 4/11" without touching the CV code.

**3. Boxes in test-photo coordinates.**
- `cv/inspect.py` maps both boxes from reference pixels into the test photo using the inverse of `AlignInfo.matrix`. Today that is only the resize; after Phase 5 it will be the homography. Neither the API nor the UI needs to know about alignment.
- The offset is the matched box's centre minus the expected box's centre, in test-photo pixels.

**Details to settle:**
1. **Box shape (affects the contract at CP5).** Once a homography exists, a rectangle maps to a four-sided shape that is no longer an axis-aligned rectangle. I'd send each box as **4 corner points** (`expected_quad`, `matched_quad`), which Konva draws directly. For a resize they are simply rectangle corners. If the format has to change later instead, the UI changes with it.
2. **Full-resolution coordinates.** All coordinates are full-resolution test-photo pixels. If the UI shows a smaller copy of the photo, the UI scales them for display, the same way annotation boxes already work.
3. **Recalibration status needs a field in the API.** The contract has no place for "recalibrating, 4/11" or "Board recalibrated (settings changed)". I'd add a `calibration` status to `GET /profiles/{id}` and a note to the inspect result. That changes the API contract, so I'm flagging it now for your approval at CP5, not adding it on my own.

If these are OK, I'll implement 2.6: `cv/inspect.py`, the progress callback, `tests/test_inspect.py`, and the photo-quality thresholds. I'll stop to show you the dev-set ZNCC medians before fixing the low-ZNCC threshold.

---

## 🧑 User

answer in short. have you used homography till now and do we need it?

### 🤖 Claude

No. The app only does resize-only alignment so far. The `AlignInfo.matrix` is just the resize scaling, and the homography is planned for Phase 5 (locked decision 2).

We don't need it for now:
- **The task promises the same board from the same camera position,** so photos differ only by small drift.
- **Each part's search window covers that drift:** ±1.5% of the long side, about 60 px at 12 MP.
- **Board #1 is fully correct without it:** every verdict at k = 3.8 is right, including the shifted, rotated and relit photos.

It would only matter for real photos with more movement than the window covers: a handheld phone, a larger tilt or rotation, or a perspective change. The "matches at window edge" warning planned for 2.6 is how we'd notice that. I'd decide in Phase 5 based on board #2 or real photos, not before.

That's also why I suggested sending boxes as 4 corner points: if a homography is added later, the API and UI don't need to change.

---

## 🧑 User

does your suggestion change anything right now? answer in short

### 🤖 Claude

No. With resize-only alignment, the 4 corner points are just the rectangle's corners scaled to the photo, so verdicts, scores and what you see on screen are all the same.

The only differences are on paper:
- **The API sends 4 points instead of `[x, y, w, h]`.** The UI draws a 4-point shape instead of a rectangle; that's one Konva call either way.
- **It protects against a format change later.** If a homography is added in Phase 5, the API format and the UI don't have to change.

If you'd rather keep `[x, y, w, h]` for now, that works too. We'd only change it if Phase 5 actually adds a homography.

---

## 🧑 User

what is more useful for our method [x, y, w, h] or 4 points?

### 🤖 Claude

Use `[x, y, w, h]`.

- **It's the same format everywhere else:** `parts.json`, calibration, scoring and the annotation UI all use `[x, y, w, h]`. The results would match and need no conversion.
- **It's exactly right for our alignment.** Resize-only alignment keeps boxes as upright rectangles, so 4 points would carry nothing extra.
- **A homography may never come.** All of board #1 works without it, so 4 points would be preparing for something we may not need.
- **If it does come, the change is small.** Tilts and rotations are small for the same camera position, so the upright box around the 4 corners is a good approximation. We'd switch to 4 points only if real photos showed a clear warp.

I'll send `expected_box` and `matched_box` as `[x, y, w, h]` in test-photo pixels, plus the offset.

---

## 🧑 User

ok, implement 2.6 with [x, y, w, h]

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\calibrate.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\calibrate.py has been updated successfully.
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\cv\inspect.py (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now `tests/test_inspect.py`.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 PowerShell** — Run the new inspect tests

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q tests\test_inspect.py 2>&1 | Select-Object -Last 30
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_inspect.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
.............................                                            [100%]
29 passed in 9.46s
```

</details>

### 🤖 Claude

29 of 29 inspect tests pass. Now measuring per-photo median ZNCC and edge matches across the dev set, for the threshold you'll choose.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_numbers.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_numbers.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Measure per-photo median ZNCC and edge matches

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_numbers.py"
```

<details><summary>result</summary>

```
photo                                            labelled missing median zncc min zncc at edge MISSING
complete_01.webp                                                0        0.95     0.87    0/11    0/11
missing_L1_U2.webp                                              2        0.98     0.42    0/11    2/11
missing_Y1_D3.webp                                              2        0.99     0.40    0/11    2/11
missing_UP_Y1_D3_lighting_changes.webp                          3        0.98     0.46    0/11    3/11
tp_01_UP.webp                                                   1        0.97     0.61    0/11    1/11
tp_02_U2.webp                                                   1        0.97     0.71    0/11    1/11
tp_03_L1.webp                                                   1        0.96     0.41    0/11    1/11
tp_04_Y1.webp                                                   1        0.96     0.39    0/11    1/11
tp_05_D3.webp                                                   1        0.95     0.75    0/11    1/11
tp_06_UP_L1.webp                                                2        0.96     0.41    0/11    2/11
tp_07_U2_D3.webp                                                2        0.95     0.71    0/11    2/11
tp_08_L1_Y1.webp                                                2        0.98     0.39    0/11    2/11
tp_09_UP_U2_D3.webp                                             3        0.96     0.66    0/11    3/11
tp_10_L1_U2_Y1_D3.webp                                          4        0.96     0.39    0/11    4/11
tp_11_UP_U2_L1_Y1_D3.webp                                       5        0.92     0.39    0/11    5/11
complete_02.webp                                                0        0.96     0.86    0/11    0/11
complete_03.webp                                                0        0.97     0.87    0/11    0/11
tp_12_U4.webp                                                   1        0.96     0.61    0/11    1/11
cm_flat_same_colour_UP.png                                      1        0.97     0.35    1/11    1/11
cm_flat_same_colour_U4.png                                      1        0.97     0.37    1/11    1/11
cm_flat_same_colour_U2.png                                      1        0.95     0.19    1/11    1/11
cm_flat_same_colour_L1.png                                      1        0.95     0.23    0/11    1/11
cm_flat_same_colour_Y1.png                                      1        0.98     0.42    1/11    1/11
cm_flat_same_colour_D3.png                                      1        0.97     0.31    1/11    1/11
... (22 more lines)
```

</details>

**🔧 PowerShell** — Run full test suite

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2
```

<details><summary>result</summary>

```
.......................................................                  [100%]
127 passed in 31.73s
```

</details>

### 🤖 Claude

Step 2.6 is implemented and all 127 tests pass. I've stopped before setting the last quality threshold, as planned, because the dev-set numbers turned up two false-alarm cases you should see first.

## What's done
- **[cv/inspect.py](cv/inspect.py):**
  - `Inspector` prepares the part models once.
  - `inspect(photo)` returns a `PhotoResult`:
    - verdict `OK`, `MISSING` or `NOT_INSPECTED`;
    - the missing parts and `caveats`;
    - the alignment info, the photo-quality status, the per-part results, and the time taken.
  - Each `PartResult` has:
    - the verdict;
    - `expected_box` and `matched_box` as `[x, y, w, h]` in test-photo pixels, plus `offset`;
    - both scores, both drops, k, `trigger` and `at_edge`;
    - `reliable` and the calibration warnings.
  - A MISSING always counts, even for unreliable parts. Unreliable parts and quality warnings go into `caveats`, so an `OK` with caveats is never a plain green OK.
- **[cv/calibrate.py](cv/calibrate.py):**
  - `StaleCalibrationError`, raised as "Board recalibrated (settings changed)" or "(parts changed)";
  - a `progress(done, total)` callback for the API's recalibration progress.
- **[cv/config.py](cv/config.py):** `QUALITY_EDGE_MIN_PARTS = 2`, `QUALITY_EDGE_MIN_FRAC = 0.3`, `QUALITY_MEDIAN_ZNCC_MIN = None` (off until you choose a value).
- **[tests/test_inspect.py](tests/test_inspect.py), 29 tests:**
  - every labelled dev photo gets exactly its labelled missing parts;
  - boxes are in the photo's own pixels (checked with a half-size photo);
  - the offset follows a known drift;
  - the edge warning and the stretched-photo warning fire;
  - out-of-date settings or changed parts raise `StaleCalibrationError`;
  - an unreliable part appears as a caveat, and a missing unreliable part still counts;
  - progress is reported per part.

## Photo quality on the dev set, 11 parts
"SYN" rows are synthetic bad photos I made to test the warning.

| photos | median ZNCC | parts at window edge | parts called MISSING |
|---|---|---|---|
| 40 dev photos (all correct verdicts) | 0.92–0.99 | at most 1 of 11 | as labelled |
| SYN flipped board (stand-in for a wrong board) | 0.18 | 5 | 11 |
| SYN shift 35 px (beyond the 19 px tolerance) | 0.33 | 4 | 10 |
| SYN blur σ 6 | 0.68 | 0 | 11 |
| SYN rotation 3° | 0.82 | 2 | 10 |
| SYN blur σ 3 | 0.86 | 0 | 7 |
| **SYN 60% darker (×0.4)** | **1.00** | 0 | **10** |

- **The edge rule (2 or more parts, or 30% of them)** never fires on dev photos. It does fire on the shift, the flip and the 3° rotation.
- **Median-ZNCC threshold, your call.** Dev photos never go below 0.92.

  | threshold | warns on |
  |---|---|
  | 0.85 | flip, shift, blur σ 6, 3° rotation (misses blur σ 3) |
  | 0.90 | also blur σ 3, but only 0.02 below the lowest dev photo |

- **Gap 1: a very dark photo gives 10 false alarms and no warning.** ZNCC ignores brightness, so it stays at 1.00, while core-vs-ring collapses: 60% darker is far outside the ±15% the jitter covers.
- **Gap 2: blur σ 3 gives 7 false alarms.** It only gets a warning at a 0.90 threshold.

## Options for these gaps
1. **Brightness check:** warn when the photo's median brightness differs from the reference by more than X%. This is cheap and targets gap 1 directly.
2. **"Most parts flagged" warning:** warn when more than half the parts come out MISSING. It catches both gaps. But with the 6-part `parts.json`, the real photo `tp_11` (5 of 6 parts actually missing) would also get the warning. The verdict would still be correct; it would just carry an extra note.
3. **Leave both as known limitations** in the README.

## Decisions for you
1. The `QUALITY_MEDIAN_ZNCC_MIN` value: 0.85, 0.90, or off.
2. Which of options 1–3, if any (they can be combined).

Nothing is committed yet. Once you decide, I'll set the values, add tests for them, and suggest the commit message `step 2.6: cv/inspect.py normalized-drop verdicts, test-photo boxes, photo-quality warning`.

---

## 🧑 User

Step 2.6 follow-up: replace the median-ZNCC quality check. Read DECISIONS.md first. Plan and scratch pad test it first, wait for my OK.

1. REMOVE median-ZNCC as a quality check: delete QUALITY_MEDIAN_ZNCC_MIN and its code/tests. Per-part ZNCC verdicts are unchanged.

2. EDGE RULE (the only HARD rule → verdict NOT_INSPECTED):
   fire only if edge_count >= max(QUALITY_EDGE_MIN_PARTS=2, ceil(QUALITY_EDGE_MIN_FRAC=0.3 * n_parts)).
   (Both conditions must hold. Currently it's effectively OR.)

3. SOFT checks (keep every per-part verdict, add a caveat to PhotoResult.caveats):
   a. Brightness: median luminance of BOARD pixels (outside all part boxes, each grown a few px) in the test photo (after align/resize) vs the same mask in the reference. Caveat if the ratio is outside [BRIGHTNESS_MIN, BRIGHTNESS_MAX].
   b. Sharpness: variance of the Laplacian on the same board mask, test vs reference, computed at the same resolution (pick a fixed working size, say so). Caveat if the ratio < SHARPNESS_MIN.
   c. Many missing: caveat if more than half the parts are MISSING ("many parts missing: check it's the same board under similar light").
   Caveat text should be plain-English and say what to do (e.g. "Photo is much darker than the reference; results may be unreliable. Retake with similar lighting.").
   Put all limits in cv/config.py.

4. Data for setting the limits: compute brightness ratio and sharpness ratio for all 40 dev photos plus the synthetic bad photos (flip, shift 35 px, rotation 3°, blur σ3, blur σ6, ×0.4 darker). Also add ×0.6, ×1.4, ×1.6 brightness and blur σ1.5. PROPOSE limits with the margin to the nearest good photo, then STOP for my OK before setting them.

5. Few-parts check: rerun the bad-photo table and the 40 dev photos with only 2 and 3 annotated parts (pick, e.g., UP+R1 and UP+D3+R1) and with the 6-part parts.json (incl. tp_11, 5 of 6 missing). Report per case: verdict, edge_count, threshold, caveats. Confirm: no false NOT_INSPECTED on good photos or on tp_11, and what the 3° rotation now returns under the new edge rule.

6. Tests: edge rule AND behaviour (1 missing part of 3 must not trigger), each soft caveat fires on its synthetic case and not on dev photos, verdicts unchanged when a soft caveat fires, tp_11 gets MISSING (not NOT_INSPECTED).

Report a table (photo/case × edge_count, brightness ratio, sharpness ratio, verdict, caveats), then STOP. Suggest the commit message; don't commit until I say so.

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
1	# DECISIONS
2	
3	Every checkpoint decision is logged here.
4	
5	| # | DECISION | WHY | REJECTED |
6	|---|----------|-----|----------|
7	| 1 | Use Python 3.14 (not 3.12) | App runs only on my own laptop, which has 3.14.4; all pinned deps install on it | Python 3.12 (would need an extra install for no benefit) |
8	| 2 | Pin direct dependencies only in `requirements.txt` | Short list I can explain; transitive versions resolved by pip | Full `pip freeze` (noisy, carried scikit-image + non-headless OpenCV) |
9	| 3 | CP2: keep target short side 96 | Every part separates on ZNCC (worst gap UP 0.047); present parts >= 0.81; ZNCC 15 ms per 12 MP photo | 32/48/64 (UP aliasing at 48) |
10	| 4 | CP2: ZNCC in grayscale | Shape is ZNCC's job, colour is the histogram's; ~2-3x faster | Colour ZNCC (double-counts colour) |
11	| 5 | CP2: histogram greyish = colourfulness (max-min B,G,R) < 25, brightness relative to box median | Present U4 under lighting change 0.80 -> 0.30; worst margin -0.06 -> +0.32 | HSV saturation >= 40 with absolute brightness bins; chroma 15 (worse) / 40 (box ~90% grey) |
12	| 6 | CP2: per-part colour correction (B,G,R gains from surrounding ring, clamped 0.5-2) before histogram *(parked in cv/parked/ with #8)* | +-10% tints: present parts 0.60-0.75 -> <= 0.04; dev margins equal or better | Global mean gains (uneven light, Y1 0.31); global median (margin -0.26); no correction |
13	| 7 | CP2: keep histogram in fusion; per-part "unchanged" cut-off set by calibration (step 2.5) *(superseded by #8)* | After fixes, colour-distinct parts: present <= 0.23, missing >= 0.48 | Leaving histogram out of the verdict |
14	| 8 | Drop the colour histogram; the core-vs-ring check replaces it | The histogram could only clear ZNCC false alarms, but the real failure was misses on large ICs; core-vs-ring compares colour within the same photo and can flag a missing part; zero errors on board #1 without the histogram | Histogram as a third signal, histogram as clear-only backup |
15	| 9 | CP3: spread = standard deviation of 200 jittered copies; k = 3.8; calibration scales the padded crop first | Over 8 calibration seeds std was the most repeatable spread (CV of a part's spread 0.02-0.08 at 200 copies); zero errors on board #1 for every seed with k 3.01-4.92, 3.8 sits inside with room both sides; scaling first: 55 s -> ~4 s per 50 copies at 12 MP with equivalent scores | median - min (rests on one extreme copy, CV up to 0.14, k range moved per seed), 1.4826*MAD, median - p10; 50 copies (spreads vary twice as much) |
16
```

</details>

### 🤖 Claude

I've read DECISIONS.md; there's no entry yet for photo quality (it would become #10). Before planning, I'll prototype the new checks in the scratchpad to get the numbers, without changing the repo.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_proto.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_proto.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run the quality-rule prototype on all cases and part sets

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_proto.py" > "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_proto.txt"; Get-Content "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_proto.txt"
```

<details><summary>result</summary>

```
=== 11 parts (parts_experiment.json): 11 parts, edge threshold 4; reference board median 95, Laplacian var 1666 ===
photo                                    truth  edge  bright   sharp missing  verdict
complete_01.webp                             0   0/4    0.88    0.32    0/11  OK
missing_L1_U2.webp                           2   0/4    0.99    0.98    2/11  MISSING
missing_Y1_D3.webp                           2   0/4    0.99    1.01    2/11  MISSING
missing_UP_Y1_D3_lighting_changes.webp       3   0/4    0.93    0.97    3/11  MISSING
tp_01_UP.webp                                1   0/4    0.95    0.37    1/11  MISSING
tp_02_U2.webp                                1   0/4    1.06    0.66    1/11  MISSING
tp_03_L1.webp                                1   0/4    0.92    0.35    1/11  MISSING
tp_04_Y1.webp                                1   0/4    0.87    0.23    1/11  MISSING
tp_05_D3.webp                                1   0/4    1.03    0.29    1/11  MISSING
tp_06_UP_L1.webp                             2   0/4    0.94    0.43    2/11  MISSING
tp_07_U2_D3.webp                             2   0/4    0.81    0.46    2/11  MISSING
tp_08_L1_Y1.webp                             2   0/4    0.94    0.51    2/11  MISSING
tp_09_UP_U2_D3.webp                          3   0/4    0.97    0.50    3/11  MISSING
tp_10_L1_U2_Y1_D3.webp                       4   0/4    0.95    0.51    4/11  MISSING
tp_11_UP_U2_L1_Y1_D3.webp                    5   0/4    1.07    0.34    5/11  MISSING
complete_02.webp                             0   0/4    0.95    0.25    0/11  OK
complete_03.webp                             0   0/4    0.97    0.64    0/11  OK
tp_12_U4.webp                                1   0/4    1.01    0.27    1/11  MISSING
cm_flat_same_colour_UP.png                   1   1/4    0.98    0.25    1/11  MISSING
cm_flat_same_colour_U4.png                   1   1/4    1.11    0.72    1/11  MISSING
cm_flat_same_colour_U2.png                   1   1/4    0.99    0.27    1/11  MISSING
cm_flat_same_colour_L1.png                   1   0/4    0.93    0.19    1/11  MISSING
cm_flat_same_colour_Y1.png                   1   1/4    1.04    0.65    1/11  MISSING
... (186 more lines)
```

</details>

### 🤖 Claude

I've prototyped the new rules in the scratchpad and nothing in the repo has changed. No good photo gets a false NOT_INSPECTED in any part set, and `tp_11` comes out MISSING. The sharpness check needs a much lower limit than expected, and two points in your spec clash with the data.

## How the prototype measures
- **Board mask:** everything outside every annotated box. Each box is grown by the ring-exclusion margin (0.3% of the long side, 4 px at dev size), and the mask is shrunk by 1 px so the Laplacian never crosses a box edge.
- **Working size for both checks:** long side 1024 px (`INTER_AREA`) for both reference and test. Test photos are already aligned to the reference grid, so both use the same mask, and a 12 MP board and a dev board give comparable numbers.
- **Brightness ratio:** median grey level of the test's board pixels ÷ the same in the reference.
- **Sharpness ratio:** variance of the Laplacian on the same mask, test ÷ reference.
- Full output: `C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_proto.txt`.

## Results, 11 parts (edge threshold = max(2, ceil(3.3)) = 4)
| photo / case | edge count | brightness | sharpness | verdict | caveats (with the limits below) |
|---|---|---|---|---|---|
| 40 dev photos (range) | 0–1 | **0.80–1.12** | **0.19–1.01** | all correct (OK / MISSING as labelled) | none |
| SYN flip | 5 | 0.92 | 0.90 | NOT_INSPECTED | many missing |
| SYN shift 35 px | 4 | 1.01 | 0.99 | NOT_INSPECTED | many missing |
| SYN rotate 3° | 2 | 1.00 | 0.63 | MISSING (10/11) | many missing |
| SYN blur σ1.5 | 0 | 1.02 | 0.08 | OK | (sharpness 0.08 sits above a 0.05 limit) |
| SYN blur σ3 | 0 | 1.03 | 0.01 | MISSING (7/11) | sharpness, many missing |
| SYN blur σ6 | 0 | 1.02 | 0.00 | MISSING (11/11) | sharpness, many missing |
| SYN ×0.4 | 0 | 0.40 | 0.16 | MISSING (10/11) | brightness, many missing |
| SYN ×0.6 | 0 | 0.60 | 0.36 | MISSING (2/11) | brightness |
| SYN ×1.4 | 0 | 1.40 | 1.41 | MISSING (1/11) | brightness |
| SYN ×1.6 | 0 | 1.60 | 1.42 | MISSING (1/11) | brightness |

The ×0.6 and ×1.4–1.6 rows are false alarms, which is exactly where the brightness caveat helps.

## Proposed limits
Margins are measured on a ratio (log) scale; each limit sits roughly midway between the nearest good photo and the nearest bad one.

| limit | proposed value | nearest good photo | nearest bad case it catches |
|---|---|---|---|
| `QUALITY_BRIGHTNESS_MIN` | **0.70** | 0.80 (`tp_07`), 13% above the limit | ×0.6 = 0.60 |
| `QUALITY_BRIGHTNESS_MAX` | **1.25** | 1.12 (`cm_flat_C5_top`), 12% below the limit | ×1.4 = 1.40 |
| `QUALITY_SHARPNESS_MIN` | **0.05** | 0.18–0.19 (colour-matched images), about 3.6× above the limit | blur σ3 = 0.01 |
| `QUALITY_MANY_MISSING_FRAC` | 0.5 (more than half) | | |
| `QUALITY_WORK_LONG_SIDE` | 1024 | | |

- **Sharpness can't sit near 0.5.** The dev photos already include blur up to σ1 plus noise, so good photos go as low as 0.19.
- **Sharpness 0.05 lets blur σ1.5 (0.08) through, which is fine:** its verdicts were all correct.

**I'd change one thing in the sharpness check: divide by brightness first.** The Laplacian variance scales with brightness squared, so ×0.6 reads as 0.36 "sharpness" and ×1.4 as 1.41, mixing the two checks. Dividing the grey image by its board median makes the ratio exactly sharpness ÷ brightness². That gives ×0.4–1.6 a sharpness of 0.7–1.0, leaves the good-photo minimum at about 0.19, and keeps 0.05 as the limit. Should I use it?

## Few-parts check (full tables in the file)
| part set | edge threshold | good photos | `tp_11` | flip | shift 35 px | rotation 3° |
|---|---|---|---|---|---|---|
| 11 parts | 4 | edge at most 1, no false NOT_INSPECTED | MISSING (5/11) | NOT_INSPECTED (5) | NOT_INSPECTED (4) | MISSING (edge 2) |
| 6 (`parts.json`) | 2 | edge at most 1, no false NOT_INSPECTED | **MISSING (5/6)**, edge 0, caveat "many missing" | NOT_INSPECTED (3) | NOT_INSPECTED (3) | MISSING 6/6 (edge 1) |
| 3 (UP+D3+R1) | 2 | edge at most 1, no false NOT_INSPECTED | MISSING (2/3) | MISSING 3/3 (edge 1) | NOT_INSPECTED (2) | MISSING 3/3 (edge 0) |
| 2 (UP+R1) | 2 | edge at most 1, no false NOT_INSPECTED | MISSING (1/2) | MISSING 2/2 (edge 1) | MISSING 2/2 (edge 1) | MISSING 2/2 (edge 0) |

- **The 3° rotation is never NOT_INSPECTED** under the AND rule. It returns MISSING for most parts with the "many missing" caveat.
- **Where edge matches on good photos come from:** each one is a *missing* part whose match wandered to the window edge.
- **The edge rule loses power with few parts:** with 2 parts, both must be at the edge. There, only the "many missing" caveat warns about flip or shift.
- **One untested risk:** a 2-part board with *both* parts really missing, and both matches wandering to the edge, would be NOT_INSPECTED. That case isn't in the data.

## Two points where your spec and the data disagree
1. **"Many missing" fires on genuine photos.** With 6 parts, `tp_10` (4/6) and `tp_11` (5/6) get it; with 3 parts, three real photos do. The verdicts stay correct; only the caveat is added. So the test "each soft caveat does not fire on dev photos" can't hold for this one. I'd test it as "fires only when more than half are truly or falsely missing, and the verdict is unchanged". The caveat text needs to work for a real multi-missing board too, e.g. *"Many parts are missing. If that's unexpected, check it's the same board under similar light and retake."*
2. **What NOT_INSPECTED returns.** I'd still return the per-part results, for debugging and evaluation, but with `missing = ()`, `quality.status = "failed"`, and a caveat: *"Camera position changed too much (N of M parts found at the edge of their search area). Retake the photo from the reference position."* Or should the part list be empty?

## Implementation plan (after your OK)
- **`cv/config.py`:** remove `QUALITY_MEDIAN_ZNCC_MIN`; add the brightness, sharpness, working-size and many-missing limits above.
- **`cv/inspect.py`:**
  - The reference's board mask, median and Laplacian variance are computed once in `Inspector`.
  - Edge rule: `edge_count >= max(QUALITY_EDGE_MIN_PARTS, ceil(QUALITY_EDGE_MIN_FRAC × n))`, giving NOT_INSPECTED.
  - The three soft caveats, with plain-English text that says what to do.
  - `PhotoResult` gets a `checks` record: edge count, threshold, brightness ratio, sharpness ratio. Evaluation and the UI can show the numbers.
- **`tests/test_inspect.py`:**
  - the median-ZNCC tests go;
  - edge rule (AND): 1 missing part of 3 doesn't trigger, and shift 35 px with 11 parts does;
  - brightness (×0.6 / ×1.4) and sharpness (blur σ3) caveats fire, and don't fire on any dev photo;
  - "many missing" fires on blur σ6 and `tp_11`;
  - verdicts are unchanged whenever a soft caveat fires;
  - `tp_11` with 6 parts is MISSING, not NOT_INSPECTED.
- **DECISIONS.md #10 and AI_COLLAB:** once you approve.

## Decisions needed
1. The limits: 0.70 / 1.25 / 0.05, or others?
2. Divide sharpness by brightness first: yes or no?
3. The "many missing" test wording and caveat text above.
4. NOT_INSPECTED: keep the part list or empty it?

Suggested commit, once implemented: `step 2.6: photo-quality rules (edge rule -> NOT_INSPECTED; brightness, sharpness, many-missing caveats)`.

---

## 🧑 User

<pasted_content id="480c">
Step 2.6: implement the photo-quality rules. Read DECISIONS.md first. Plan first, wait for my OK, then implement.

DECISIONS (from your prototype report):
1. Limits accepted: QUALITY_BRIGHTNESS_MIN = 0.70, QUALITY_BRIGHTNESS_MAX = 1.25, QUALITY_SHARPNESS_MIN = 0.05, QUALITY_MANY_MISSING_FRAC = 0.5 (strictly more than half), QUALITY_WORK_LONG_SIDE = 1024.
2. Sharpness: YES, divide the grey image by its board median before the Laplacian, so the ratio is sharpness independent of brightness. After the change, re-check that the lowest good dev photo is still ~0.19 and report it.
3. "Many missing": accept your test wording ("fires only when more than half are truly or falsely missing; verdict unchanged") and caveat text: "Many parts are missing. If that's unexpected, check it's the same board under similar light and retake."
4. NO NOT_INSPECTED verdict. Remove it entirely. Every photo gets OK or MISSING with the per-part results.

QUALITY RULES (all soft; verdicts never changed by them):
- Severity HIGH: edge rule, fires when edge_count >= max(QUALITY_EDGE_MIN_PARTS=2, ceil(QUALITY_EDGE_MIN_FRAC=0.3 * n_parts)). Caveat: "Camera position changed (N of M parts at the edge of their search area). These results may be wrong. Retake the photo from the reference position."
- Severity WARNING:
  - brightness ratio outside [0.70, 1.25]: "Photo is much darker/brighter than the reference; results may be unreliable. Retake with similar lighting." (pick darker/brighter from the ratio)
  - sharpness ratio < 0.05: "Photo is much blurrier than the reference; results may be unreliable. Retake in focus."
  - many missing (above).
- Board mask: outside all part boxes, each grown by the ring-exclusion margin, shrunk 1 px. Reference mask, median and Laplacian variance computed once in Inspector.

RESULT SHAPE:
- PhotoResult.caveats: list of {code, severity: "high"|"warning", message}.
- PhotoResult.display: "ok_green" | "ok_amber" | "missing". ok_green only if verdict OK and no HIGH caveat; ok_amber if verdict OK with a HIGH caveat; missing otherwise.
- PhotoResult.checks: {edge_count, edge_threshold, brightness_ratio, sharpness_ratio}.
- Keep per-part results always. Add a flag (e.g. results_trustworthy=false when any HIGH caveat) so the UI can draw boxes muted/dashed and show the amber banner.
- Note in ARCHITECTURE.md / API contract: on a HIGH caveat the UI shows a prominent amber banner, muted or dashed boxes, and never green OK.

REMOVE: QUALITY_MEDIAN_ZNCC_MIN and its code/tests; NOT_INSPECTED and its tests.

TESTS (tests/test_inspect.py):
- edge rule AND: 1 missing part of 3 doesn't fire; shift 35 px with 11 parts fires HIGH, verdicts still present, display != ok_green.
- 2-part board with both parts missing: verdict MISSING (no special status), caveats allowed.
- brightness (x0.6, x1.4) and sharpness (blur σ3) caveats fire; none fire on any of the 40 dev photos.
- sharpness ratio stays ≥ ~0.7 for x0.4–x1.6 brightness after normalization (independence).
- many-missing fires on blur σ6 and tp_11 (6-part set); verdict unchanged.
- verdicts identical with and without each caveat.
- tp_11 with 6 parts: MISSING.
- display: ok_green on a clean OK photo; ok_amber on an OK photo with the edge rule forced.

DOCS: DECISIONS.md #10 (photo-quality rules: soft only, two severities, limits, why median-ZNCC and NOT_INSPECTED were dropped), README known limitations (3° rotation gives mostly MISSING + many-missing caveat until global alignment exists; few annotated parts make the edge rule weaker), AI_COLLAB entry.

Report: the final table (case × edge_count, brightness, sharpness, verdict, display, caveats) for dev photos (range), all synthetic cases and the 2/3/6/11-part sets. Suggest the commit message; don't commit until I say so.
</pasted_content id="480c">

**🔧 Glob**

`README*`

<details><summary>result</summary>

```
README.md
.venv\Lib\site-packages\pip\_vendor\README.rst
.venv\Lib\site-packages\numpy\ma\README.rst
.pytest_cache\README.md
```

</details>

**🔧 Grep**

`^#|limitation`

<details><summary>result</summary>

```
No matches found
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\README.md`

<details><summary>result</summary>

```
<system-reminder>Warning: the file exists but the contents are empty.</system-reminder>
```

</details>

### 🤖 Claude

I've re-read DECISIONS.md; it still ends at #9, so this becomes #10.

# Plan: photo-quality rules, all soft

## `cv/config.py`
- **Removed:** `QUALITY_MEDIAN_ZNCC_MIN`.
- **Added**, each with a comment giving the margin to the nearest good dev photo:
  - `QUALITY_BRIGHTNESS_MIN = 0.70`, `QUALITY_BRIGHTNESS_MAX = 1.25`
  - `QUALITY_SHARPNESS_MIN = 0.05`
  - `QUALITY_MANY_MISSING_FRAC = 0.5` (strictly more than half)
  - `QUALITY_WORK_LONG_SIDE = 1024`
- **Unchanged:** `QUALITY_EDGE_MIN_PARTS = 2`, `QUALITY_EDGE_MIN_FRAC = 0.3`, now combined with AND.

## `cv/inspect.py`
- **Removed:** `NOT_INSPECTED`, the median-ZNCC check and the `Quality` class. Every photo gets `OK` or `MISSING` and all part results.
- **New `Caveat(code, severity, message)`**, with severity `"high"` or `"warning"`:

  | code | severity | when |
  |---|---|---|
  | `camera_moved` | high | edge count ≥ max(2, ceil(0.3 × n)) |
  | `too_dark` / `too_bright` | warning | brightness ratio outside [0.70, 1.25] |
  | `blurry` | warning | sharpness ratio < 0.05 |
  | `many_missing` | warning | more than half the parts MISSING |
  | `stretched` | warning | alignment had to stretch the photo (the existing alignment message) |
  | `unreliable_part` | warning | one per unreliable part (from calibration) |

  The messages are your texts.
- **`PhotoResult`** gets:
  - `caveats: tuple[Caveat, ...]`;
  - `display`: `ok_green`, `ok_amber` or `missing`;
  - `results_trustworthy`: false when any HIGH caveat fires;
  - `checks`: edge count, edge threshold, brightness ratio, sharpness ratio.
- **Board mask:** outside every part box, each box grown by the ring-exclusion margin, mask shrunk by 1 px, at a working long side of 1024.
  - The grey image is divided by its board median before the Laplacian.
  - The reference's mask, median and Laplacian variance are computed once in `Inspector`.
  - If a test photo's board region is all black (median 0), I use a tiny floor to avoid dividing by zero.

## Tests (`tests/test_inspect.py`)
Your list, plus a few details:
- **2-part board, both parts missing:** UP+U2 on `tp_09_UP_U2_D3`, where both are really missing. No dev photo has UP and R1 both missing.
- **"None fire on any of the 40 dev photos"** applies to brightness, sharpness and `camera_moved`. `many_missing` is tested with the agreed wording.
- **"Verdicts identical with and without each caveat":** I compare against the verdicts computed with the quality checks switched off (a private flag on `Inspector`, used only by tests).
- **Removed:** the median-ZNCC and NOT_INSPECTED tests.

## Docs
- **ARCHITECTURE.md:** a new "Inspect result" section with the fields above, plus the UI rule: on a HIGH caveat, show a prominent amber banner, draw boxes muted or dashed, never show a green OK.
- **CLAUDE.md:** add the API-contract field list (caveats, display, checks, results_trustworthy). You asked for this, so I take it as your approval of the contract change.
- **DECISIONS.md #10.**
- **README.md:** it's empty today, so I'd add only a "Known limitations" section. The full README stays for Phase 6.
- **AI_COLLAB.md:** Decision 10 and Chat excerpt 10.

## Two points to settle first
1. **Display with WARNING caveats.** Under your rule, an OK photo with only WARNING caveats is `ok_green`. That includes too dark, blurry, or an unreliable part. In step 2.6 you decided "don't show a plain green OK that hides an unreliable check". Should `ok_amber` fire on an OK with *any* caveat, or only HIGH ones? I'd go with any caveat → `ok_amber`, keeping `results_trustworthy` false only for HIGH.
2. **The independence test bound.** Your test needs sharpness ≥ ~0.7 for ×0.4 to ×1.6 brightness. From the prototype numbers, after normalising:
   - ×0.4 to ×1.4 gives about 0.7–1.0;
   - **×1.6 gives about 0.56**, because highlights clip at 255 and lose real edge contrast. That's an actual loss, not leftover dependence on brightness.

   I'd test ≥ 0.5 over ×0.4–×1.6, which is still 10× above the 0.05 limit. The other option is ≥ 0.7 over ×0.4–×1.4 only. Which do you prefer?

Once these are answered I'll implement, run everything, and report the final table: dev range, synthetic cases, and the 2/3/6/11-part sets, with edge count, brightness, sharpness, verdict, display and caveats. Then I'll suggest the commit message and wait.

---

## 🧑 User

1. any caveat: ok_amber 
2. ×0.4 to ×1.4: sharpness ratio ≥ 0.7. This checks the normalization works where the image isn't clipped.
×1.6: sharpness ratio ≥ QUALITY_SHARPNESS_MIN (0.05), so no sharpness caveat. Only the brightness caveat should fire. 0.56 passes this easily.
Add a comment in the test that ×1.6 is lower because highlights clip at 255 and real edge contrast is lost.

### 🤖 Claude

Implementing now: config first.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now rewriting `cv/inspect.py` with caveats, display, checks and the board-mask measures.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now the tests.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 PowerShell** — Run the inspect tests

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q tests\test_inspect.py 2>&1 | Select-Object -Last 30
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
...................................................                      [100%]
51 passed in 28.89s
```

</details>

### 🤖 Claude

All 51 inspect tests pass. Now generating the final report table from the real implementation.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_final.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_final.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Generate final quality table for all part sets

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\quality_final.py"
```

<details><summary>result</summary>

```
### 11 parts (edge threshold 4)
| case | edge | brightness | sharpness | verdict | display | caveats |
|---|---|---|---|---|---|---|
| 40 dev photos (range) | 0-1 | 0.81-1.12 | 0.19-1.13 | all as labelled | missing, ok_green | none |
lowest good sharpness: 0.188 (cm_same_colour_with_pads_D3.png)
| SYN flip | 5 | 0.92 | 1.07 | MISSING 11/11 | missing | camera_moved(HIGH), many_missing |
| SYN shift 35 px | 4 | 1.01 | 0.97 | MISSING 10/11 | missing | camera_moved(HIGH), many_missing |
| SYN rotate 3 deg | 2 | 1.00 | 0.63 | MISSING 10/11 | missing | many_missing |
| SYN blur 1.5 | 0 | 1.02 | 0.08 | OK 0/11 | ok_green | none |
| SYN blur 3 | 0 | 1.03 | 0.01 | MISSING 7/11 | missing | blurry, many_missing |
| SYN blur 6 | 0 | 1.02 | 0.00 | MISSING 11/11 | missing | blurry, many_missing |
| SYN x0.4 | 0 | 0.40 | 1.01 | MISSING 10/11 | missing | too_dark, many_missing |
| SYN x0.6 | 0 | 0.60 | 1.00 | MISSING 2/11 | missing | too_dark |
| SYN x1.4 | 0 | 1.40 | 0.72 | MISSING 1/11 | missing | too_bright |
| SYN x1.6 | 0 | 1.60 | 0.55 | MISSING 1/11 | missing | too_bright |

### 6 parts (edge threshold 2)
| case | edge | brightness | sharpness | verdict | display | caveats |
|---|---|---|---|---|---|---|
| 40 dev photos (range) | 0-1 | 0.80-1.10 | 0.19-1.15 | all as labelled | missing, ok_green | many_missing |
lowest good sharpness: 0.193 (cm_same_colour_with_pads_D3.png)
| SYN flip | 3 | 0.90 | 1.10 | MISSING 6/6 | missing | camera_moved(HIGH), many_missing |
| SYN shift 35 px | 3 | 1.00 | 0.98 | MISSING 5/6 | missing | camera_moved(HIGH), many_missing |
| SYN rotate 3 deg | 1 | 0.99 | 0.64 | MISSING 6/6 | missing | many_missing |
| SYN blur 1.5 | 0 | 1.01 | 0.08 | OK 0/6 | ok_green | none |
... (38 more lines)
```

</details>

### 🤖 Claude

The numbers match the prototype; the lowest good sharpness after normalising is 0.188. Now the docs.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

**🔧 Grep**

`inspect``

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
38:- `POST /profiles/{id}/inspect` (≤3 photos) → per photo: overall verdict, alignment/quality status, per part: name, box, verdict, zncc, core-vs-ring, both drops, k (and which check triggered)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\CLAUDE.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\CLAUDE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\DECISIONS.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Move decision 10 after decision 9 in DECISIONS.md

```
cd "c:\Studies\Projects\pcb-inspector"; $l = Get-Content -Encoding utf8 DECISIONS.md; $i10 = ($l | Select-String -Pattern '^\| 10 \|').LineNumber - 1; $i9 = ($l | Select-String -Pattern '^\| 9 \|').LineNumber - 1; "10 at $i10, 9 at $i9"; if ($i10 -lt $i9) { $r10 = $l[$i10]; $l2 = [System.Collections.Generic.List[string]]$l; $l2.RemoveAt($i10); $l2.Insert($i9, $r10); [IO.File]::WriteAllLines("$PWD\DECISIONS.md", $l2, (New-Object Text.UTF8Encoding $false)) }; Get-Content -Encoding utf8 DECISIONS.md | ForEach-Object { $_.Substring(0, [Math]::Min(60, $_.Length)) }
```

<details><summary>result</summary>

```
10 at 14, 9 at 15
# DECISIONS

Every checkpoint decision is logged here.

| # | DECISION | WHY | REJECTED |
|---|----------|-----|----------|
| 1 | Use Python 3.14 (not 3.12) | App runs only on my own l
| 2 | Pin direct dependencies only in `requirements.txt` | S
| 3 | CP2: keep target short side 96 | Every part separates 
| 4 | CP2: ZNCC in grayscale | Shape is ZNCC's job, colour i
| 5 | CP2: histogram greyish = colourfulness (max-min B,G,R)
| 6 | CP2: per-part colour correction (B,G,R gains from surr
| 7 | CP2: keep histogram in fusion; per-part "unchanged" cu
| 8 | Drop the colour histogram; the core-vs-ring check repl
| 9 | CP3: spread = standard deviation of 200 jittered copie
| 10 | Step 2.6: photo-quality rules are soft only: they add
```

</details>

### 🤖 Claude

Now README known limitations, AI_COLLAB and ROADMAP.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\README.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 PowerShell** — Run full test suite and show changes

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2; git status --short
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\README.md (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
.....                                                                    [100%]
149 passed in 43.00s
 M AI_COLLAB.md
 M ARCHITECTURE.md
 M CLAUDE.md
 M README.md
 M cv/calibrate.py
 M cv/config.py
?? cv/inspect.py
?? tests/test_inspect.py
```

</details>

### 🤖 Claude

The photo-quality rules are implemented and all 149 tests pass. Every photo now gets OK or MISSING with every part's result, and quality problems only add caveats. Nothing is committed.

## Lowest good sharpness after the brightness division
It is **0.188** (`cm_same_colour_with_pads_D3`), against a limit of 0.05, so the margin is unchanged. Exposure alone no longer reads as blur:

| brightness | sharpness ratio |
|---|---|
| ×0.4 | 1.01 |
| ×0.6 | 1.00 |
| ×1.4 | 0.72 |
| ×1.6 | 0.55 (highlights clipped at 255; only the brightness caveat fires) |

## Final results
**Dev photos, 40 per part set:** every verdict matches the labels. Edge count 0–1, brightness 0.80–1.12, sharpness 0.18–1.15.

| part set | `camera_moved` / `too_dark` / `too_bright` / `blurry` on dev photos | `many_missing` on dev photos |
|---|---|---|
| 11 parts | none | none |
| 6 parts | none | only on photos where more than half are really missing (`tp_10` 4/6, `tp_11` 5/6) |
| 3 parts | none | only on photos where more than half are really missing (2 of 3) |
| 2 parts | none | none |

**Synthetic photos, 11 parts (edge threshold 4):**

| case | edge | brightness | sharpness | verdict | display | caveats |
|---|---|---|---|---|---|---|
| flip | 5 | 0.92 | 1.07 | MISSING 11/11 | missing | camera_moved (HIGH), many_missing |
| shift 35 px | 4 | 1.01 | 0.97 | MISSING 10/11 | missing | camera_moved (HIGH), many_missing |
| rotate 3° | 2 | 1.00 | 0.63 | MISSING 10/11 | missing | many_missing |
| blur σ 1.5 | 0 | 1.02 | 0.08 | OK | ok_green | none |
| blur σ 3 | 0 | 1.03 | 0.01 | MISSING 7/11 | missing | blurry, many_missing |
| blur σ 6 | 0 | 1.02 | 0.00 | MISSING 11/11 | missing | blurry, many_missing |
| ×0.4 | 0 | 0.40 | 1.01 | MISSING 10/11 | missing | too_dark, many_missing |
| ×0.6 | 0 | 0.60 | 1.00 | MISSING 2/11 | missing | too_dark |
| ×1.4 | 0 | 1.40 | 0.72 | MISSING 1/11 | missing | too_bright |
| ×1.6 | 0 | 1.60 | 0.55 | MISSING 1/11 | missing | too_bright |

The blur σ 1.5 row is green because its verdicts are all correct.

**Synthetic photos with fewer parts:**

| case | 6 parts (threshold 2) | 3 parts, UP+D3+R1 (threshold 2) | 2 parts, UP+R1 (threshold 2) |
|---|---|---|---|
| flip | edge 3, MISSING 6/6, camera_moved (HIGH) + many_missing | edge 1, MISSING 3/3, many_missing | edge 0, MISSING 2/2, many_missing |
| shift 35 px | edge 3, MISSING 5/6, HIGH + many_missing | edge 2, MISSING 3/3, HIGH + many_missing | edge 1, MISSING 2/2, many_missing |
| rotate 3° | edge 1, MISSING 6/6, many_missing | edge 0, MISSING 3/3, many_missing | edge 0, MISSING 2/2, many_missing |
| blur σ 3 | MISSING 2/6, blurry | MISSING 1/3, blurry | MISSING 1/2, blurry |
| ×0.6 | MISSING 1/6, too_dark | **OK, ok_amber**, too_dark | **OK, ok_amber**, too_dark |
| ×1.4 | **OK, ok_amber**, too_bright | MISSING 1/3, too_bright | MISSING 1/2, too_bright |
| ×1.6 | MISSING 1/6, too_bright | **OK, ok_amber**, too_bright | **OK, ok_amber**, too_bright |

- **Brightness and blur caveats behave as intended:** each fires on its synthetic case with every part set, and an OK photo with one of them shows amber, never green.
- **With 2 parts, the shift and the flip get only "many missing":** the camera-moved check never fires there. This is listed in the README's known limitations.
- **`tp_11` with 6 parts is MISSING** (5/6), with the "many missing" caveat.
- **The 3° rotation comes out MISSING** for most parts, with "many missing" and no camera-moved warning, in every part set.

## What changed
- **[cv/inspect.py](cv/inspect.py):**
  - No more NOT_INSPECTED or median-ZNCC check.
  - New `Caveat` (code, severity, message) and `Checks` records.
  - `PhotoResult` gets `display`, `results_trustworthy`, `caveats` and `checks`.
  - The reference's board mask, brightness and sharpness are computed once per board.
- **[cv/config.py](cv/config.py):** the agreed limits, each with its evidence; `QUALITY_MEDIAN_ZNCC_MIN` removed.
- **[tests/test_inspect.py](tests/test_inspect.py), 51 tests:** all the cases you listed, including:
  - verdicts identical with and without each caveat (checked by switching the limits off);
  - the ×1.6 comment explaining clipped highlights;
  - an unreliable part turning an OK amber.
- **Docs:**
  - ARCHITECTURE.md: a new "Inspect result" section, with the UI rules (amber banner and muted boxes on HIGH, never green).
  - CLAUDE.md: the API contract's inspect fields.
  - DECISIONS.md: #10.
  - README.md: the known limitations; the rest of the README comes in Phase 6.
  - AI_COLLAB.md: Decision 10 and Chat excerpt 10.
  - ROADMAP: 2.6 ticked.

Suggested commit: `step 2.6: cv/inspect.py verdicts + soft photo-quality caveats (edge rule HIGH; brightness, sharpness, many-missing), display ok_green/ok_amber/missing`

---

## 🧑 User

before commiting i want to see this in action in the terminal

---

## 🧑 User

[Request interrupted by user]

---

## 🧑 User

before commiting i want to just run the backend till now and see the results on the test photos

### 🤖 Claude

There's no API yet (that's Phase 3), so "the backend so far" is the CV pipeline. I'll run it from the terminal with a throwaway script in the scratchpad: calibrate board #1 from `parts.json`, then inspect every test photo the way the API will.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\run_backend.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\run_backend.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run calibration and inspection on all board 1 test photos

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\run_backend.py"
```

<details><summary>result</summary>

```
calibrating 1/6
  calibrating 2/6
  calibrating 3/6
  calibrating 4/6
  calibrating 5/6
  calibrating 6/6
  calibrated 6 parts in 6.2 s

complete_01.webp  ->  OK [ok_green]  CORRECT  (36 ms)
  checks: edge 0/2  brightness 0.88  sharpness 0.41
  part verdict    zncc  core zncc drop core drop  trigger  box (test px)
  UP   PRESENT    0.87  0.92       1.2      -0.4  -        [64, 186, 342, 348]
  U4   PRESENT    0.95  0.93      -0.0      -0.3  -        [867, 14, 372, 264]
  U2   PRESENT    0.98  0.81      -0.5      -0.6  -        [322, 596, 194, 200]
  L1   PRESENT    0.96  0.91       1.1       1.7  -        [594, 39, 178, 164]
  Y1   PRESENT    0.96  0.98       1.0       0.7  -        [622, 265, 226, 98]
  D3   PRESENT    0.99  0.96      -0.0       0.3  -        [635, 644, 196, 84]

missing_L1_U2.webp  ->  MISSING [missing]  CORRECT  (37 ms)
  missing: U2, L1
  checks: edge 0/2  brightness 0.98  sharpness 1.03
  part verdict    zncc  core zncc drop core drop  trigger  box (test px)
  UP   PRESENT    1.00  0.92      -1.7      -0.3  -        [64, 186, 342, 348]
  U4   PRESENT    1.00  0.93      -1.7       0.1  -        [864, 20, 372, 264]
  U2   MISSING    0.73  0.28      20.6      52.7  both     [318, 596, 194, 200]
... (181 more lines)
```

</details>

### 🤖 Claude

I ran the CV pipeline on board #1 the way the API will call it: calibration of the 6 parts in `parts.json` took 6.2 s, then I inspected the 18 test photos. All 18 come out fully correct at k = 3.8, at about 36 ms per photo. The API itself doesn't exist yet (that's Phase 3).

| photo | verdict [display] | missing | caveats |
|---|---|---|---|
| complete_01 / 02 / 03 | OK [ok_green] | none | none |
| missing_L1_U2 | MISSING | U2, L1 | none |
| missing_Y1_D3 | MISSING | Y1, D3 | none |
| missing_UP_Y1_D3_lighting_changes | MISSING | UP, Y1, D3 | none |
| tp_01 to tp_09, tp_12 (1–3 parts each) | MISSING | exactly the labelled parts | none |
| tp_10 | MISSING | U2, L1, Y1, D3 | many parts missing |
| tp_11 | MISSING | UP, U2, L1, Y1, D3 | many parts missing |

- **Clear separation:**
  - present parts' drops stay at or below 3.0 (the highest is U4 in `tp_07`);
  - missing parts reach 13–65 on at least one check, and usually on both.
- **UP shows "pins locate, centre decides":** when UP is missing, its pattern-match drop is only 3.9–7.3 (its pins are still there), but its core-vs-ring drop is 55–60.
- **No quality caveats on any real photo:**
  - no part at the edge of its search area;
  - brightness 0.80–1.06;
  - sharpness 0.27–1.15.
- **The only caveat is the "many parts missing" warning,** on `tp_10` and `tp_11` where it's true. Their verdicts are unchanged.
- **Boxes are in the photo's own pixels.** For present parts they follow the small shifts in each photo (for example `tp_02` UP at [68, 190] vs [64, 186] in the reference). Missing parts show the annotated box.

To run it yourself:

```
.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\run_backend.py"
```

Still uncommitted. Suggested message: `step 2.6: cv/inspect.py verdicts + soft photo-quality caveats (edge rule HIGH; brightness, sharpness, many-missing), display ok_green/ok_amber/missing`. Should I commit (and push)?

---

## 🧑 User

ok it works nice. commit and push

**🔧 PowerShell** — Commit step 2.6 on main and push

```
cd "c:\Studies\Projects\pcb-inspector"; git branch --show-current; git add AI_COLLAB.md ARCHITECTURE.md CLAUDE.md README.md cv/calibrate.py cv/config.py cv/inspect.py tests/test_inspect.py; git commit -q -m @'
step 2.6: cv/inspect.py verdicts + soft photo-quality caveats (edge rule HIGH; brightness, sharpness, many-missing), display ok_green/ok_amber/missing

- Inspector: normalized-drop verdicts per part (trigger recorded), every photo
  OK or MISSING with all part results; boxes in test-photo px (+ offset).
- Photo-quality caveats never change verdicts: HIGH camera_moved (edge rule,
  AND of count and share); WARNING too_dark/too_bright, blurry (Laplacian of
  the brightness-normalised board), many_missing, stretched, unreliable_part.
- StaleCalibrationError + calibrate(progress=...) for background recalibration.
- Docs: ARCHITECTURE "Inspect result", API contract fields, README known
  limitations, AI_COLLAB decision 10.

Co-Authored-By: Claude Opus 5.5 <[email redacted]>
'@; git push origin main; git log --oneline -2; git status --short
```

<details><summary>result</summary>

```
main
warning: in the working copy of 'README.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/inspect.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_inspect.py', LF will be replaced by CRLF the next time Git touches it
error: pathspec 'result, API contract fields, README known
  limitations, AI_COLLAB decision 10.

Co-Authored-By: Claude Opus 5.5 <[email redacted]>' did not match any file(s) known to git
Everything up-to-date
df09746 step 2.5 + CP3: scaled-crop calibration, spread = std, 200 copies, k = 3.8
5257f7d step 2.5 (in progress): cv/calibrate.py jitter calibration, core-vs-ring in cv/score.py, tools/calib_dump.py
M  AI_COLLAB.md
M  ARCHITECTURE.md
M  CLAUDE.md
M  README.md
M  cv/calibrate.py
M  cv/config.py
A  cv/inspect.py
A  tests/test_inspect.py
```

</details>

### 🤖 Claude

The commit failed: double quotes in the message broke PowerShell's argument passing, so nothing was committed. Retrying with the message read from a file.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\commit_msg.txt`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\commit_msg.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Commit step 2.6 from message file and push

```
cd "c:\Studies\Projects\pcb-inspector"; git commit -q -F "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\commit_msg.txt"; git push origin main; git log --oneline -2; git status --short
```

<details><summary>result</summary>

```
To https://github.com/Anujamk/Task_B_PCB-inspector.git
   df09746..daa1e14  main -> main
daa1e14 step 2.6: cv/inspect.py verdicts + soft photo-quality caveats (edge rule HIGH; brightness, sharpness, many-missing), display ok_green/ok_amber/missing
df09746 step 2.5 + CP3: scaled-crop calibration, spread = std, 200 copies, k = 3.8
```

</details>

### 🤖 Claude

Step 2.6 is committed as `daa1e14` and pushed to `origin/main`; the working tree is clean. The first attempt failed because quotes in the commit message broke the command, so nothing went in then. The second attempt read the message from a file and worked.

- **Local only:** DECISIONS.md and ROADMAP.md are gitignored, so their updates (#10 and 2.6 ticked) stay on this machine.
- **`experiments` branch:** still at `df09746`. I can move it up to `main` if you want to keep using it.

Next is **step 2.7, `tools/eval.py`**: run all of `data/dev/`, print the per-part table (scores, drops, k, verdict vs label), precision and recall, and timing, and save a CSV. It's mostly the terminal run you just saw, made permanent. Then **CP4**, the go / no-go on the CV approach. I'll post a plan for 2.7 when you say go. The phase-2 chat log export to `chat_history/` is also still due at the end of the phase.

---

## 🧑 User

plan 2.7

**🔧 Glob**

`data/dev/*/*.json`

<details><summary>result</summary>

```
data\dev\test_board_1\parts.json
data\dev\test_board_1\labels.json
data\dev\test_board_1\parts_experiment.json
```

</details>

### 🤖 Claude

# Plan: step 2.7, `tools/eval.py`

**Goal:** one command that produces the CP4 evidence. It runs the production pipeline (`calibrate` → `Inspector`) on every labelled dev photo and reports accuracy, separation margins and timing. No changes to `cv/`, config, the API or dependencies.

## Usage
```
python tools/eval.py                      # every board in data/dev/
python tools/eval.py --board data/dev/test_board_1 --parts parts_experiment.json
python tools/eval.py --timing             # also time calibration + inspection at 12 MP
```

- **Default input:** `data/dev/` is scanned for board folders with `parts.json` and `labels.json`. Today that's only `test_board_1`; board #2 will be picked up automatically.
- **Extra photos:** `--extra` adds a labelled folder; by default the 22 colour-matched images, which use `parts_experiment.json`. They are reported as a **separate group**, because they are synthetic fakes I made, not dev photos.
- **Output:** `results/eval/<board>/` gets `rows.csv` (one row per photo × part) and `summary.md`, and the same summary is printed to the terminal.

## Report sections
1. **Calibration:** per part, median and spread of each check, ring kept, reliable, warnings, and calibration time.
2. **Per-part table:** photo, set (gemini / transplant / perturbed / colour-matched), part, label, verdict, ZNCC, core, both drops, k, trigger, and correct or not. The terminal shows only the wrong rows plus a count; the CSV has every row.
3. **Accuracy, with MISSING as the positive class:**
   - TP / FP / FN / TN, precision and recall: overall, per part, and per set;
   - photos fully correct (every part right);
   - the false-alarm rate on complete boards (`complete_*`).
4. **Separation per part:** the worst present drop and the smallest missing drop, and the margin to k on each side. This shows how close the decisions are, not just whether they're right.
5. **Photo results:** verdict, display (`ok_green`, `ok_amber`, `missing`) and caveats for each photo, plus a count of how many photos had each caveat code.
6. **Timing:** calibration time, and inspection ms per photo (median and max).
   - With `--timing`, the same at 12 MP: the reference and photos are upscaled the same way as in the earlier timing tables (`score_dump.scaled_board`).

## Tests
`tests/test_eval.py` will test the metric function on hand-made rows (precision, recall, photos fully correct), plus one smoke run on 3 photos with a 2-part board. The full evaluation is too slow for the test suite.

## Questions
1. **Colour-matched images:** include them by default as a separate group, with the headline numbers from `labels.json` photos only (my suggestion)? Or leave them out unless asked?
2. **Part file:** default to `parts.json` (the 6 annotated parts, which is what the app would use)? Or to `parts_experiment.json` (11 parts including the passives)? I'd run both for CP4 and show them side by side.
3. **Commit `results/eval/`** as CP4 evidence (small: CSV + markdown), like `results/spread_experiment/`?

---

## 🧑 User

1. yes 2. run both 3. yes commit

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\eval.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_eval.py`

**🔧 PowerShell** — Run eval tests and the full evaluation with 12 MP timing

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q tests\test_eval.py 2>&1 | Select-Object -Last 3; .\.venv\Scripts\python.exe tools\eval.py --timing
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tools\eval.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_eval.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
....                                                                     [100%]
4 passed in 2.57s
# Evaluation: test_board_1, parts.json

k = 3.8; 6 parts; 18 dev photos + 22 colour-matched fakes (separate group).

## 1. Calibration

6.5 s for 6 parts.

| part | zncc median | zncc spread | core median | core spread | ring kept | reliable | warnings |
|---|---|---|---|---|---|---|---|
| UP | 0.926 | 0.043 | 0.916 | 0.007 | 96% | yes | - |
| U4 | 0.953 | 0.026 | 0.930 | 0.007 | 93% | yes | - |
| U2 | 0.974 | 0.012 | 0.803 | 0.005 | 100% | yes | - |
| L1 | 0.978 | 0.013 | 0.926 | 0.011 | 100% | yes | - |
| Y1 | 0.970 | 0.013 | 0.984 | 0.011 | 97% | yes | - |
| D3 | 0.985 | 0.005 | 0.966 | 0.019 | 100% | yes | - |

## 2. Accuracy (MISSING = positive)

| group | part checks | TP | FP | FN | TN | precision | recall | photos fully correct |
|---|---|---|---|---|---|---|---|---|
| dev photos (headline) | 108 | 31 | 0 | 0 | 77 | 1.000 | 1.000 | 18/18 |
| colour-matched fakes | 132 | 12 | 0 | 0 | 120 | 1.000 | 1.000 | 22/22 |
... (227 more lines)
```

</details>

**🔧 PowerShell** — Run full test suite and show changes

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2; git status --short
```

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
.........                                                                [100%]
153 passed in 44.89s
?? results/eval/
?? tests/test_eval.py
?? tools/eval.py
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully.
```

</details>

### 🤖 Claude

Step 2.7 is done: `tools/eval.py` runs both part files with no wrong verdicts on any photo, and all 153 tests pass. Running it writes [results/eval/test_board_1/parts/summary.md](results/eval/test_board_1/parts/summary.md) and [results/eval/test_board_1/parts_experiment/summary.md](results/eval/test_board_1/parts_experiment/summary.md), each with a full `rows.csv`.

## Results at k = 3.8
| part file | dev photos: precision / recall | photos fully correct | false alarms on complete boards | colour-matched fakes |
|---|---|---|---|---|
| `parts.json` (6 parts) | 1.000 / 1.000 (31 TP, 0 FP, 0 FN) | 18/18 | 0 of 18 checks | 22/22 photos fully correct |
| `parts_experiment.json` (11 parts) | 1.000 / 1.000 (31 TP, 0 FP, 0 FN) | 18/18 | 0 of 33 checks | 22/22 photos fully correct, 22 TP, 0 errors |

**Closest margins:**
- **Present side:** the closest part is U4, with a drop of 2.98 (0.82 below k).
- **Missing side:** the closest is UP with pads still there, at 5.78 (1.98 above k).
- **Every other part** has at least 1.1 of room below k and at least 3.5 above.

**Caveats:** the only ones are "many parts missing" on `tp_10` and `tp_11` with the 6 parts, which is true there. No photo gets a quality warning.

**Timing:**

| part file | calibration, dev size | calibration, 4000 px | inspection per photo, dev size | inspection per photo, 4000 px |
|---|---|---|---|---|
| 6 parts | 6.5 s | 6.4 s | 36 ms | 74 ms |
| 11 parts | 8.2 s | 16.3 s | 41 ms | 92 ms |

The 5 small passives take most of the 12 MP calibration time, because they aren't shrunk.

## What's thin in this evidence
- **The passives (C5_top, C7, R1, R3_b, R4) have no real missing cases.** Their recall comes only from the colour-matched fakes I made.
- **U4 has a single real missing case** (`tp_12_U4`), plus 2 fakes.
- **It's all one board,** and the photos are mostly synthetic perturbations of the reference. Board #2, or real retaken photos, would be the real test.

## Uncommitted
- `tools/eval.py`
- `tests/test_eval.py` (metric functions plus a 3-photo smoke run)
- `results/eval/` (two summaries plus CSVs)

ROADMAP 2.7 is ticked; it's gitignored, so that change stays local.

Suggested commit: `step 2.7: tools/eval.py (accuracy, separation, caveats, timing), results/eval for CP4`

This is ⛔ **CP4: go / no-go on the CV approach.** It's your call. Should I commit and push 2.7 now, before or after your decision?

---

## 🧑 User

CP4 GO. and commit 2.7

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\DECISIONS.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Fix decision order and commit step 2.7

```
cd "c:\Studies\Projects\pcb-inspector"; $l = [System.Collections.Generic.List[string]](Get-Content -Encoding utf8 DECISIONS.md); $i11 = ($l | Select-String -Pattern '^\| 11 \|').LineNumber - 1; $r = $l[$i11]; $l.RemoveAt($i11); $l.Add($r); [IO.File]::WriteAllLines("$PWD\DECISIONS.md", $l, (New-Object Text.UTF8Encoding $false)); Get-Content -Encoding utf8 DECISIONS.md | Select-Object -Last 3 | ForEach-Object { $_.Substring(0, 40) }; git add tools/eval.py tests/test_eval.py results/eval; git commit -q -m "step 2.7: tools/eval.py (accuracy, separation, caveats, timing), results/eval for CP4" -m "CP4: GO on the classical CV approach." -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git log --oneline -2; git status --short
```

<details><summary>result</summary>

```
| 9 | CP3: spread = standard deviation o
| 10 | Step 2.6: photo-quality rules are
| 11 | CP4: GO on the classical CV appro
warning: in the working copy of 'tests/test_eval.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tools/eval.py', LF will be replaced by CRLF the next time Git touches it
97e95a2 step 2.7: tools/eval.py (accuracy, separation, caveats, timing), results/eval for CP4
daa1e14 step 2.6: cv/inspect.py verdicts + soft photo-quality caveats (edge rule HIGH; brightness, sharpness, many-missing), display ok_green/ok_amber/missing
```

</details>

### 🤖 Claude

I've recorded CP4 as GO and committed step 2.7 as `97e95a2` on `main`. I haven't pushed it; say if you want it pushed.

- **Recorded locally:** DECISIONS.md #11 (the GO decision, the evidence behind it, and that the deep-feature fallback stays parked), plus CP4 ticked in ROADMAP. Both files are gitignored, so these aren't in the commit.

**Phase 2 (the CV core) is finished.** Two things come next:
1. **Export the phase 2 chat log** to `chat_history/`, redacted, as you asked at the end of each phase.
2. **Phase 3, the API.** It starts with **3.1 Schemas** and ⛔ **CP5**, where you review the JSON contract.

Three items are already queued for CP5:
- the calibration status field for background recalibration;
- the "Board recalibrated (settings changed)" message;
- the inspect fields agreed in 2.6.

Should I do the chat-log export first, or plan 3.1?

---

## 🧑 User

push it then chat log and then plan 3.1

**🔧 PowerShell** — Push main and list existing chat logs

```
cd "c:\Studies\Projects\pcb-inspector"; git push origin main 2>&1 | Select-Object -Last 1; Get-ChildItem chat_history | Select-Object Name, Length
```

<details><summary>result</summary>

```
daa1e14..97e95a2  main -> main

Name                  Length
----                  ------
.gitkeep                   0
phase0_claude_code.md  70032
phase1_claude_code.md  80478
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\chat_history\phase1_claude_code.md`

<details><summary>result</summary>

```
1	# Phase 1 — Claude Code session (practice data, CP1; starts with the phase 0 wrap-up)
2	
3	_Exported from the Claude Code session log. Internal reasoning, system context and long tool outputs are trimmed; personal identifiers are redacted._
4	
5	---
6	
7	## 🧑 User
8	
9	add .gitattributes and to fix both the issues
10	yes log it into chat_history/
11	and then make the commit and push
12	
13	**🔧 PowerShell**
14	
15	'''
16	$d = "$env:USERPROFILE\.claude\projects\c--Studies-Projects-pcb-inspector"; Get-ChildItem $d -File | Select-Object Name, Length, LastWriteTime | Format-Table -AutoSize | Out-String -Width 200; $f = Get-ChildItem $d -Filter *.jsonl | Sort-Object LastWriteTime -Descending | Select-Object -First 1; "newest: $($f.Name)"; "email hits: " + (Select-String -Path $f.FullName -Pattern '[redacted]' -SimpleMatch | Measure-Object).Count; "lines: " + (Get-Content $f.FullName | Measure-Object -Line).Lines; Get-Content $f.FullName -TotalCount 3 | ForEach-Object { $_.Substring(0, [Math]::Min(300, $_.Length)) }
17	'''
18	
19	<details><summary>result</summary>
20	
21	'''
22	Name                                       Length LastWriteTime        
23	----                                       ------ -------------        
24	[id].jsonl 949914 11/26/2026 2:07:37 AM
25	
... (35 more lines)
```

</details>

**🔧 Grep**

`^## |^\*\*🔧|^<details|redacted\]|\[id\]|\[email\]|\[user\]`

<details><summary>result</summary>

```
chat_history\phase1_claude_code.md:236

Found 236 total occurrences across 1 file.
```

</details>

**🔧 Grep**

`^## `

<details><summary>result</summary>

```
7:## 🧑 User
221:## 🧑 User
398:## 🧑 User
477:## 🧑 User
548:## What I need from you
562:## Things that look off (per your rule to say so with evidence)
567:## Proposed `labels.json` shape (to settle at ⛔ CP1)
581:## 🧑 User

[Showing results with pagination = limit: 8]
```

</details>

**🔧 Grep**

`\[redacted[^\]]*\]|\[id\]|<email>|\[name\]|Lenovo|USERPROFILE`

<details><summary>result</summary>

```
16:USERPROFILE
16:[redacted]
24:[id]
28:[id]
31:[redacted]
31:[redacted]
31:[id]
32:[id]
33:[id]
41:USERPROFILE
41:[id]
70:Lenovo
70:[id]
75:Lenovo
75:[id]
83:Lenovo
83:[id]
83:USERPROFILE
83:[id]
121:Lenovo

[Showing results with pagination = limit: 20]
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\chat_history\phase1_claude_code.md`

<details><summary>result</summary>

```
185	'''
186	
187	</details>
188	
189	### 🤖 Claude
190	
191	The transcript is written. Your email is redacted, but its first part still shows up inside my own search commands, so I'm patching the export script to remove that too.
192	
193	**🔧 Edit**
194	
195	`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\export_chat.py`
196	
197	<details><summary>result</summary>
198	
199	'''
200	The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\export_chat.py has been updated successfully. (file state is current in your context — no need to Read it back)
201	'''
202	
203	</details>
204	
205	**🔧 PowerShell**
206	
207	'''
208	$sp='C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad'; .\.venv\Scripts\python.exe -I "$sp\export_chat.py" "$env:USERPROFILE\.claude\projects\c--Studies-Projects-pcb-inspector\[id].jsonl" chat_history\phase0_claude_code.md "Phase 0 — Claude Code session (setup)"; "leftovers: " + (Select-String -Path chat_history\phase0_claude_code.md -Pattern '[redacted]|[redacted]|[redacted]|[redacted]' | Measure-Object).Count; Get-Content chat_history\phase0_claude_code.md -Encoding utf8 -TotalCount 30
209	'''
... (15 more lines)
```

</details>

**🔧 Glob**

`*.py`

<details><summary>result</summary>

```
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\inspect_log.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_images.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_labels.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_inpaint.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\export_chat.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\exif_probe.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\debug_shift.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\scale_sweep.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\time_zncc.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_probe.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_variants.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\hist_variants.py.sens.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\tint_probe.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\wb_probe.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\full_timing.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_probe.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_probe.py.seeds.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_seeds.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\calib_stats.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\fusion_probe.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\up_look.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\centre_ring.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\score_dump_core.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\passive_sheet.py
C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\pad_pct.py
... (27 more lines)
```

</details>

### 🤖 Claude

Pushed (`97e95a2`). Now exporting the phase 2 chat log; the export script from earlier phases is still in the scratchpad, so I'm reading it first.

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\export_chat.py`

<details><summary>result</summary>

```
1	"""Turn a Claude Code session .jsonl into a readable, redacted Markdown transcript.
2	
3	Usage: python export_chat.py <session.jsonl> <out.md> <title>
4	"""
5	
6	import json
7	import re
8	import sys
9	
10	EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
11	UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
12	STRIP_TAGS_RE = re.compile(
13	    r"<(system-reminder|ide_opened_file|ide_selection|local-command-caveat)>.*?</\1>", re.S
14	)
15	MAX_RESULT_LINES = 25
16	
17	
18	def redact(text: str) -> str:
19	    text = EMAIL_RE.sub("[email redacted]", text)
20	    text = re.sub(r"(?i)[redacted]|@?[redacted](\\?\.com)?|[redacted]|[redacted]", "[redacted]", text)
21	    return UUID_RE.sub("[id]", text)
22	
23	
24	def clean_user_text(text: str) -> str:
25	    text = STRIP_TAGS_RE.sub("", text)
... (79 more lines)
```

</details>

**🔧 PowerShell** — List user messages in the session log to find where phase 2 starts

```
$f = "$env:USERPROFILE\.claude\projects\c--Studies-Projects-pcb-inspector\[id].jsonl"; .\.venv\Scripts\python.exe -I -c @'
import json, sys, re
n = 0
for line in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(line)
    if r.get("type") != "user" or r.get("isMeta") or r.get("isSidechain"): continue
    c = (r.get("message") or {}).get("content")
    texts = [c] if isinstance(c, str) else [b.get("text", "") for b in (c or []) if b.get("type") == "text"]
    for t in texts:
        t = re.sub(r"<(system-reminder|ide_opened_file|ide_selection)>.*?</\1>", "", t, flags=re.S).strip()
        if t:
            n += 1
            print(n, r.get("timestamp", "")[:16], t[:90].replace("\n", " "))
'@ $f | Select-Object -First 60
```

<details><summary>result</summary>

```
Exit code 1
  File "<string>", line 7
    texts = [c] if isinstance(c, str) else [b.get(text, ") for b in (c or []) if b.get(type) == text]
                                                        ^
SyntaxError: unterminated string literal (detected at line 7)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\list_user_msgs.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\list_user_msgs.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — List user messages to find the phase 2 start

```
$f = "$env:USERPROFILE\.claude\projects\c--Studies-Projects-pcb-inspector\[id].jsonl"; .\.venv\Scripts\python.exe -I "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\list_user_msgs.py" $f | Select-Object -First 45
```

<details><summary>result</summary>

```
Exit code 255
1 2026-11-25T14:21 are the tools installed in the venv correctly?
2 2026-11-25T19:46 <command-name>/model</command-name>             <command-message>model</command-message>  
3 2026-11-25T19:46 <local-command-stdout>Set model to `claude-opus-5-5`</local-command-stdout>
4 2026-11-25T19:47 go through claude.md and lets start from 0.1 from roadmap.md
5 2026-11-25T19:53 1. i have to run the file on my laptop not a demo machine so current version should be fin
6 2026-11-25T20:00 next step 0.2
7 2026-11-25T20:06 1. Yes 2. this is fine 3. keep decisons.md in gitignore just add decisions that i make on 
8 2026-11-25T20:16 i ran the bat file and it works, lets continue with CP0
9 2026-11-25T20:22 1.yes 2. commit 3. test and add later 4. add a contraints.txt
10 2026-11-25T20:30 whats happening on konva.min.js line 54?
11 2026-11-25T20:32 do we need that fucntion then?
12 2026-11-25T20:34 keep it lets end today with one final commit for finishing phase 0
13 2026-11-25T20:37 add .gitattributes and to fix both the issues yes log it into chat_history/ and then make 
14 2026-11-26T07:35 mark everything thats done on the roadmap
15 2026-11-26T08:16 1.1 i have gotten the images, i am sending you the json files for parts and labels so you 
16 2026-11-26T08:23 images and json are in data/dev/test_board_1 and added a complete image Yes, [x, y, width,
17 2026-11-26T08:29 i added the new complete image and also updated the label.json with it. commit and push st
18 2026-11-26T08:32 start with step 1.3
19 2026-11-26T08:36 <pasted_content id="480c"> Have paint_out.py write the entries itself. It already knows wh
20 2026-11-26T09:03 i got the test pictures generated with AI by paste each missing part's crop from your Gemi
21 2026-11-26T09:09 ive added the iimages and updated label.json to /dev. commit step 1.3
22 2026-11-26T09:16 add these notes to CP2 and i added a missing U4 image as well
23 2026-11-26T09:19 change the tag to transplant. then lets start CP1
24 2026-11-26T09:38 1. make a separate calibration.json 2. yes 3.yes keep it 4. not needed this format should 
... (21 more lines)
```

</details>

### 🤖 Claude

Phase 1's log ended at "continue" after the model switch, so phase 2 starts at "i have updated the roadmap.md file…". Running the same exporter from there.

**🔧 PowerShell** — Export phase 2 chat log and check for leftover identifiers

```
cd "c:\Studies\Projects\pcb-inspector"; $sp = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; $f = "$env:USERPROFILE\.claude\projects\c--Studies-Projects-pcb-inspector\[id].jsonl"; .\.venv\Scripts\python.exe -I "$sp\export_chat.py" $f chat_history\phase2_claude_code.md "Phase 2 - Claude Code session (CV core: steps 2.1-2.7, CP2-CP4)" "i have updated the roadmap.md file once go through"; "size: " + (Get-Item chat_history\phase2_claude_code.md).Length; "leftover identifiers: " + (Select-String -Path chat_history\phase2_claude_code.md -Pattern '[redacted]|[redacted]|@[a-z0-9-]+\.(com|org|net)' | Measure-Object).Count; "user turns: " + (Select-String -Path chat_history\phase2_claude_code.md -Pattern '^## 🧑 User' | Measure-Object).Count
```

<details><summary>result</summary>

```
size: 518780
leftover identifiers: 0
user turns: 65
```

</details>

**🔧 Grep**

`This session is being continued|userEmail|Primary Request and Intent`

<details><summary>result</summary>

```
1542:This session is being continued from a previous conversation that ran out of context. The summary below covers the earlier portion of the conversation.
1546:1. Primary Request and Intent:
6441:This session is being continued from a previous conversation that ran out of context. The summary below covers the earlier portion of the conversation.
6445:1. Primary Request and Intent:
```

</details>

### 🤖 Claude

The context summaries from the two compactions were exported as if you had written them. I'll replace them with a one-line note.

**🔧 Edit**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\export_chat.py`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\export_chat.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Re-export phase 2 log, verify redaction, commit and push

```
cd "c:\Studies\Projects\pcb-inspector"; $sp = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; $f = "$env:USERPROFILE\.claude\projects\c--Studies-Projects-pcb-inspector\[id].jsonl"; .\.venv\Scripts\python.exe -I "$sp\export_chat.py" $f chat_history\phase2_claude_code.md "Phase 2 - Claude Code session (CV core: steps 2.1-2.7, CP2-CP4)" "i have updated the roadmap.md file once go through"; "size: " + (Get-Item chat_history\phase2_claude_code.md).Length; "summaries left: " + (Select-String -Path chat_history\phase2_claude_code.md -Pattern 'This session is being continued' | Measure-Object).Count; "leftover identifiers: " + (Select-String -Path chat_history\phase2_claude_code.md -Pattern '[redacted]|[redacted]|@[a-z0-9-]+\.(com|org|net)' | Measure-Object).Count; git add chat_history/phase2_claude_code.md; git commit -q -m "phase 2: chat log" -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git push origin main 2>&1 | Select-Object -Last 1
```

<details><summary>result</summary>

```
Permission for this action was denied by the Claude Code auto mode classifier. Reason: [Sensitive Information Leakage]. If you have other tasks that don't depend on this action, continue working on those. IMPORTANT: You *may* attempt to accomplish this action using other tools that might naturally be used to accomplish this goal, e.g. using head instead of cat. But you *should not* attempt to work around this denial in malicious ways, e.g. do not use your ability to run tests to execute non-test actions. You should only try to work around this restriction in reasonable ways that do not attempt to bypass the intent behind this denial. If you believe this capability is essential to complete the user's request, first try a safer method. Get as much of the rest of the task done as you can, then STOP and explain to the user what you were trying to do and why you need this permission. Let the user decide how to proceed. To allow this type of action in the future, the user can add a permission rule for PowerShell to their settings.
```

</details>

### 🤖 Claude

The permission check blocked that command because it would also commit and push the log to the public repo. I'll just regenerate the file locally and leave publishing to you.

**🔧 PowerShell** — Re-export the phase 2 log locally and check redaction

```
cd "c:\Studies\Projects\pcb-inspector"; $sp = "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; $f = "$env:USERPROFILE\.claude\projects\c--Studies-Projects-pcb-inspector\[id].jsonl"; .\.venv\Scripts\python.exe -I "$sp\export_chat.py" $f chat_history\phase2_claude_code.md "Phase 2 - Claude Code session (CV core: steps 2.1-2.7, CP2-CP4)" "i have updated the roadmap.md file once go through"; "size: " + (Get-Item chat_history\phase2_claude_code.md).Length; "summaries left: " + (Select-String -Path chat_history\phase2_claude_code.md -Pattern 'This session is being continued' | Measure-Object).Count; "email-like strings left: " + (Select-String -Path chat_history\phase2_claude_code.md -Pattern '[redacted]|[redacted]|@[a-z0-9-]+\.(com|org|net)' | Measure-Object).Count
```
