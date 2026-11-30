# Phase 5 - Claude Code session (feature-based alignment, full eval: steps 5.1-5.2, CP9)

_Exported from the Claude Code session log. Internal reasoning, system context and long tool outputs are trimmed; personal identifiers are redacted._

---

## 🧑 User

commit, push and plan 5.1

**🔧 PowerShell** — Commit 4.4.4 and push to main

```
git add app/storage.py tests/test_storage.py static/js/main.js
git commit -m @'
step 4.4.4: empty-state sentence on Set up, strip a board name before falling back to the file name

Co-Authored-By: Claude Opus 5.5 <[email redacted]>
'@
if ($?) { git push origin main }; git status --short
```

<details><summary>result</summary>

```
warning: in the working copy of 'app/storage.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'static/js/main.js', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_storage.py', LF will be replaced by CRLF the next time Git touches it
[main fc8904b] step 4.4.4: empty-state sentence on Set up, strip a board name before falling back to the file name
 3 files changed, 37 insertions(+), 3 deletions(-)
To https://github.com/Anujamk/Task_B_PCB-inspector.git
   14223e0..fc8904b  main -> main
```

</details>

### 🤖 Claude

Pushed as `fc8904b`; Phase 4 is done. To plan 5.1, I'll read the current alignment code and what the locked decisions say about it.

**🔧 Glob**

`cv/**/*.py`

<details><summary>result</summary>

```
cv\__init__.py
cv\io.py
cv\align.py
cv\parked\__init__.py
cv\parked\colour_gains.py
cv\parked\colour_distinct.py
cv\regions.py
cv\score.py
cv\calibrate.py
cv\inspect.py
cv\config.py
```

</details>

**🔧 Grep**

`(?i)align|homograph|ECC|keypoint|ORB|AKAZE|SIFT`

<details><summary>result</summary>

```
No matches found
```

</details>

**🔧 Grep**

`(?i)terms used|resize-only|feature-based|homograph|ECC`

<details><summary>result</summary>

```
15:## Terms used below
16-
17:- **Resize-only alignment** — resize the test photo to the reference size; small camera drift is absorbed by searching a small window around each part. No global warp.
18:- **Feature-based alignment** — match keypoints between test and reference → fit a homography → refine with ECC; falls back to resize-only if the fit looks wrong.
19-- **Core-vs-ring** — at the ZNCC match position, compare the colours of the box's core (middle 60%) with the ring of board just outside the box, in the same photo (other annotated boxes cut out of the ring). A present part's core differs from the board; a missing part's footprint looks like board, so the difference collapses. "Pins locate, centre decides."
20-- **Normalized-drop fusion** — per part, each check (ZNCC, core-vs-ring) has a "present" median and spread from calibration jitter. `drop = (median − score) / max(std, floor)`. MISSING if either check's drop > k, else PRESENT. No decider: either check can flag a part. *(Replaced ZNCC-first fusion with an HSV histogram that could only clear a part, DECISIONS #8. Spread = std of 200 copies, k = 3.8, DECISIONS #9.)*
--
47:- [x] **2.2 `cv/align.py`** — resize-only alignment: resize test to reference size; returns `(img, info{method, status})`.
48-- [x] **2.3 `cv/regions.py`** — per-part scale `s = min(1, 96 / short_side)`, padded crops, full-res ↔ scaled coordinate maps.
49-  *Check:* unit tests for coordinate round-trips.
--
93:- [ ] **5.1 Feature-based alignment** *(only if 4.2 works)* — keypoint matching → homography → ECC refine, resize-only fallback, inlier sanity checks.
94:- ⛔ **CP9:** choose the keypoint detector (ORB/AKAZE/SIFT) with test numbers; feature-based alignment in or out.
95-- [ ] **5.2 Full eval** — all boards, leave-one-board-out; finalize floor/ceiling; save table.
96-- [ ] **5.3 Demo hardening** — Wi-Fi off test; fresh clone → run.bat; 12 MP photos; PNG/JPG; rotated EXIF; different test resolution; timing; wheelhouse (`pip download -r requirements.txt -d wheels/`).
--
109:1. Feature-based alignment → keep resize-only alignment + quality warning
110-2. ~~Inpainted fake-missing margin → keep jitter-only calibration~~ *(no longer in the plan: calibration is jitter-only)*
111-3. Saved-profile list UI → keep single active board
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

**🔧 Grep**

`align|camera_moved|edge|SEARCH|stretch`

<details><summary>result</summary>

```
cv\config.py:14:# --- Alignment (cv/align.py) ------------------------------------------------------
cv\config.py:18:# the resize visibly stretches parts, so the result carries a warning.
cv\config.py:33:# transplants drift up to ~11 px (4 px shift + 0.5 deg rotation near the edge).
cv\config.py:34:SEARCH_TOLERANCE_FRAC = 0.015
cv\config.py:63:# pixels across bin edges (present UP had 0.43 with absolute bins, 0.12 relative).
cv\config.py:132:# HIGH: matches on the edge of their search window mean the camera moved more than
cv\config.py:133:# the tolerance. Fires when edge_count >= max(MIN_PARTS, ceil(MIN_FRAC * n_parts)):
cv\config.py:135:# Dev photos: at most 1 edge match (a missing part); shift 35 px: 4 of 11.
cv\inspect.py:3:Pipeline per photo: align (cv/align.py) -> per part, ZNCC + core-vs-ring on the
cv\inspect.py:18:- ``high`` (camera moved: several parts matched at the edge of their search
cv\inspect.py:22:  missing, photo stretched, a part with a weak check).
cv\inspect.py:29:the inverse of the alignment transform (today only the resize), so the UI draws
cv\inspect.py:30:on the photo it shows and never needs to know about alignment. For a MISSING
cv\inspect.py:45:from cv.align import STATUS_WARNING, AlignInfo, align, map_points
cv\inspect.py:77:    at_edge: bool  # best match on the border of the search window
cv\inspect.py:84:    code: str  # camera_moved | too_dark | too_bright | blurry | many_missing | stretched | unreliable_part
cv\inspect.py:93:    edge_count: int
cv\inspect.py:94:    edge_threshold: int
cv\inspect.py:107:    alignment: AlignInfo
cv\inspect.py:143:    mask is shrunk 1 px so the Laplacian never straddles a box edge.
cv\inspect.py:173:def edge_threshold(n_parts: int) -> int:
cv\inspect.py:180:    if checks.edge_count >= checks.edge_threshold:
cv\inspect.py:181:        out.append(Caveat("camera_moved", HIGH,
cv\inspect.py:182:                          f"Camera position changed ({checks.edge_count} of {n_parts} parts at the edge of their "
cv\inspect.py:197:        out.append(Caveat("stretched", WARNING, info.message))
... (6 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

<details><summary>result</summary>

```
1	"""Inspect a test photo: which named parts are missing, and where.
2	
3	Pipeline per photo: align (cv/align.py) -> per part, ZNCC + core-vs-ring on the
4	scaled crop (cv/score.py) -> normalized drops against the part's calibration
5	(cv/calibrate.py) -> verdict -> photo-quality caveats.
6	
7	**Normalized-drop fusion, no decider**: per part and check,
8	``drop = (median - score) / max(spread, SPREAD_FLOOR)``; MISSING if either
9	check's drop > k (DROP_K, chosen at CP3). Either check can flag a part: ZNCC
10	catches a changed pattern, core-vs-ring catches a body that vanished while its
11	pins (which carry most of the ZNCC structure) stayed. ``trigger`` records which.
12	
13	**Every photo gets OK or MISSING, with every part's result** (DECISIONS #10).
14	A missed part is the expensive error, so a MISSING always counts, also for a
15	part flagged unreliable at calibration. Photo-quality problems never change a
16	verdict; they add **caveats**:
17	
18	- ``high`` (camera moved: several parts matched at the edge of their search
19	  area): results may be wrong; ``results_trustworthy`` is False and the UI shows
20	  an amber banner with muted/dashed boxes.
21	- ``warning`` (much darker/brighter or blurrier than the reference, many parts
22	  missing, photo stretched, a part with a weak check).
23	
24	``display`` is ``ok_green`` only for an OK with no caveat at all, ``ok_amber``
25	for an OK with any caveat, ``missing`` otherwise: never a plain green OK that
... (35 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

<details><summary>result</summary>

```
200	
201	def display_of(verdict: str, caveats: list[Caveat]) -> str:
202	    if verdict == MISSING:
203	        return DISPLAY_MISSING
204	    return DISPLAY_OK_AMBER if caveats else DISPLAY_OK_GREEN
205	
206	
207	# --- Inspector --------------------------------------------------------------------------
208	
209	class Inspector:
210	    """One board, ready to inspect photos: part models and reference board stats prepared once."""
211	
212	    def __init__(self, reference: np.ndarray, parts: PartsFile, calibration: Calibration,
213	                 k: float | None = None) -> None:
214	        self.k = config.DROP_K if k is None else k
215	        if self.k is None:
216	            raise ValueError("DROP_K is not set (chosen at CP3)")
217	        if not is_current(calibration):
218	            raise StaleCalibrationError("Board recalibrated (settings changed)")
219	        if {p.name for p in parts.parts} != set(calibration.parts):
220	            raise StaleCalibrationError("Board recalibrated (parts changed)")
221	        self.reference = reference
222	        self.calibration = calibration
223	        self.models = prepare_parts(reference, make_regions(parts))
224	        self.mask = board_mask(reference.shape, [p.box for p in parts.parts])
... (42 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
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
26	# fine pin pitch of UP aliased and a present-but-shifted UP scored only 0.57;
27	# at 96 every present part stays >= 0.90, for ~19 ms per 12 MP photo (6 parts).
28	TARGET_SHORT_SIDE = 96
29	
30	# How far a part may have drifted and still be found, as a fraction of the
31	# reference's long side (1.5% = 19 px at 1264 px, 60 px at 4000 px), so the
32	# same camera wobble is covered at any photo resolution. Evidence: the dev
33	# transplants drift up to ~11 px (4 px shift + 0.5 deg rotation near the edge).
34	SEARCH_TOLERANCE_FRAC = 0.015
... (5 more lines)
```

</details>

**🔧 PowerShell** — List dev data, tools, and OpenCV feature support

```
Get-ChildItem data\dev -Directory | Select-Object Name; Get-ChildItem data -Directory | Select-Object Name; Get-ChildItem tools | Select-Object Name; .venv\Scripts\python.exe -c "import cv2; print(cv2.__version__); print(hasattr(cv2,'SIFT_create'), hasattr(cv2,'AKAZE_create'), hasattr(cv2,'findTransformECC'), hasattr(cv2,'USAC_MAGSAC'))"
```

**🔧 Grep**

`(?i)align|shift|camera|tolerance|homograph`

<details><summary>result</summary>

```
5.1.0
True False True True
Name                  
----                  
test_board_1          
dev                   
__pycache__           
.gitkeep              
calib_dump.py         
eval.py               
make_colour_matched.py
normalized_drop.py    
score_dump.py         
spread_experiment.py
```

</details>

<details><summary>result</summary>

```
53:               "target_short_side": 96, "search_tolerance_frac": 0.015,
54:               "jitter": {"shift_frac": 0.4, "rot_deg": 0.5, "brightness": 0.15,
87:| `caveats[]` | `{code, severity, message}`; `severity` is `high` (`camera_moved`) or `warning` (`too_dark`, `too_bright`, `blurry`, `many_missing`, `stretched`, `unreliable_part`). `message` is plain English and says what to do. |
89:| `parts[]` | `name`, `verdict` (`PRESENT`/`MISSING`), `expected_box` and `matched_box` (`[x, y, w, h]` in **test-photo pixels**: the reference box through the inverse alignment transform), `offset` (matched − expected centre, test-photo px), `zncc`, `core`, `zncc_drop`, `core_drop`, `k`, `trigger` (`zncc`/`core`/`both`/null), `at_edge`, `reliable`, `warnings`. |
100:  "complete_02.webp": {"missing": [], "source": "perturbed", "seed": 200, "rot": 0.15, "shift": [-3.8, -2.6]},
101:  "tp_07_U2_D3.webp": {"missing": ["U2", "D3"], "source": "transplant", "seed": 106, "rot": 0.48, "shift": [-3.0, -0.3]}
109:| `source` | How the image was made, so the eval can report each group separately: `gemini` (AI-edited with parts removed), `perturbed` (complete board, camera/lighting change only), `transplant` (Gemini missing-part crops pasted into the reference, colour-matched with soft edges, then perturbed). |
110:| `seed`, `rot`, `shift` | Optional, for reproducing generated images: random seed, rotation in degrees, `[dx, dy]` shift in pixels. Not used by the eval. |
267:      "alignment": {
325:      "alignment": {
381:          "code": "camera_moved",
383:          "message": "Camera position changed (3 of 6 parts at the edge of their search area). These results may be wrong. Retake the photo from the reference position."
397:      "alignment": {
```

</details>

### 🤖 Claude

Before planning the detector comparison, I need to know which detectors this OpenCV build has. It's 5.1, which moved some of them.

**🔧 PowerShell** — Check which keypoint detectors OpenCV provides

```
.venv\Scripts\python.exe -c "import cv2; print([n for n in ('ORB_create','SIFT_create','AKAZE_create','KAZE_create','BRISK_create','ORB','SIFT','AKAZE','BRISK') if hasattr(cv2,n)]); print(hasattr(cv2,'xfeatures2d')); print(cv2.getBuildInformation().split('opencv_contrib')[0][-1:] if False else ''); import re; b=cv2.getBuildInformation(); print(re.search(r'To be built:.*', b).group(0))"; Get-Content requirements.txt
```

<details><summary>result</summary>

```
['ORB_create', 'SIFT_create', 'ORB', 'SIFT']
False

To be built:                 calib core dnn features flann geometry highgui imgcodecs imgproc objdetect photo ptcloud python3 stereo stitching video videoio
fastapi==0.165.0
uvicorn==0.54.0
pydantic==2.14.4
python-multipart==0.0.34
numpy==2.5.5
opencv-python-headless==5.1.0.95
pytest==9.2.0
httpx==0.29.0
```

</details>

### 🤖 Claude

## Plan: 5.1 Feature-based alignment (leads to ⛔ CP9)

**Why it matters.** Today a test photo is only resized to the reference size. The search around each part then absorbs up to 1.5% of drift, about 19 px on board #1. Anything larger sets off `camera_moved`, and a photo framed differently (closer, further, cropped, tilted) gets stretched into the wrong place. Feature-based alignment would warp the photo onto the reference first, so a hand-held or re-framed photo still lines up. The demo uses unseen photos, so that is where it would pay off.

**One finding first.** This OpenCV build (5.1, headless) has only **ORB and SIFT**. AKAZE moved out of the main package in OpenCV 5, so testing it would mean a new dependency. I suggest comparing ORB and SIFT only (question 3).

### 5.1.1 Experiment, then ⛔ CP9
- A new [tools/align_experiment.py](tools/align_experiment.py) builds warped copies of the dev photos from known transforms, so the true answer is known exactly:
  - shift up to 15% of the width;
  - rotation up to 10°;
  - zoom 0.8–1.25×;
  - tilt (perspective) up to about 10°;
  - crop or extra margin;
  - all at 1264 px and at 12 MP.
- It then runs, for ORB and for SIFT, each with and without an ECC refinement step:
  1. detect keypoints at a working size of about 1000 px on the long side (the reference's keypoints are computed once per board);
  2. keep matches that pass the ratio test;
  3. fit a homography with MAGSAC (OpenCV's robust fitting method);
  4. optionally refine it with ECC.
- **Numbers reported:**
  - how far the photo's corners land from where they should be (px);
  - success rate and inlier counts;
  - time per photo;
  - the end-to-end verdicts against the labels, so a fix in alignment can't silently cost accuracy.
- **Two control groups:**
  - **unmoved photos:** the 18 normal dev photos must stay 18/18, and their drops must not get worse;
  - **wrong photos:** the different-layout Gemini photos and a different board must be *rejected* (fall back to resize-only), not warped confidently into a wrong answer.
- **At CP9 you choose:** the detector, whether ECC is worth its time, the rejection thresholds, and whether feature-based alignment goes in at all. If it doesn't, the roadmap fallback is to keep resize-only plus the warning.

### 5.1.2 Put it into `cv/align.py`, behind the same `align(ref, test)` function
- **Order:** feature fit, then sanity checks, then optional ECC, then warp onto the reference grid. If any check fails, use resize-only exactly as today.
- **Sanity checks:**
  - a minimum number of inliers and a minimum inlier share;
  - zoom within 0.5–2×;
  - small perspective terms;
  - no mirroring;
  - the photo's outline maps to a convex shape covering most of the reference.
- Every threshold lives in `cv/config.py`, and the docstrings explain the why.
- **Unit tests:** known warps are recovered within a set number of px; identity stays identity; noise and a different board fall back.

### 5.1.3 Wire it through the app
- `cv/inspect.py` already turns boxes back into test-photo pixels with the inverse matrix, so the boxes on the photo work unchanged.
- **Checks:**
  - the eval on all dev photos;
  - a browser check that boxes land on the parts in a warped 12 MP photo;
  - timing.

### Open questions
1. **When alignment falls back,** should the photo get a new warning caveat `alignment_fallback` ("Couldn't line the photo up with the reference; checked as taken.")? It's a small addition to the API contract, which needs your OK. Without it, the only trace is `alignment.status = "warning"`, which the UI doesn't show.
2. **A part outside the photo after alignment** (the photo is cropped tighter than the reference) can't be scored meaningfully. Options:
   - **(a)** reuse the existing high-severity `camera_moved` caveat with a message naming those parts (no contract change; my recommendation);
   - **(b)** add a new code `part_out_of_view`.
3. **Detectors:** compare ORB and SIFT only, and skip AKAZE (it would need a new package)?
4. **Real photos:** can you take 6–10 photos of a real board with deliberate camera moves (shifted, rotated, closer, tilted), plus 2–3 with a part removed? Synthetic warps show the maths works. Real photos also bring parallax on tall parts and lighting changes, which synthetic warps don't. Without them, CP9 rests on synthetic data only, and I'd record that as a limitation.

---

## 🧑 User

i just want you to implement homography for now 1. yes 2. a 4. cant get real photos

---

_[Context compacted here: the automatic summary is omitted.]_

### 🤖 Claude

Understood: homography only (no ECC, no full CP9 experiment), `alignment_fallback` caveat approved, parts out of view reuse `camera_moved`, synthetic tests only. Reading the current code first.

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

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

<details><summary>result</summary>

```
1	"""Inspect a test photo: which named parts are missing, and where.
2	
3	Pipeline per photo: align (cv/align.py) -> per part, ZNCC + core-vs-ring on the
4	scaled crop (cv/score.py) -> normalized drops against the part's calibration
5	(cv/calibrate.py) -> verdict -> photo-quality caveats.
6	
7	**Normalized-drop fusion, no decider**: per part and check,
8	``drop = (median - score) / max(spread, SPREAD_FLOOR)``; MISSING if either
9	check's drop > k (DROP_K, chosen at CP3). Either check can flag a part: ZNCC
10	catches a changed pattern, core-vs-ring catches a body that vanished while its
11	pins (which carry most of the ZNCC structure) stayed. ``trigger`` records which.
12	
13	**Every photo gets OK or MISSING, with every part's result** (DECISIONS #10).
14	A missed part is the expensive error, so a MISSING always counts, also for a
15	part flagged unreliable at calibration. Photo-quality problems never change a
16	verdict; they add **caveats**:
17	
18	- ``high`` (camera moved: several parts matched at the edge of their search
19	  area): results may be wrong; ``results_trustworthy`` is False and the UI shows
20	  an amber banner with muted/dashed boxes.
21	- ``warning`` (much darker/brighter or blurrier than the reference, many parts
22	  missing, photo stretched, a part with a weak check).
23	
24	``display`` is ``ok_green`` only for an OK with no caveat at all, ``ok_amber``
25	for an OK with any caveat, ``missing`` otherwise: never a plain green OK that
... (241 more lines)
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
... (201 more lines)
```

</details>

**🔧 Glob**

`tests/test_*.py`

<details><summary>result</summary>

```
tests\test_io.py
tests\test_align.py
tests\test_regions.py
tests\test_parked.py
tests\test_calibrate.py
tests\test_score.py
tests\test_inspect.py
tests\test_eval.py
tests\test_schemas.py
tests\test_calibration_jobs.py
tests\test_api.py
tests\test_storage.py
```

</details>

**🔧 Grep**

`camera_moved|stretched|alignment|caveat`

<details><summary>result</summary>

```
app\main.py:220:        """1-3 test photos of the same board; per photo: verdict, caveats and every part's result."""
app\schemas.py:174:    results_trustworthy: bool = Field(description="false on a HIGH caveat: amber banner, muted boxes, never green")
app\schemas.py:176:    caveats: list[CaveatOut]
app\schemas.py:178:    alignment: AlignmentOut
app\schemas.py:182:    @field_validator("caveats")
app\schemas.py:185:        """HIGH caveats first, so the banner can show caveats[0]."""
app\schemas.py:196:def caveat_out(c: Caveat) -> CaveatOut:
app\schemas.py:209:    a = res.alignment
app\schemas.py:213:        caveats=[caveat_out(x) for x in res.caveats],
app\schemas.py:216:        alignment=AlignmentOut(method=a.method, status=a.status, message=a.message),
static\js\canvas.js:4:// image_size and display.jpg is stretched onto it (see geometry.js). The whole
static\js\geometry.js:7://   coordinates ARE image px; display.jpg is just stretched onto that node.
static\js\geometry.js:114: * alignment can poke past the edge; null when nothing of it is inside.
static\js\results.js:2:// verdict block, warning banner (if any caveats), photo with boxes, file name,
static\js\results.js:20:// A drawn cross for missing parts: white halo under a red line, stretched over the box.
static\js\results.js:51:/** Amber banner, one line per caveat, high severity first (the API already sorts them). */
static\js\results.js:52:function caveatBanner(photo) {
static\js\results.js:53:  if (!photo.caveats.length) return null;
static\js\results.js:58:  for (const c of photo.caveats) {
static\js\results.js:316:  const banner = caveatBanner(photo);
tests\test_align.py:1:"""Tests for cv/align.py (resize-only alignment)."""
tests\test_inspect.py:1:"""Tests for cv/inspect.py: verdicts, boxes in test-photo px, photo-quality caveats, stale calibration."""
tests\test_inspect.py:35:QUALITY_CODES = {"camera_moved", "too_dark", "too_bright", "blurry"}
tests\test_inspect.py:93:    return {c.code for c in res.caveats}
tests\test_inspect.py:120:def test_tp_11_with_6_parts_is_missing_with_many_missing_caveat(inspector) -> None:
... (24 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tests\test_align.py`

<details><summary>result</summary>

```
1	"""Tests for cv/align.py (resize-only alignment)."""
2	
3	from __future__ import annotations
4	
5	import json
6	from pathlib import Path
7	
8	import cv2
9	import numpy as np
10	import pytest
11	
12	from cv.align import STATUS_OK, STATUS_WARNING, align, map_points
13	from cv.io import load_image
14	
15	DEV_DIR = Path(__file__).resolve().parent.parent / "data" / "dev"
16	
17	
18	def board(w: int, h: int) -> np.ndarray:
19	    """Synthetic 'board': gradient plus a white marker block at 25%/25% of the size."""
20	    img = np.zeros((h, w, 3), np.uint8)
21	    img[:, :, 1] = np.linspace(40, 200, w, dtype=np.uint8)[None, :]
22	    img[h // 4:h // 4 + max(2, h // 10), w // 4:w // 4 + max(2, w // 10)] = 255
23	    return img
24	
25	
... (64 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

<details><summary>result</summary>

```
1	"""Tests for cv/inspect.py: verdicts, boxes in test-photo px, photo-quality caveats, stale calibration."""
2	
3	from __future__ import annotations
4	
5	import dataclasses
6	import json
7	from pathlib import Path
8	
9	import cv2
10	import numpy as np
11	import pytest
12	
13	from cv import config
14	from cv.calibrate import StaleCalibrationError, calibrate
15	from cv.inspect import (
16	    DISPLAY_MISSING,
17	    DISPLAY_OK_AMBER,
18	    DISPLAY_OK_GREEN,
19	    HIGH,
20	    MISSING,
21	    OK,
22	    PRESENT,
23	    Inspector,
24	    inspect_photos,
25	)
... (278 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

<details><summary>result</summary>

```
130	
131	# --- Inspect --------------------------------------------------------------------------------
132	
133	class CaveatOut(BaseModel):
134	    code: str
135	    severity: Literal["high", "warning"]
136	    message: str
137	
138	
139	class ChecksOut(BaseModel):
140	    edge_count: int
141	    edge_threshold: int
142	    brightness_ratio: float
143	    sharpness_ratio: float
144	
145	
146	class AlignmentOut(BaseModel):
147	    method: str
148	    status: Literal["ok", "warning", "failed"]
149	    message: str
150	
151	
152	class PartResultOut(BaseModel):
153	    name: str
154	    verdict: Literal["PRESENT", "MISSING"]
... (65 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\score.py`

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
... (288 more lines)
```

</details>

**🔧 Grep**

`Inspector\(|align\(|from cv.align`

<details><summary>result</summary>

```
app\calibration_jobs.py:154:        insp = Inspector(self.store.reference(pid), self.store.parts(pid), cal)
cv\align.py:48:def align(ref: np.ndarray, test: np.ndarray) -> tuple[np.ndarray | None, AlignInfo]:
cv\inspect.py:45:from cv.align import STATUS_WARNING, AlignInfo, align, map_points
cv\inspect.py:229:        aligned, info = align(self.reference, photo)
tests\test_align.py:12:from cv.align import STATUS_OK, STATUS_WARNING, align, map_points
tests\test_align.py:29:    out, info = align(ref, test)
tests\test_align.py:40:    out, info = align(ref, test)
tests\test_align.py:48:    _, info = align(ref, test)
tests\test_align.py:54:    out, _ = align(ref, test)
tests\test_align.py:61:    _, info = align(board(400, 300), board(804, 600))  # 0.5% wider
tests\test_align.py:67:    out, info = align(ref, board(840, 600))  # 5% wider
tests\test_align.py:75:    out, info = align(ref, board(300, 400))
tests\test_align.py:86:            out, info = align(ref, load_image(folder / name).image)
tests\test_eval.py:49:    rows, results = ev.run_photos(Inspector(ref, parts, calibrate(ref, parts)), parts, photos)
tests\test_inspect.py:66:    return Inspector(reference, parts, cal)
tests\test_inspect.py:71:    return Inspector(reference, parts11, calibrate(reference, parts11))
tests\test_inspect.py:128:    res = Inspector(reference, two, calibrate(reference, two)).inspect(
tests\test_inspect.py:165:    res = Inspector(reference, three, calibrate(reference, three)).inspect(
tests\test_inspect.py:266:        Inspector(reference, parts, stale)
tests\test_inspect.py:272:        Inspector(reference, fewer, cal)
tests\test_inspect.py:277:    res = Inspector(reference, parts, dataclasses.replace(cal, parts={**cal.parts, "D3": weak})).inspect(reference)
tests\test_inspect.py:284:    insp = Inspector(reference, parts, dataclasses.replace(cal, parts={**cal.parts, "UP": weak}))
tests\test_schemas.py:36:    return ref, parts, cal, Inspector(ref, parts, cal)
tools\calib_dump.py:29:from cv.align import align  # noqa: E402
tools\calib_dump.py:111:        test, _ = align(reference, load_image(path).image)
... (9 more lines)
```

</details>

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
13	- **crop**: the search window grown by the ring width (plus 2 scaled px), clipped
14	  to the image: every pixel either check can look at, wherever the match lands.
15	
16	The crop is shrunk **once** by the part's scale ``s = min(1, TARGET_SHORT_SIDE /
17	short_side)`` (target 96 px, see cv/config.py) with ``INTER_AREA``. Everything
18	then happens on that small crop: the ZNCC search (window slice), core-vs-ring
19	(core and ring slices), and calibration's jitter. Scaling first is what makes
20	calibration fast at 12 MP (UP's crop: 2.6 MP full-res, ~20 k px scaled), and
21	reference, calibration and test photos all go through exactly the same
22	resampling. The template is cut *out of the scaled reference crop* rather than
23	resized on its own, so template and window share exactly the same scale.
24	
25	Coordinates use the edge convention: full-res ``X`` maps to scaled crop
... (227 more lines)
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\align.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Quick probe on the dev photos and synthetic warps before touching tests:

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_align.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_align.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run alignment probe for SIFT and ORB

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_align.py"; Get-ChildItem data\dev\test_board_1 -Name
```

<details><summary>result</summary>

```
== sift
  dev: max corner move 9.3px, 211 ms
  shift 60,-40   refere homography inl=2152 err=  0.03px  184ms 
  shift 60,-40   tp_09_ homography inl=1863 err=  6.21px  187ms 
  rot 5          refere homography inl=2370 err=  0.07px  191ms 
  rot 5          tp_09_ homography inl=1844 err=  6.68px  188ms 
  rot 10         refere homography inl=2391 err=  0.07px  194ms 
  rot 10         tp_09_ homography inl=1801 err=  6.95px  200ms 
  zoom 1.2       refere homography inl=1781 err=  0.10px  192ms 
  zoom 1.2       tp_09_ homography inl=1388 err=  5.79px  194ms 
  zoom 0.8       refere homography inl=2167 err=  0.13px  203ms 
  zoom 0.8       tp_09_ homography inl=1851 err=  7.19px  191ms 
  tilt 0.15      refere homography inl=2184 err=  0.07px  196ms 
  tilt 0.15      tp_09_ homography inl=1694 err=  6.15px  183ms 
  mix            refere homography inl=1900 err=  0.08px  183ms 
  mix            tp_09_ homography inl=1540 err=  5.84px  193ms 
  12MP: homography 213 ms
  gemini missing_L1_U2.webp homography 2609 
  gemini missing_UP_Y1_D3_lighting_changes.webp homography 2278 
  gemini missing_Y1_D3.webp homography 2598 
  noise resize only 0 matching features
  mirrored resize only 9 consistent matches
== orb
  dev: max corner move 9.0px, 82 ms
  shift 60,-40   refere homography inl=1982 err=  0.22px   59ms 
... (41 more lines)
```

</details>

### 🤖 Claude

Both detectors recover known warps; SIFT is more precise (≤0.13 px vs ≤0.39 px), ORB is ~3× faster. Now the test suite:

**🔧 PowerShell** — Run the full pytest suite

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q -x --no-header -p no:cacheprovider 2>&1 | Select-Object -Last 30
```

<details><summary>result</summary>

```
Exit code 1
F
================================== FAILURES ===================================
_______________________ test_same_size_is_identity_copy _______________________

    def test_same_size_is_identity_copy() -> None:
        ref = board(400, 300)
        test = board(400, 300)
        out, info = align(ref, test)
>       assert info.status == STATUS_OK and info.method == "resize" and info.message == ""
E       AssertionError: assert ('warning' == 'ok'
E         
E         - ok
E         + warning)

tests\test_align.py:30: AssertionError
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Studies\Projects\pcb-inspector\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_align.py::test_same_size_is_identity_copy - AssertionError:...
!!!!!!!!!!!!!!!!!!!!!!!!!! stopping after 1 failures !!!!!!!!!!!!!!!!!!!!!!!!!!
... (1 more lines)
```

</details>

### 🤖 Claude

Expected: those tests target resize-only. Running the rest first to see the real impact on verdicts:

**🔧 PowerShell** — Run pytest without the alignment tests

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q --no-header -p no:cacheprovider --deselect tests/test_align.py 2>&1 | Select-Object -Last 30
```

<details><summary>result</summary>

```
Exit code 1
        (lambda r: gain(r, 0.6), "too_dark"),
        (lambda r: gain(r, 1.4), "too_bright"),
        (lambda r: blur(r, 3), "blurry"),
        (lambda r: blur(r, 6), "many_missing"),
    ])
    def test_verdicts_identical_with_and_without_the_caveat(inspector11, reference, monkeypatch, make, code) -> None:
        photo = make(reference)
        with_cav = inspector11.inspect(photo)
        assert code in codes(with_cav)
        no_caveats(monkeypatch)
        without = inspector11.inspect(photo)
>       assert code not in codes(without)
E       AssertionError: assert 'camera_moved' not in {'camera_moved'}
E        +  where {'camera_moved'} = codes(PhotoResult(verdict='OK', missing=(), display='ok_amber', results_trustworthy=False, caveats=(Caveat(code='camera_move...p=-0.7240678606746216, k=3.8, trigger=None, at_edge=False, reliable=True, warnings=())), elapsed_ms=264.58840002305806))

tests\test_inspect.py:257: AssertionError
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Studies\Projects\pcb-inspector\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_api.py::test_half_size_photo_gets_half_size_boxes - Asserti...
... (6 more lines)
```

</details>

### 🤖 Claude

Six failures; let me see the details of the ones that aren't plainly "drift is now corrected".

**🔧 PowerShell** — Show details of three failing tests

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q --no-header -p no:cacheprovider "tests/test_api.py::test_half_size_photo_gets_half_size_boxes" "tests/test_inspect.py::test_one_missing_part_of_three_at_the_edge_does_not_fire" "tests/test_inspect.py::test_sharpness_is_independent_of_brightness" 2>&1 | Select-String -Pattern "^E |assert|Error" | Select-Object -First 30
```

<details><summary>result</summary>

```
Exit code 1
        assert p["image_size"] == [632, 424] and p["verdict"] == "OK"
>           assert all(abs(a - b / 2) <= 1 for a, b in zip(part["expected_box"], ref["box"])), part["name"]
E           AssertionError: UP
E           assert False
E            +  where False = all(<generator object test_half_size_photo_gets_half_size_boxes.<locals>.<genexpr> at 
0x000002AAACFD48B0>)
tests\test_api.py:214: AssertionError
        assert res.missing == ("UP",)
>       assert res.checks.edge_count == 1 and res.checks.edge_threshold == 2
E       AssertionError: assert (0 == 1)
E        +  where 0 = Checks(edge_count=0, edge_threshold=2, brightness_ratio=0.9891304347826086, 
sharpness_ratio=0.21731130829297543).edge_count
E        +    where Checks(edge_count=0, edge_threshold=2, brightness_ratio=0.9891304347826086, 
sharpness_ratio=0.21731130829297543) = PhotoResult(verdict='MISSING', missing=('UP',), display='missing', 
results_trustworthy=True, caveats=(), checks=Checks..._drop=-0.6837365108473, k=3.8, trigger=None, at_edge=False, 
reliable=True, warnings=())), elapsed_ms=347.5601999089122).checks
tests\test_inspect.py:168: AssertionError
>       assert inspector11.inspect(gain(reference, g)).checks.sharpness_ratio >= 0.7
E       AssertionError: assert 0.6567874433972624 >= 0.7
E        +  where 0.6567874433972624 = Checks(edge_count=0, edge_threshold=4, brightness_ratio=1.4, 
sharpness_ratio=0.6567874433972624).sharpness_ratio
E        +    where Checks(edge_count=0, edge_threshold=4, brightness_ratio=1.4, sharpness_ratio=0.6567874433972624) = 
PhotoResult(verdict='MISSING', missing=('R1',), display='missing', results_trustworthy=True, 
caveats=(Caveat(code='too...op=-1.029459491998783, k=3.8, trigger=None, at_edge=False, reliable=True, warnings=())), 
... (14 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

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
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 PowerShell** — Re-run pytest without alignment tests

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q --no-header -p no:cacheprovider --deselect tests/test_align.py 2>&1 | Select-Object -Last 12
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
tests\test_inspect.py:257: AssertionError
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Studies\Projects\pcb-inspector\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/test_inspect.py::test_shift_beyond_tolerance_fires_high_but_keeps_verdicts
FAILED tests/test_inspect.py::test_verdicts_identical_with_and_without_the_caveat[<lambda>-camera_moved]
2 failed, 212 passed, 10 deselected, 1 warning in 83.00s (0:01:22)
```

</details>

### 🤖 Claude

Only the two "shift 35 px" tests fail now, and that's the intended change: the shift is corrected, and the part whose right edge leaves the frame is named as out of view. Checking that:

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_shift.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_shift.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Probe shifted and stretched photos

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_shift.py"
```

<details><summary>result</summary>

```
parts.json [('UP', (64, 186, 342, 348)), ('U4', (864, 20, 372, 264)), ('U2', (318, 596, 194, 200)), ('L1', (592, 42, 178, 164)), ('Y1', (619, 268, 226, 98)), ('D3', (630, 646, 196, 84))]
parts_experiment.json [('UP', (64, 186, 342, 348)), ('U4', (864, 20, 372, 264)), ('U2', (318, 596, 194, 200)), ('L1', (592, 42, 178, 164)), ('Y1', (619, 268, 226, 98)), ('D3', (630, 646, 196, 84)), ('C5_top', (467, 83, 35, 92)), ('C7', (480, 255, 68, 26)), ('R1', (480, 391, 68, 26)), ('R3_b', (480, 436, 68, 26)), ('R4', (271, 72, 28, 68))]
35 homography OK () [('camera_moved', 'Part of the board is outside this photo (U4). Results for that part may be wrong. Retake the photo with the whole board in view.')] Checks(edge_count=0, edge_threshold=4, brightness_ratio=1.0, sharpness_ratio=1.0072231068362543)
-35 homography OK () [] Checks(edge_count=0, edge_threshold=4, brightness_ratio=1.0, sharpness_ratio=0.9905049513264904)
stretch AlignInfo(method='resize', status='warning', message="Couldn't line the photo up with the reference (the fit squashes one direction); checked as taken. Photo has a different shape than the reference (1264x1102 vs 1264x848, 23% aspect difference); it was stretched to fit, so results may be off.", test_size=(1264, 1102), ref_size=(1264, 848), inliers=0, fallback_reason='the fit squashes one direction', stretched='Photo has a different shape than the reference (1264x1102 vs 1264x848, 23% aspect difference); it was stretched to fit, so results may be off.') ['alignment_fallback', 'stretched']
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_align.py`

**🔧 PowerShell** — Run the alignment tests

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q --no-header -p no:cacheprovider tests/test_align.py 2>&1 | Select-Object -Last 25
```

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
................................................                         [100%]
48 passed in 9.44s
```

</details>

### 🤖 Claude

48/48. Now test_inspect: the edge-rule tests become explicitly resize-only (the edge rule is the safety net when alignment falls back), and new tests cover inspect with a homography.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now end-to-end inspect tests on camera-moved copies of every labelled dev photo:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_inspect.py`

**🔧 PowerShell** — Run inspect tests

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q --no-header -p no:cacheprovider tests/test_inspect.py 2>&1 | Select-String -Pattern "^E  |passed|failed|FAILED" | Select-Object -First 40
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
90 passed in 50.72s
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_eval.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_eval.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Compare resize-only vs SIFT vs ORB under camera moves

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_eval.py"
```

<details><summary>result</summary>

```
40 photos x 11 parts; cells: photos fully right / part errors (FP+FN) / HIGH caveat photos / mean ms
move                                      resize                        sift                         orb
none                          40/40 / 0 / 0 / 44         40/40 / 0 / 0 / 233         40/40 / 0 / 0 / 106
shift 25,15                 0/40 / 364 / 40 / 43         40/40 / 0 / 0 / 235         40/40 / 0 / 0 / 103
rot 3                       0/40 / 368 / 12 / 38        39/40 / 1 / 31 / 259        39/40 / 1 / 31 / 104
rot 8, zoom .85             0/40 / 387 / 30 / 40         40/40 / 0 / 0 / 225         40/40 / 0 / 0 / 113
zoom .8                     0/40 / 387 / 39 / 40         40/40 / 0 / 0 / 223         40/40 / 0 / 0 / 100
tilt .12, zoom .9           0/40 / 387 / 40 / 39         40/40 / 0 / 0 / 214          40/40 / 0 / 0 / 96
```

</details>

**🔧 PowerShell** — Show the one wrong photo under rotation 3

```
cd c:\Studies\Projects\pcb-inspector; $code = @'
exec(open(r"C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_eval.py").read().split("moves = ")[0])
for (img, miss), (p, _) in zip(imgs, DEV):
    r = insps["sift"].inspect(camera_move(img, ang=3)[0])
    if set(r.missing) != miss: print(p.name, "got", r.missing, "want", miss, [c.message for c in r.caveats if c.severity == "high"])
'@; $code | .venv\Scripts\python.exe -
```

<details><summary>result</summary>

```
Exit code 1
Traceback (most recent call last):
  File "<stdin>", line 2, in <module>
NameError: name 'imgs' is not defined
```

</details>

**🔧 PowerShell** — Show the one wrong photo under rotation 3

```
cd c:\Studies\Projects\pcb-inspector; $code = @'
src = open(r"C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\probe_eval.py").read()
exec(src.split("moves = ")[0] + "\nimgs = [(load_image(p).image, set(l['missing'])) for p, l in DEV]\n")
for (img, miss), (p, _) in zip(imgs, DEV):
    r = insps["sift"].inspect(camera_move(img, ang=3)[0])
    if set(r.missing) != miss: print(p.name, "got", r.missing, "want", miss, [c.message for c in r.caveats if c.severity == "high"])
'@; $code | .venv\Scripts\python.exe -
```

<details><summary>result</summary>

```
tp_05_D3.webp got ('U4', 'D3') want {'D3'} ['Part of the board is outside this photo (U4). Results for that part may be wrong. Retake the photo with the whole board in view.']
```

</details>

### 🤖 Claude

The single error is U4 partly rotated out of the frame, and the HIGH caveat names it, as designed. Full suite now:

**🔧 PowerShell** — Run the full pytest suite

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q --no-header -p no:cacheprovider 2>&1 | Select-Object -Last 4
```

<details><summary>result</summary>

```
from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
301 passed, 1 warning in 133.99s (0:02:13)
```

</details>

### 🤖 Claude

301 passed. Now docs, then the browser checks. Finding the places that describe alignment and caveats:

**🔧 Grep**

`resize-only|Resize-only|camera_moved|stretched|alignment`

<details><summary>result</summary>

```
AI_COLLAB.md:158:AI suggested: a photo-quality warning made of three signs (alignment warning, several parts matched at the edge of their search window, low median ZNCC across parts). Then a hard NOT_INSPECTED verdict when the camera had clearly moved.
ARCHITECTURE.md:87:| `caveats[]` | `{code, severity, message}`; `severity` is `high` (`camera_moved`) or `warning` (`too_dark`, `too_bright`, `blurry`, `many_missing`, `stretched`, `unreliable_part`). `message` is plain English and says what to do. |
ARCHITECTURE.md:89:| `parts[]` | `name`, `verdict` (`PRESENT`/`MISSING`), `expected_box` and `matched_box` (`[x, y, w, h]` in **test-photo pixels**: the reference box through the inverse alignment transform), `offset` (matched − expected centre, test-photo px), `zncc`, `core`, `zncc_drop`, `core_drop`, `k`, `trigger` (`zncc`/`core`/`both`/null), `at_edge`, `reliable`, `warnings`. |
ARCHITECTURE.md:267:      "alignment": {
ARCHITECTURE.md:325:      "alignment": {
ARCHITECTURE.md:381:          "code": "camera_moved",
ARCHITECTURE.md:397:      "alignment": {
ARCHITECTURE_OVERVIEW.md:26:   align.py      align(ref, test) -> (img, AlignInfo): resize-only now, homography in Phase 5
ARCHITECTURE_OVERVIEW.md:110:  | align (resize-only): resize to reference size; INTER_AREA when shrinking, LINEAR when enlarging
ARCHITECTURE_OVERVIEW.md:138:  caveats  = camera_moved (HIGH) | too_dark | too_bright | blurry | many_missing | stretched |
ARCHITECTURE_OVERVIEW.md:213:| `cv/align.py` `align()` | resize-only | Phase 5: keypoints -> homography -> ECC, resize fallback; `AlignInfo.matrix` becomes the homography, `status = failed` possible; nothing downstream changes (boxes already go through `inv(matrix)`) |
CLAUDE.md:26:2. Alignment: **resize-only alignment** now (resize to reference size + per-region local search) behind `align(ref, test) -> (img, info)`; **feature-based alignment** (keypoints → homography → ECC, resize-only fallback) later in Phase 5. Terms defined in ROADMAP.md "Terms used below".
CLAUDE.md:38:- `POST /api/profiles/{id}/inspect` (≤3 photos) → per photo: overall verdict (OK/MISSING, never "not inspected"), display (ok_green/ok_amber/missing), results_trustworthy, caveats [{code, severity high|warning, message}], checks (edge count/threshold, brightness, sharpness ratios), alignment status, per part: name, expected_box + matched_box + offset (test-photo px), verdict, zncc, core-vs-ring, both drops, k (and which check triggered). Details: ARCHITECTURE.md "Inspect result".
DECISIONS.md:16:[Omitted long matching line]
README.md:7:[Omitted long matching line]
ROADMAP.md:17:- **Resize-only alignment** — resize the test photo to the reference size; small camera drift is absorbed by searching a small window around each part. No global warp.
ROADMAP.md:18:- **Feature-based alignment** — match keypoints between test and reference → fit a homography → refine with ECC; falls back to resize-only if the fit looks wrong.
ROADMAP.md:47:- [x] **2.2 `cv/align.py`** — resize-only alignment: resize test to reference size; returns `(img, info{method, status})`.
ROADMAP.md:66:- [x] **2.6 `cv/inspect.py`** — normalized-drop fusion (MISSING if either drop > k; record which check triggered); photo-quality caveats, soft only (HIGH: camera moved via edge rule; WARNING: brightness, sharpness, many missing, stretched, unreliable part; DECISIONS #10); display ok_green / ok_amber / missing; boxes in test-photo px; result dataclasses.
ROADMAP.md:72:- [x] **3.1 Schemas** (Pydantic): Profile, Part, CalibrationReport, InspectResult (overall verdict, alignment/quality status, per-part name/box/verdict/zncc/core-vs-ring/drops/k/trigger).
ROADMAP.md:86:[Omitted long matching line]
ROADMAP.md:87:- [x] **4.3 States** *(2 commits 4.3.1-4.3.2; warning banner and saved-board loading were done in 4.1/4.2)* — loading, errors, alignment/quality warning banner, load saved board.
ROADMAP.md:93:- [ ] **5.1 Feature-based alignment** *(only if 4.2 works)* — keypoint matching → homography → ECC refine, resize-only fallback, inlier sanity checks.
ROADMAP.md:94:- ⛔ **CP9:** choose the keypoint detector (ORB/AKAZE/SIFT) with test numbers; feature-based alignment in or out.
ROADMAP.md:109:1. Feature-based alignment → keep resize-only alignment + quality warning
... (55 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

<details><summary>result</summary>

```
75	
76	### Inspect result (per photo, `cv/inspect.py` → API)
77	
78	Every photo gets a verdict `OK` or `MISSING` and every part's result; photo-quality
79	problems never change a verdict, they add caveats (DECISIONS #10).
80	
81	| Field | Rule |
82	|---|---|
83	| `verdict` | `MISSING` if any part is MISSING, else `OK`. |
84	| `missing` | Names of the MISSING parts. |
85	| `display` | `ok_green` only for an OK with no caveat at all; `ok_amber` for an OK with any caveat; `missing` otherwise. |
86	| `results_trustworthy` | `false` when any `high` caveat fired. |
87	| `caveats[]` | `{code, severity, message}`; `severity` is `high` (`camera_moved`) or `warning` (`too_dark`, `too_bright`, `blurry`, `many_missing`, `stretched`, `unreliable_part`). `message` is plain English and says what to do. |
88	| `checks` | `{edge_count, edge_threshold, brightness_ratio, sharpness_ratio}`: the numbers behind the caveats. |
89	| `parts[]` | `name`, `verdict` (`PRESENT`/`MISSING`), `expected_box` and `matched_box` (`[x, y, w, h]` in **test-photo pixels**: the reference box through the inverse alignment transform), `offset` (matched − expected centre, test-photo px), `zncc`, `core`, `zncc_drop`, `core_drop`, `k`, `trigger` (`zncc`/`core`/`both`/null), `at_edge`, `reliable`, `warnings`. |
90	
91	UI rules:
92	- Draw `expected_box` for a MISSING part (a missing part's match position means nothing) and `matched_box` for a PRESENT one.
93	- On a `high` caveat (`results_trustworthy = false`): a prominent amber banner with the caveat message, boxes drawn muted or dashed, and **never a green OK**.
94	- `warning` caveats are listed under the verdict; an OK with any caveat is amber, not green.
95	
96	### `labels.json`: ground truth for dev boards only (never used by the app)
97	
98	'''json
99	{
```

</details>

**🔧 Grep**

`"method"`

<details><summary>result</summary>

```
266-      },
267-      "alignment": {
268:        "method": "resize",
269-        "status": "ok",
270-        "message": ""
--
324-      },
325-      "alignment": {
326:        "method": "resize",
327-        "status": "ok",
328-        "message": ""
--
396-      },
397-      "alignment": {
398:        "method": "resize",
399-        "status": "ok",
400-        "message": ""
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\README.md`

<details><summary>result</summary>

```
1	# PCB Inspector
2	
3	*(Full README in Phase 6.)*
4	
5	## Known limitations
6	
7	- **Camera rotation of a few degrees.** Alignment is resize-only for now: each part is searched within ±1.5% of the photo's long side, which covers the small drift of "same board, same camera position". A 3° rotation moves parts further than that: most parts come out MISSING, with the caveat "Many parts are missing. If that's unexpected, check it's the same board under similar light and retake." It is not flagged as "camera moved" because only 2 of 11 parts land on the edge of their search area. Global (feature-based) alignment in Phase 5 would fix this.
8	- **Few annotated parts weaken the camera-moved check.** That check fires when at least max(2, 30% of the parts) are found at the edge of their search area. With 2 or 3 parts, both or 2 of 3 must hit the edge: a flipped board or a 35 px shift is then reported only as "many parts missing" (verdict MISSING, no "camera moved" warning).
9	- **Lighting and focus outside the calibrated range.** Calibration covers ±15% brightness and blur up to σ 1 px. Much darker or brighter photos (×0.6 / ×1.4) and strong blur (σ 3) can give false MISSING; they get a warning ("Photo is much darker/brighter/blurrier than the reference ... Retake ..."), but the verdicts are not changed.
10	- **Clipped highlights.** At +60% exposure, bright parts (e.g. a shiny metal can) clip at 255 and lose edge contrast. The sharpness ratio drops to ~0.56 (still far above the blur limit, so only the brightness warning fires).
11
```

</details>

### 🤖 Claude

Updating the docs:

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\README.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\README.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
100	Test photos are never stored. Boxes come back in test-photo pixels with `image_size`, so the
101	UI draws over the file the user picked.
102	
103	---
104	
105	## 3. CV pipeline (what Inspector.inspect does)
106	
107	'''
108	test photo (any size)
109	  |
110	  | align (resize-only): resize to reference size; INTER_AREA when shrinking, LINEAR when enlarging
111	  | AlignInfo.matrix = diag(sx, sy, 1) (test -> ref); warning if aspect differs > 2 %
112	  v
113	aligned photo (reference grid)
114	  |
115	  | per part (Region from regions.make_region):
116	  |   s = min(1, 96 / short side)          same s for reference, calibration and test
117	  |   search window = box +- 1.5 % of reference long side
118	  |   padded crop  = window + ring width + 2 scaled px, scaled by s once (INTER_AREA)
119	  v
120	score_crop(model, scaled_crop)
121	  1. ZNCC   matchTemplate TM_CCOEFF_NORMED, grayscale template vs window -> best score + position
122	            at_edge = best position on the window border (camera moved more than tolerance)
123	  2. core-vs-ring at the match position:
124	            core = middle 60 % of the box; ring = 25 % of short side around the box,
... (95 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
20	   __main__.py          launcher: free port on 127.0.0.1, wait for /api/health, open browser
21	        |  plain Python calls (numpy arrays, dataclasses)
22	        v
23	 cv/   (pure OpenCV + NumPy; no FastAPI / Pydantic imports)
24	   io.py         load bytes/path -> upright BGR (format sniffing, JPEG EXIF rotation), display copy
25	   regions.py    Part / PartsFile validation, per-part Region (scale s, search window, padded crop)
26	   align.py      align(ref, test) -> (img, AlignInfo): resize-only now, homography in Phase 5
27	   score.py      PartModel, ZNCC match, core-vs-ring histogram check, ring maps
28	   calibrate.py  jitter 200 copies per part -> median + std per check; settings + staleness
29	   inspect.py    Inspector: align -> score -> drops -> verdict -> quality caveats -> PhotoResult
30	   config.py     every tunable number
31	   parked/       dropped histogram-score helpers (colour gains, colour_distinct), unused
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\inspect.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\inspect.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Docs done. Now the browser checks; some of them use `shifted_complete.png` to get a HIGH caveat, so they may now behave differently.

**🔧 PowerShell** — Run the browser UI checks

```
cd "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; $py = "c:\Studies\Projects\pcb-inspector\.venv\Scripts\python.exe"; foreach ($s in "check_inspect1.py","check_inspect2.py","check_inspect3.py","check_enlarge.py","check_states1.py","check_states2.py") { $out = & $py $s 2>&1 | Out-String; "== $s"; ($out -split "`n" | Where-Object { $_ -match "FAIL|passed" }) -join "`n" }
```

<details><summary>result</summary>

```
== check_inspect1.py
PASS  failed check: error banner with Retry Couldn't check the photos. Something broke.
PASS  photos kept after failure 

== check_inspect2.py
no failures
144 passed, 0 failed

== check_inspect3.py
no failures
81 passed, 0 failed

== check_enlarge.py
23 passed, 0 failed

== check_states1.py
PASS  list fails at start: error banner with Retry Couldn't load saved boards. Can't reach the app server. Check that it is still running, then try again. Retry
PASS    controls unlocked after the failure 
PASS  console clean apart from the deliberate failed requests ['log.error: Failed to load resource: the server responded with a status of 404 (Not Found)', 'log.error: Failed to load resource: net::ERR_CONNECTION_REFUSED', 'log.error: Failed to load resource: net::ERR_CONNECTION_REFUSED']
22 passed, 0 failed

== check_states2.py
PASS  save: 500 -> Retry Couldn't save the board. Calibration failed: boom Retry
PASS  console clean apart from the deliberate failed requests ['log.error: Failed to load resource: the server responded with a status of 400 (Bad Request)', 'log.error: Failed to load resource: the server responded with a status of 404 (Not Found)', 'log.error: Failed to load resource: the server responded with a status of 404 (Not Found)', 'log.error: Failed to load resource: the server responded with a status of 404 (Not Found)', 'log.error: Failed to load resource: the server responded with a status of 404 (Not Found)', 'log.error: Failed to load resource: the server responded with a status of 404 (Not Found)']
33 passed, 0 failed
... (1 more lines)
```

</details>

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_enlarge.py`

<details><summary>result</summary>

```
1	"""4.4.2: enlarged photo dialog (open by click/Enter/Space, close by Esc/X/backdrop, focus back,
2	boxes aligned to the API boxes, all labels shown, fits the window, 12 MP EXIF photo)."""
3	import atexit
4	import json
5	import shutil
6	import subprocess
7	import sys
8	import time
9	from pathlib import Path
10	
11	import cv2
12	import httpx
13	
14	from cdp import SCR, Browser
15	
16	PORT = 8770
17	BASE = f"http://127.0.0.1:{PORT}"
18	PY = r"c:\Studies\Projects\pcb-inspector\.venv\Scripts\python.exe"
19	B1 = Path(r"c:\Studies\Projects\pcb-inspector\data\dev\test_board_1")
20	INPUTS = SCR / "ui_inputs"
21	PROFILES = SCR / "enlarge_profiles"
22	shutil.rmtree(PROFILES, ignore_errors=True)
23	server = subprocess.Popen([PY, str(SCR / "ui_server_dir.py"), str(PORT), str(PROFILES)], cwd=SCR)
24	atexit.register(lambda: server.poll() is None and server.terminate())
25	for _ in range(100):
... (35 more lines)
```

</details>

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_enlarge.py`

<details><summary>result</summary>

```
59	# Box alignment in the dialog: every box within 1 px of the API box scaled to the shown photo.
60	ALIGN = """(() => {
61	  const photo = window.__pcb.inspect.results.photos[%d];
62	  const [W, H] = photo.image_size;
63	  const img = document.querySelector('dialog .result-photo img').getBoundingClientRect();
64	  let worst = 0, n = 0;
65	  for (const el of document.querySelectorAll('dialog .pbox')) {
66	    const p = photo.parts.find(q => q.name === el.dataset.name);
67	    const box = p.verdict === 'MISSING' ? p.expected_box : p.matched_box;
68	    const r = el.getBoundingClientRect();
69	    const want = [img.left + box[0] / W * img.width, img.top + box[1] / H * img.height,
70	                  box[2] / W * img.width, box[3] / H * img.height];
71	    const got = [r.left, r.top, r.width, r.height];
72	    worst = Math.max(worst, ...got.map((g, i) => Math.abs(g - want[i])));
73	    n++;
74	  }
75	  return {n, worst: Math.round(worst * 100) / 100, imgW: Math.round(img.width), imgH: Math.round(img.height)};
76	})()"""
77	
78	FITS = """(() => { const d = document.querySelector('dialog.photo-dialog').getBoundingClientRect();
79	  const i = document.querySelector('dialog .result-photo img').getBoundingClientRect();
80	  return d.left >= 0 && d.top >= 0 && d.right <= innerWidth && d.bottom <= innerHeight
81	    && i.right <= d.right && i.bottom <= d.bottom; })()"""
82	
83	# 1. Three results; card photos are enlargeable buttons.
... (92 more lines)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_homography.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_homography.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run the homography browser check

```
cd "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; c:\Studies\Projects\pcb-inspector\.venv\Scripts\python.exe check_homography.py
```

<details><summary>result</summary>

```
Exit code 1
Traceback (most recent call last):
  File "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_homography.py", line 8, in <module>
    from test_align import camera_move
  File "c:\Studies\Projects\pcb-inspector\tests\test_align.py", line 12, in <module>
    from cv import config
ModuleNotFoundError: No module named 'cv'
```

</details>

**🔧 Edit**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_homography.py`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_homography.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run the homography browser check

```
cd "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; c:\Studies\Projects\pcb-inspector\.venv\Scripts\python.exe check_homography.py
```

<details><summary>result</summary>

```
Exit code 1
PASS  moved 12 MP: warped with a homography {'method': 'homography', 'status': 'ok', 'message': ''}
PASS    verdict: UP, U2, D3 missing ['UP', 'U2', 'D3']
PASS    no caveats []
FAIL    API expected boxes match the true camera move (12 MP px) worst 16.9 px of 4000
PASS    boxes drawn where the API says (card) {'n': 6, 'worst': 0.01}
PASS  cut off: one HIGH camera_moved naming the parts outside [{'code': 'camera_moved', 'severity': 'high', 'message': 'Part of the board is outside this photo (UP, U4, U2, L1). Results for those parts may be wrong. Retake the photo with the whole board in view.'}]
PASS    banner shows the message 
  2 missingU4, L1
  Part of the board is outside this photo (UP, U4, U2, L1). Results for those parts may be wrong. Retake the photo with the whole board in view.UPU2Y1D3
  U4
  L1
  
    cut_off.png
PASS    untrustworthy, boxes muted 
PASS  noise: alignment_fallback warning, resize-only {'method': 'resize', 'status': 'warning', 'message': "Couldn't line the photo up with the reference (only 0 matching features); checked as taken."}
PASS    banner shows it 
PASS  timing: moved 12 MP photo 905.6 ms
PASS  console clean []
11 passed, 1 failed
[["moved_12mp.jpg", ["UP", "U2", "D3"], [], 905.6], ["cut_off.png", ["U4", "L1"], ["camera_moved"], 512.6], ["noise.png", ["UP", "U4", "U2", "L1", "Y1", "D3"], ["camera_moved", "alignment_fallback", "too_bright", "many_missing"], 361.2]]
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\align.py`

**🔧 Edit**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_homography.py`

**🔧 PowerShell** — Re-run the homography browser check

```
cd "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; c:\Studies\Projects\pcb-inspector\.venv\Scripts\python.exe check_homography.py 2>&1 | Select-String -Pattern "PASS|FAIL|passed|\[\["
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\align.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\check_homography.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
PASS  moved 12 MP: warped with a homography {'method': 'homography', 'status': 'ok', 'message': ''}
PASS    verdict: UP, U2, D3 missing ['UP', 'U2', 'D3']
PASS    no caveats []
PASS    API expected boxes match the true camera move (12 MP px) worst 0.7 px of 4000
PASS    boxes drawn where the API says (card) {'n': 6, 'worst': 0.01}
PASS  cut off: one HIGH camera_moved naming the parts outside [{'code': 'camera_moved', 'severity': 'high', 'message': 
'Part of the board is outside this photo (UP, U4, U2, L1). Results for those parts may be wrong. Retake the photo with 
the whole board in view.'}]
PASS    banner shows the message 
PASS    untrustworthy, boxes muted 
PASS  noise: alignment_fallback warning, resize-only {'method': 'resize', 'status': 'warning', 'message': "Couldn't 
line the photo up with the reference (no matching features); checked as taken."}
PASS    banner shows it 
PASS  timing: moved 12 MP photo 612.8 ms
PASS  console clean []
12 passed, 0 failed
[["moved_12mp.jpg", ["UP", "U2", "D3"], [], 612.8], ["cut_off.png", ["U4", "L1"], ["camera_moved"], 360.4], 
["noise.png", ["UP", "U4", "U2", "L1", "Y1", "D3"], ["camera_moved", "alignment_fallback", "too_bright", 
"many_missing"], 323.3]]
Shell cwd was reset to c:\Studies\Projects\pcb-inspector
```

</details>

### 🤖 Claude

12/12; boxes are within 0.7 px of the true camera move on a 4000 px photo. Checking the screenshots in greyscale:

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\homog_0_grey.png`

**🔧 Read**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\homog_1_grey.png`

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
88	- [x] **4.4 Polish** *(4 commits 4.4.1-4.4.4: screen-size sweep at 1366/1920 and 100/125% scaling, smaller card photos + enlarge dialog, keyboard focus after delete, empty-state sentence)* — layout, typography, empty states, keyboard (Delete key), laptop screen-share size.
89	  - [x] **Fix (found in 4.1.2):** `app/storage.py` `create()` saves a whitespace-only board name as `""` (`(name or stem).strip()` falls back before stripping). Strip first, then fall back to the file name. The UI trims, so it is only reachable through the API.
90	
91	## Phase 5 — Robustness (Sun 29)
92	
93	- [ ] **5.1 Feature-based alignment** *(only if 4.2 works)* — keypoint matching → homography → ECC refine, resize-only fallback, inlier sanity checks.
94	- ⛔ **CP9:** choose the keypoint detector (ORB/AKAZE/SIFT) with test numbers; feature-based alignment in or out.
95	- [ ] **5.2 Full eval** — all boards, leave-one-board-out; finalize floor/ceiling; save table.
96	- [ ] **5.3 Demo hardening** — Wi-Fi off test; fresh clone → run.bat; 12 MP photos; PNG/JPG; rotated EXIF; different test resolution; timing; wheelhouse (`pip download -r requirements.txt -d wheels/`).
97	
98	## Phase 6 — Docs & submit (Sun night – Mon 30)
99	
100	- [ ] **6.1 README** — install, run, usage with screenshots, offline note, limitations.
101	- [ ] **6.2 ARCHITECTURE.md** — archify diagram + trade-offs (chosen / given up / why).
102	- [ ] **6.3 RESEARCH.md** — from the research spreadsheet (verify ⚠ rows first).
103	- [ ] **6.4 AI_COLLAB.md** — 5–10 decisions from DECISIONS.md, 2–3 chat excerpts, full chat history (this chat + all Claude Code sessions).
104	- [ ] **6.5 Submit** — repo public, fresh-clone test, send link + "Task B" to placement team. Buffer before deadline.
105	
106	---
107	
108	## Cut list (if behind, cut in this order)
109	1. Feature-based alignment → keep resize-only alignment + quality warning
110	2. ~~Inpainted fake-missing margin → keep jitter-only calibration~~ *(no longer in the plan: calibration is jitter-only)*
111	3. Saved-profile list UI → keep single active board
112	4. Details panel polish
```

</details>

**🔧 PowerShell** — List headings in DECISIONS and AI_COLLAB

```
cd c:\Studies\Projects\pcb-inspector; Select-String -Path DECISIONS.md -Pattern "^#" | Select-Object -Last 6; "---"; Select-String -Path AI_COLLAB.md -Pattern "^#" | Select-Object -Last 6; (Get-Content AI_COLLAB.md | Measure-Object -Line).Lines; (Get-Content DECISIONS.md | Measure-Object -Line).Lines
```

<details><summary>result</summary>

```
DECISIONS.md:1:# DECISIONS
---
AI_COLLAB.md:110:## DECISION 8:
AI_COLLAB.md:127:## CHAT EXCERPT 8:
AI_COLLAB.md:134:## DECISION 9:
AI_COLLAB.md:150:## CHAT EXCERPT 9:
AI_COLLAB.md:157:## DECISION 10:
AI_COLLAB.md:174:## CHAT EXCERPT 10:
129
15
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

<details><summary>result</summary>

```
150	## CHAT EXCERPT 9:
151	AI: Spread experiment: every spread has a zero-error k for all 8 seeds at both 50 and 200 copies. The upper end is nearly always UP with its pads still there; the lower end is usually present U4 next to a transplanted part.
152	Me: standard deviation, 200 copies, k = 3.8.
153	AI: Y1 at 1.4× brightness now gives a histogram distance of 0.33, above the old test limit of 0.25.
154	Me: The 0.25 limit on a histogram distance isn't what matters any more. The question is whether Y1 still reads as PRESENT.
155	
156	
157	## DECISION 10:
158	AI suggested: a photo-quality warning made of three signs (alignment warning, several parts matched at the edge of their search window, low median ZNCC across parts). Then a hard NOT_INSPECTED verdict when the camera had clearly moved.
159	I decided: no NOT_INSPECTED, and no median-ZNCC check. Every photo gets OK or MISSING with every part's result. Photo-quality rules only add caveats with two severities. HIGH: camera moved (an edge rule needing both at least 2 parts and at least 30% of them), shown as an amber banner with muted boxes. WARNING: much darker or brighter, much blurrier, more than half the parts missing. A green OK only when there is no caveat at all.
160	Why: a missed part is the expensive error, so no quality rule may throw away a MISSING. Median ZNCC is blind to darkness: a photo at ×0.4 brightness had median ZNCC 1.00 and 10 false MISSING. Sharpness is divided by the board's brightness, so a dark photo doesn't also read as blurry.
161	Evidence: 40 dev photos plus synthetic bad photos, with 2, 3, 6 and 11 annotated parts.
162	
163	| case (11 parts) | edge | brightness | sharpness | verdict | caveats |
164	|---|---|---|---|---|---|
165	| 40 dev photos | 0–1 | 0.81–1.12 | 0.19–1.13 | all as labelled | none |
166	| shift 35 px | 4 | 1.01 | 0.97 | MISSING 10/11 | camera moved (HIGH), many missing |
167	| blur σ 3 | 0 | 1.03 | 0.01 | MISSING 7/11 | blurry, many missing |
168	| ×0.6 brightness | 0 | 0.60 | 1.00 | MISSING 2/11 | too dark |
169	| ×1.4 brightness | 0 | 1.40 | 0.72 | MISSING 1/11 | too bright |
170	
171	Limits: brightness 0.70–1.25, sharpness ≥ 0.05, each about midway (on a ratio scale) between the nearest good photo and the nearest bad one.
172	
173	
174	## CHAT EXCERPT 10:
... (7 more lines)
```

</details>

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
16	| 10 | Step 2.6: photo-quality rules are soft only: they add caveats, never change a verdict; every photo gets OK or MISSING with all part results. Two severities: HIGH = camera moved (edge matches >= max(2, ceil(0.3 n))), results marked untrustworthy, amber banner, muted boxes; WARNING = brightness ratio outside [0.70, 1.25], sharpness ratio < 0.05 (Laplacian of the brightness-normalised board, at 1024 px), more than half the parts missing, stretched photo, unreliable part. Green OK only with no caveat at all | A missed part is the expensive error, so no rule may discard a MISSING; the user still sees every result plus a plain-English reason and what to do. Limits sit ~midway (ratio scale) between the 40 dev photos (brightness 0.80-1.12, sharpness >= 0.19, edge <= 1) and the synthetic bad photos (x0.6/x1.4, blur sigma 3, shift 35 px); dividing by the board median makes sharpness independent of exposure (x0.4-x1.4 stay >= 0.7) | Median ZNCC as a quality check (blind to darkness: x0.4 had median 1.00 with 10 false MISSING; blur sigma 3 at 0.86 sat too close to good photos at 0.92); a NOT_INSPECTED verdict (throws away real MISSING results; with few parts the edge rule is weak anyway); OR in the edge rule (one wandering missing part could fire it) |
17	| 11 | CP4: GO on the classical CV approach (ZNCC + core-vs-ring, normalized drop, k = 3.8) | `tools/eval.py` on board #1: 18/18 dev photos and 22/22 colour-matched fakes fully correct with both 6 and 11 parts; precision and recall 1.0; 0 false alarms on complete boards; smallest margins 0.82 below k (present U4) and 1.98 above (UP with pads); inspection 36-92 ms per photo, calibration 6-16 s at 12 MP | Deep-feature fallback (PatchCore-style) now: not needed on this evidence; stays behind the scorer interface if board #2 or real photos fail |
18
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\DECISIONS.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\DECISIONS.md has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully.
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\AI_COLLAB.md`

**🔧 PowerShell** — Final full test run and git status

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe -m pytest -q --no-header -p no:cacheprovider 2>&1 | Select-Object -Last 1; git status --short
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\AI_COLLAB.md has been updated successfully.
```

</details>

<details><summary>result</summary>

```
301 passed, 1 warning in 99.61s (0:01:39)
 M AI_COLLAB.md
 M ARCHITECTURE.md
 M README.md
 M cv/align.py
 M cv/config.py
 M cv/inspect.py
 M tests/test_align.py
 M tests/test_inspect.py
```

</details>

### 🤖 Claude

All 301 tests pass. The dev server on 8766 is still running the old code, so I'm restarting it:

**🔧 ToolSearch**

```
{
 "query": "select:TaskStop"
}
```

**🔧 TaskStop**

```
{
 "task_id": "bbnyf817v"
}
```

<details><summary>result</summary>

```
{"message":"Successfully stopped task: bbnyf817v (.venv\\Scripts\\python.exe \"C:\\Users\\Lenovo\\AppData\\Local\\Temp\\claude\\eea02d2d6fbee2a4\\[id]\\scratchpad\\ui_server.py\")","task_id":"bbnyf817v","task_type":"local_bash","command":".venv\\Scripts\\python.exe \"C:\\Users\\Lenovo\\AppData\\Local\\Temp\\claude\\eea02d2d6fbee2a4\\[id]\\scratchpad\\ui_server.py\""}
```

</details>

**🔧 PowerShell** — Restart the UI dev server with the new code

```
cd c:\Studies\Projects\pcb-inspector; .venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\ui_server.py"
```

<details><summary>result</summary>

```
Command running in background with ID: ba6zhiy6h. Output is being written to: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\tasks\ba6zhiy6h.output. You will be notified when it completes — do not poll that file or sleep while waiting. Read the file only if the user asks for progress, or if you need a line it prints before you can go on, such as a server's ready line or port.
```

</details>

### 🤖 Claude

Step 5.1 is in place: photos are now lined up with the reference using a homography, as you asked, and all 301 tests pass. I haven't committed anything.

**How it works now** (in [cv/align.py](cv/align.py))
- The app finds matching points in the test photo and the reference, fits a homography, checks it is believable, and warps the photo onto the reference.
- If the fit fails a check, the photo is checked as taken (resize-only) and gets the new `alignment_fallback` warning: "Couldn't line the photo up with the reference (…); checked as taken…". That's the API addition you approved.
- A part less than 99% inside the photo gets the existing high-severity `camera_moved` caveat, which names it: "Part of the board is outside this photo (U4)…". Its verdict is kept.
- The brightness and sharpness checks ignore the black area a warp leaves outside the photo, so it can't trigger "too dark".
- No ECC refinement step. Nothing changed in the UI; the boxes already map back to the photo.

**Choices I made myself**
- **Snap rule:** if the fit moves the photo's corners by 0.75% of the long side or less (9.5 px on board #1), the photo is only resized, not warped. Warping a photo that hadn't moved just blurred it: sharpness dropped from 0.70 to 0.66 and boxes were off by more than 1 px. All 18 dev photos take this path and behave exactly as before.
- **Thresholds for a believable fit** (all in [cv/config.py](cv/config.py)):
  - at least 30 matching points that agree with the fit, and at least 25% of the matches;
  - zoom between 0.5× and 2×;
  - the two axes scaled within 1.3× of each other, and limited tilt;
  - the warped photo covers at least 50% of the reference;
  - the agreeing points spread over at least 10% of the board.

  These are my picks, not tuned on data. Noise, a blank image, a mirrored photo and a 3× zoom all fall back correctly.
- **Tests:** the existing edge-rule tests now run with resize-only alignment, since that rule is now the safety net for when alignment falls back.

**⛔ CP9: your call on the keypoint detector (SIFT is the default for now)**

40 photos × 11 parts, each moved synthetically. Cells show photos fully right / part errors:

| camera move | resize-only | SIFT | ORB |
|---|---|---|---|
| none | 40/40 / 0 | 40/40 / 0 | 40/40 / 0 |
| shift 25,15 px | 0/40 / 364 | 40/40 / 0 | 40/40 / 0 |
| rotate 3° | 0/40 / 368 | 39/40 / 1 | 39/40 / 1 |
| rotate 8°, zoom 0.85 | 0/40 / 387 | 40/40 / 0 | 40/40 / 0 |
| zoom 0.8 | 0/40 / 387 | 40/40 / 0 | 40/40 / 0 |
| tilt 0.12, zoom 0.9 | 0/40 / 387 | 40/40 / 0 | 40/40 / 0 |
| time per photo | ~40 ms | ~230 ms | ~105 ms |
| corner error, known moves | — | ≤ 0.13 px | ≤ 0.39 px |

The one error under the 3° rotation is U4 rotated partly out of the frame. It was flagged by the named `camera_moved` caveat, which is the intended behaviour.

Both detectors work. ORB is about twice as fast, and its extra error is far inside the 19 px search tolerance. With 3 photos the difference is about 0.4 s. To switch, change `ALIGN_DETECTOR` in [cv/config.py](cv/config.py).

**How I checked it**
- **Unit tests:** 48 alignment tests, run with both detectors. They cover the 7 known camera moves, a 12 MP 4:3 photo against a 3:2 reference (handled without stretching), the snap rule, the fallback cases and each believability check.
- **Inspect tests:** 18 labelled photos × 2 camera moves give the labelled verdicts with no false caveats.
- **New browser check, 12/12 pass** (`check_homography.py` in the scratchpad):
  - a rotated, tilted 12 MP photo gets the right verdict, with boxes within 0.7 px of the true move;
  - a cut-off photo shows a banner naming the parts outside;
  - a noise photo shows the fallback warning.
- **Screenshots:** viewed in greyscale.
- **Existing browser checks:** all still pass.
- **Dev server:** restarted on 8766 with the new code.

**Limitation:** everything here is synthetic. Real photos would add parallax on tall parts (a homography assumes a flat board) and lighting changes. This is recorded in the README, DECISIONS #12, AI_COLLAB decision 11, and ROADMAP (5.1 marked done).

**Suggested commit:** `step 5.1: feature-based alignment (keypoints -> homography), resize-only fallback with caveat`

**Next:** confirm SIFT or ORB, then 5.2 (full eval).

---

## 🧑 User

commit and push, also how safe is it implement sift or orb at this stage?

**🔧 PowerShell** — Commit and push step 5.1

```
cd c:\Studies\Projects\pcb-inspector; git add AI_COLLAB.md ARCHITECTURE.md README.md cv/align.py cv/config.py cv/inspect.py tests/test_align.py tests/test_inspect.py; git commit -q -m @'
step 5.1: feature-based alignment (keypoints -> homography), resize-only fallback with caveat

Co-Authored-By: Claude Opus 5.5 <[email redacted]>
'@; if ($?) { git push -q origin main; git log --oneline -1; git status --short }
```

<details><summary>result</summary>

```
warning: in the working copy of 'README.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/align.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'cv/inspect.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_align.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_inspect.py', LF will be replaced by CRLF the next time Git touches it
e7f57db step 5.1: feature-based alignment (keypoints -> homography), resize-only fallback with caveat
```

</details>

### 🤖 Claude

Committed and pushed as `e7f57db` on `main`. DECISIONS.md and ROADMAP.md stayed local because they're gitignored, and so did ARCHITECTURE_OVERVIEW.md, which also doesn't show up in git.

**How safe is it?** Fairly safe, because the step was built to fail back to the old behaviour. Which detector you pick matters much less than the risks below.

**Why it's low risk**
- **Photos taken from the reference position behave as before.** If the fit shows the photo is already in place, it is only resized, not warped. All 18 dev photos and the 40-photo set take that path and give the same results as before step 5.1.
- **A bad fit falls back to the old method.** Noise, blank, mirrored, far-zoomed and textureless photos are all checked as taken, with a warning instead of a silent error.
- **One line turns it off:** set `ALIGN_METHOD = "resize"` in [cv/config.py](cv/config.py) and every photo is only resized again, as before.
- **No new dependency.** SIFT and ORB are both in the OpenCV package you already have, and SIFT's patent expired in 2020.
- **It adds little time:** about 0.1–0.25 s per photo, flat from 1 to 12 MP.

**Where the real risk is**
1. **A wrong fit that still passes the checks.** PCBs repeat patterns, so a confidently wrong homography is possible. On board #1 the fits have 1,000–2,600 agreeing points, far above the minimum of 30, so it's unlikely there. On an unseen board with little texture it's untested. A wrong warp most likely shows up as false MISSING, which is the safer kind of error.
2. **No real photos yet.** A homography assumes a flat board, but tall parts (electrolytic capacitors, connectors) shift against the board when the camera moves (parallax). Lighting also changes between shots. Synthetic warps have neither problem.
3. **The checks for a believable fit are my picks, not tuned on data.** They work on the cases tested, but nothing shows where their limits really are.

**SIFT or ORB:** both work equally well on the test numbers. SIFT is more precise; ORB is about twice as fast. Neither is clearly safer. I'd keep SIFT, since 0.4 s over 3 photos doesn't matter in a demo.

**A cheap way to cover risk 2 without the board:** show the reference photo full-screen on a monitor (or print it) and photograph it with your phone. Take a few shots shifted, rotated, closer and tilted, plus one with a part covered by a small piece of paper. That gives real camera geometry, lens distortion and lighting. It still won't show parallax, because the picture is flat. This would fit into 5.3 demo hardening.

---

## 🧑 User

keep sift, plan 5.2

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tools\eval.py`

<details><summary>result</summary>

```
1	"""Evaluate the production pipeline on every labelled dev photo (CP4 evidence).
2	
3	    python tools/eval.py                                   # every board in data/dev/, both part files
4	    python tools/eval.py --board data/dev/test_board_1 --parts parts.json
5	    python tools/eval.py --timing                          # also time calibration + inspection at 12 MP
6	
7	Per board and part file: calibrate (cv/calibrate.py) -> inspect every photo in
8	labels.json, plus the colour-matched fakes from tools/make_colour_matched.py
9	(reported as a separate group, never in the headline) with cv/inspect.py.
10	
11	Reports: calibration, accuracy with MISSING as the positive class (overall,
12	per part, per set), photos fully correct, false-alarm rate on complete boards,
13	separation margins to k per part, photo verdicts/display/caveats, timing.
14	Writes results/eval/<board>/<parts file>/rows.csv and summary.md.
15	"""
16	
17	from __future__ import annotations
18	
19	import argparse
20	import csv
21	import json
22	import statistics
23	import sys
24	import time
25	from collections import Counter
... (212 more lines)
```

</details>

**🔧 PowerShell** — List results, dev boards and roadmap mentions

```
cd c:\Studies\Projects\pcb-inspector; Get-ChildItem results -Name; Get-ChildItem data\dev -Name; Select-String -Path ROADMAP.md -Pattern "floor|ceiling|leave-one|board #2|5.2" | Select-Object -First 15
```

<details><summary>result</summary>

```
eval
normalized_drop
normalized_drop_v2
spread_experiment
test_board_1
.gitkeep

ROADMAP.md:20:- **Normalized-drop fusion** — per part, each check (ZNCC, core-vs-ring) has a "present" median and 
spread from calibration jitter. `drop = (median − score) / max(std, floor)`. MISSING if either check's drop > k, else 
PRESENT. No decider: either check can flag a part. *(Replaced ZNCC-first fusion with an HSV histogram that could only 
clear a part, DECISIONS #8. Spread = std of 200 copies, k = 3.8, DECISIONS #9.)*
ROADMAP.md:61:  - *Tint fix: per-part colour correction, B,G,R gains = reference ring mean / test ring mean, clamped 
0.5-2. +-10% tints now <= 0.04 (was 0.60-0.75). Global mean gains raised present Y1 to 0.31 (uneven light); global 
median failed (margin -0.26). Dev margins with ring correction: UP .43 U4 .50 L1 .56 Y1 .32 D3 .40 (U2 not distinct 
.24). Full score_image: 29 ms dev / 166 ms at 12 MP per photo.*
ROADMAP.md:64:- [x] **2.5 `cv/calibrate.py`** — 200 jittered variants per padded crop (crop scaled by s first: 55 s → 
~4 s per 50 copies at 12 MP); per part and check (ZNCC, core-vs-ring with other boxes cut out of the ring): median + 
spread (std, floor 0.01); `reliable` flag (definition in the 2.5 plan; no inpainted fake-missing); too-small (<16 px) 
flag; writes `calibration.json`.
ROADMAP.md:65:- [x] ⛔ **CP3:** spread = std, 200 copies, k = 3.8 (`results/spread_experiment/`: zero errors for all 8 
seeds, k 3.01–4.92); jitter ranges and floor 0.01 kept as in v2.
ROADMAP.md:95:- [ ] **5.2 Full eval** — all boards, leave-one-board-out; finalize floor/ceiling; save table.
```

</details>

### 🤖 Claude

Kept SIFT; it's already the default. Here is the plan for 5.2. Nothing is built yet.

## Plan: 5.2 Full eval

The roadmap says: "all boards, leave-one-board-out; finalize floor/ceiling; save table."

**Problem:** there is only one board (`test_board_1`), so leave-one-board-out can't be run as written. Below is what I'd do instead; question 1 asks whether you can get a second board.

### What I'd build
1. **Add a "camera moved" group to [tools/eval.py](tools/eval.py).**
   - It applies the 5 synthetic moves from 5.1 (shift, rotation, rotation with zoom, zoom out, tilt) to every labelled photo.
   - Like the colour-matched fakes, it is reported as its own group and kept out of the headline numbers.
   - It is run twice, once with SIFT alignment and once with resize-only, so the effect of 5.1 is in the saved results.
2. **Leave-one-part-out, as a stand-in for leave-one-board-out.**
   - For each of the 11 parts, choose k using the other 10 parts only, then test on the part that was left out.
   - This shows whether the single global k = 3.8 carries over to a part it wasn't chosen on, which is the same question leave-one-board-out asks, on a smaller scale.
   - It also reports the per-part range of k values that give zero errors.
3. **Finalize the numbers** behind each threshold, using the evidence from steps 1 and 2:
   - k (3.8);
   - the spread floor (0.01);
   - the photo-quality limits.

   If they hold, they stay as they are. If not, I'll bring options to you, not change them myself.
4. **Timing at 12 MP with SIFT:** calibration and inspection of 3 photos, end to end.
5. **Save the results:**
   - `results/eval/summary.md`: one headline table covering each group's precision, recall, photos fully correct, false alarms on complete boards, caveats and timing. Phase 6 can copy it into the README.
   - the existing per-group detail files, regenerated.
6. **Tests:** update [tests/test_eval.py](tests/test_eval.py) for the new group and the leave-one-part-out maths.

**Files:** [tools/eval.py](tools/eval.py), [tests/test_eval.py](tests/test_eval.py), and `results/eval/`. There are no changes to the app or `cv/`, and no new dependencies.

### Open questions
1. **A second board?** Any clear, top-down photo of a different PCB would do. From it I can make the test photos the same way as board #1 (complete copies plus parts transplanted out). Without one, 5.2 stays single-board and I'll record that as a limitation.
2. **What does "floor/ceiling" mean to you?** My reading:
   - **floor:** the spread floor (0.01);
   - **ceiling:** the upper end of the k range that gives zero errors.

   If you meant something else, tell me.
3. **Camera-moved group:** keep it separate from the headline numbers (my suggestion, since it's synthetic), or include it?

---

## 🧑 User

1. no second board 2. yes 3. separate

---

_[Context compacted here: the automatic summary is omitted.]_

### 🤖 Claude

Proceeding with 5.2 on single-board, floor = spread floor, ceiling = top of zero-error k range, camera moves as a separate group.

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tools\eval.py`

<details><summary>result</summary>

```
1	"""Evaluate the production pipeline on every labelled dev photo (CP4 evidence).
2	
3	    python tools/eval.py                                   # every board in data/dev/, both part files
4	    python tools/eval.py --board data/dev/test_board_1 --parts parts.json
5	    python tools/eval.py --timing                          # also time calibration + inspection at 12 MP
6	
7	Per board and part file: calibrate (cv/calibrate.py) -> inspect every photo in
8	labels.json, plus the colour-matched fakes from tools/make_colour_matched.py
9	(reported as a separate group, never in the headline) with cv/inspect.py.
10	
11	Reports: calibration, accuracy with MISSING as the positive class (overall,
12	per part, per set), photos fully correct, false-alarm rate on complete boards,
13	separation margins to k per part, photo verdicts/display/caveats, timing.
14	Writes results/eval/<board>/<parts file>/rows.csv and summary.md.
15	"""
16	
17	from __future__ import annotations
18	
19	import argparse
20	import csv
21	import json
22	import statistics
23	import sys
24	import time
25	from collections import Counter
... (212 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\tests\test_eval.py`

<details><summary>result</summary>

```
1	"""Tests for tools/eval.py: the metric functions, plus a small smoke run."""
2	
3	from __future__ import annotations
4	
5	import sys
6	from pathlib import Path
7	
8	import pytest
9	
10	ROOT = Path(__file__).resolve().parent.parent
11	sys.path.insert(0, str(ROOT / "tools"))
12	
13	import eval as ev  # noqa: E402  (tools/eval.py)
14	from cv.calibrate import calibrate  # noqa: E402
15	from cv.inspect import Inspector  # noqa: E402
16	from cv.io import load_image  # noqa: E402
17	from cv.regions import PartsFile, load_parts  # noqa: E402
18	
19	M, P = "MISSING", "PRESENT"
20	
21	
22	def row(photo: str, label: str, verdict: str) -> dict:
23	    return {"photo": photo, "label": label, "verdict": verdict}
24	
25	
... (28 more lines)
```

</details>

**🔧 Grep**

`def camera_move|^MOVES|MOVES =`

<details><summary>result</summary>

```
tests\test_align.py:51:def camera_move(img: np.ndarray, ang: float = 0, zoom: float = 1.0, dx: float = 0, dy: float = 0,
tests\test_align.py-52-                tilt: float = 0.0, out: tuple[int, int] | None = None) -> tuple[np.ndarray, np.ndarray]:
tests\test_align.py-53-    """A synthetic 'camera moved' photo and its known homography G (reference px -> photo px)."""
tests\test_align.py-54-    h, w = img.shape[:2]
tests\test_align.py-55-    G = np.vstack([cv2.getRotationMatrix2D((w / 2, h / 2), ang, zoom), [0, 0, 1]])
tests\test_align.py-56-    G[0, 2] += dx
tests\test_align.py-57-    G[1, 2] += dy
tests\test_align.py-58-    if tilt:
tests\test_align.py-59-        T = np.array([[1, 0, -w / 2], [0, 1, -h / 2], [0, 0, 1]])
tests\test_align.py-60-        P = np.eye(3)
tests\test_align.py-61-        P[2, 0] = tilt / w
tests\test_align.py-62-        G = G @ np.linalg.inv(T) @ P @ T
tests\test_align.py-63-    ow, oh = out or (w, h)
tests\test_align.py-64-    return cv2.warpPerspective(img, G, (ow, oh), borderMode=cv2.BORDER_REPLICATE), G
tests\test_align.py-65-
tests\test_align.py-66-
tests\test_align.py-67-def corners(w: int, h: int) -> np.ndarray:
tests\test_align.py-68-    return np.array([[0, 0], [w, 0], [w, h], [0, h]], float)
tests\test_align.py-69-
tests\test_align.py-70-
tests\test_align.py-71-# --- Resize-only ---------------------------------------------------------------------------
tests\test_align.py-72-
tests\test_align.py-73-def test_same_size_is_identity_copy() -> None:
tests\test_align.py-74-    ref, test = board(400, 300), board(400, 300)
tests\test_align.py-75-    out, info = align_resize((400, 300), test)
... (38 more lines)
```

</details>

**🔧 Grep**

`MOVES|dict\(`

<details><summary>result</summary>

```
19:for name, kw in [("resize", dict(method="resize")), ("sift", dict(method="homography", detector="sift")),
20:                 ("orb", dict(method="homography", detector="orb"))]:
21-    i = copy.copy(base); i.aligner = Aligner(ref, **kw); insps[name] = i
22:moves = {"none": {}, "shift 25,15": dict(dx=25, dy=15), "rot 3": dict(ang=3), "rot 8, zoom .85": dict(ang=8, zoom=0.85),
23:         "zoom .8": dict(zoom=0.8), "tilt .12, zoom .9": dict(tilt=0.12, zoom=0.9)}
24-imgs = [(load_image(p).image, set(l["missing"])) for p, l in DEV]
25-print(f"{len(imgs)} photos x 11 parts; cells: photos fully right / part errors (FP+FN) / HIGH caveat photos / mean ms")
26-print(f"{'move':20s}" + "".join(f"{n:>28s}" for n in insps))
```

</details>

**🔧 Grep**

`SPREAD_FLOOR|def drop|spread`

<details><summary>result</summary>

```
cv\align.py:166:    - spread: inliers clumped in a small area extrapolate badly to the far parts.
cv\calibrate.py:10:- ``spread``: the standard deviation, how far a present part's score wobbles.
cv\calibrate.py:14:    drop = (median - score) / max(spread, SPREAD_FLOOR)
cv\calibrate.py:17:each part's own spread lets one k work for parts whose scores live on very
cv\calibrate.py:21:easy to detect (AI_COLLAB decision 5); the spread of present scores is the
cv\calibrate.py:24:Why the standard deviation (CP3, results/spread_experiment): the spread must
cv\calibrate.py:28:Parts whose std is tiny (flat cores) are held up by SPREAD_FLOOR. ``min`` is
cv\calibrate.py:70:    spread: float  # standard deviation of the jittered copies' scores
cv\calibrate.py:94:        "spread": "std",
cv\calibrate.py:97:        "spread_floor": config.SPREAD_FLOOR,
cv\calibrate.py:159:    # Sample std (ddof=1), as in tools/spread_experiment.py where k was chosen.
cv\calibrate.py:160:    return CheckStats(median=med, min=float(v.min()), spread=float(np.std(v, ddof=1)))
cv\calibrate.py:216:def drop(score: float, s: CheckStats) -> float:
cv\calibrate.py:217:    """Normalized drop: how many "present spreads" the score fell below the present median."""
cv\calibrate.py:218:    return (s.median - score) / max(s.spread, config.SPREAD_FLOOR)
cv\config.py:121:# check's "present" median and spread (standard deviation). Jitter ranges from
cv\config.py:123:# 200 copies, spread = std: chosen at CP3 from results/spread_experiment. Over
cv\config.py:124:# 8 calibration seeds, std was the most repeatable spread (CV of a part's spread
cv\config.py:136:# Floor on a check's spread, so a part whose jitter scores barely move does not
cv\config.py:139:SPREAD_FLOOR = 0.01
cv\config.py:150:# drop = (median - score) / max(spread, SPREAD_FLOOR); MISSING if either check's
cv\config.py:151:# drop > DROP_K. Chosen at CP3 from results/spread_experiment (std, 200 copies):
cv\config.py:194:# drop = (jitter median - score) / max(spread, SPREAD_FLOOR); MISSING if any drop > k.
cv\config.py:196:# Floor on the jitter spread, so a part whose jitter scores barely move (flat
cv\config.py:198:EXP_SPREAD_FLOOR = 0.01
... (3 more lines)
```

</details>

**🔧 Grep**

`class Inspector|def __init__|self.aligner|class PhotoResult|alignment:|class AlignInfo|^    [a-z_]+: `

<details><summary>result</summary>

```
cv\align.py:47:class AlignInfo:
cv\align.py:50:    method: str  # "homography" | "resize"
cv\align.py:51:    status: str  # "ok" | "warning" | "failed"
cv\align.py:52:    message: str  # human-readable, empty when status is "ok"
cv\align.py:53:    test_size: tuple[int, int]  # (width, height) of the photo as loaded
cv\align.py:54:    ref_size: tuple[int, int]  # (width, height) of the reference
cv\align.py:57:    matrix: np.ndarray = field(repr=False, compare=False)
cv\align.py:58:    inliers: int = 0  # keypoint matches consistent with the homography (0 for resize-only)
cv\align.py:59:    fallback_reason: str = ""  # why feature-based alignment was rejected ("" = not rejected)
cv\align.py:60:    stretched: str = ""  # set when resize-only stretched a photo of another shape
cv\align.py:134:    points: np.ndarray  # N x 2, full-res px of the image they came from
cv\align.py:135:    descriptors: np.ndarray | None
cv\align.py:208:    def __init__(self, reference: np.ndarray, method: str | None = None, detector: str | None = None) -> None:
cv\inspect.py:67:    name: str
cv\inspect.py:68:    verdict: str  # PRESENT | MISSING
cv\inspect.py:69:    expected_box: Box  # annotated box, test-photo px
cv\inspect.py:70:    matched_box: Box  # where ZNCC found the part, test-photo px
cv\inspect.py:71:    offset: tuple[float, float]  # matched centre - expected centre, test-photo px
cv\inspect.py:72:    zncc: float
cv\inspect.py:73:    core: float
cv\inspect.py:74:    zncc_drop: float
cv\inspect.py:75:    core_drop: float
cv\inspect.py:76:    k: float
cv\inspect.py:77:    trigger: str | None  # "zncc" | "core" | "both" | None (PRESENT)
cv\inspect.py:78:    at_edge: bool  # best match on the border of the search window
... (23 more lines)
```

</details>

**🔧 Grep**

`5\.2|5\.3|CP9|CP10|⛔`

<details><summary>result</summary>

```
4:Legend: `[ ]` todo · `[x]` done · ⛔ **CHECKPOINT** = Claude Code stops, shows results, waits for my decision.
12:5. At ⛔ checkpoints: decision goes into `DECISIONS.md` (DECISION | WHY | REJECTED).
32:- [x] ⛔ **CP0:** review folder structure + dependency list. *(layout OK; commit dev photos; httpx/Pillow added later when needed; full pins in constraints.txt)*
39:- [x] ⛔ **CP1:** agree on labels format (it's also the parts.json format for boxes). *(written up in ARCHITECTURE.md "Data formats"; calibration goes in a separate calibration.json; rot in degrees, shift in px; keep `reference`; no version field until the format changes)*
52:- [x] ⛔ **CP2 — day-1 test:** *(done: 96 kept; all parts separate on ZNCC, tightest UP gap 0.047; histogram kept with colourfulness split, relative brightness and ring colour correction; per-part "unchanged" cut-off set in calibration. DECISIONS 3-7)* look at the numbers. Do present/missing separate (≈0.8+ vs ≈0.3)? Is the histogram needed now or later? Which target scale (32/48/64)? → log evidence for AI_COLLAB.
65:- [x] ⛔ **CP3:** spread = std, 200 copies, k = 3.8 (`results/spread_experiment/`: zero errors for all 8 seeds, k 3.01–4.92); jitter ranges and floor 0.01 kept as in v2.
68:- [x] ⛔ **CP4: GO** on the CV approach (`results/eval/`: 18/18 dev photos and 22/22 colour-matched fakes fully correct with 6 and 11 parts, precision/recall 1.0, 0 false alarms on complete boards; tightest margins U4 present 0.82 below k, UP-with-pads 1.98 above). Thin spots: passives have only synthetic missing cases, U4 one real case, one board.
73:- ⛔ **CP5:** review the JSON contract — the UI is built on it.
81:- ⛔ **CP6 (deferred decision):** screen flow (wizard / dashboard / two modes) + visual style. Quick mockup first.
83:- ⛔ **CP7:** try annotating a real board; fix friction.
85:- [x] ⛔ **CP8:** end-to-end run on board #1: 18/18 dev photos correct through the UI (weakest missing max drop 7.0×k, strongest present 0.78×k). 12 MP EXIF photos correct.
94:- ⛔ **CP9:** choose the keypoint detector (ORB/AKAZE/SIFT) with test numbers; feature-based alignment in or out.
95:- [ ] **5.2 Full eval** — all boards, leave-one-board-out; finalize floor/ceiling; save table.
96:- [ ] **5.3 Demo hardening** — Wi-Fi off test; fresh clone → run.bat; 12 MP photos; PNG/JPG; rotated EXIF; different test resolution; timing; wheelhouse (`pip download -r requirements.txt -d wheels/`).
```

</details>

### 🤖 Claude

Recording CP9 (SIFT chosen) first, then extending `tools/eval.py`.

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

**🔧 Grep**

`def scaled_board`

<details><summary>result</summary>

```
107:def scaled_board(reference: np.ndarray, test: np.ndarray, parts: PartsFile, long_side: int):
108-    """Reference, test and parts resized so the long side is ``long_side``."""
109-    h, w = reference.shape[:2]
110-    f = long_side / max(w, h)
111-    size = (round(w * f), round(h * f))
112-    interp = cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA
113-    ref = cv2.resize(reference, size, interpolation=interp)
114-    tst = cv2.resize(test, size, interpolation=interp)
115-    scaled = tuple(
116-        Part(p.name, tuple(int(round(v * f)) for v in p.box))  # type: ignore[arg-type]
117-        for p in parts.parts
118-    )
119-    return ref, tst, PartsFile(parts.reference, size, scaled)
120-
121-
122-def time_zncc(reference: np.ndarray, test: np.ndarray, parts: PartsFile, target: int | None) -> float:
```

</details>

### 🤖 Claude

Now writing the new `tools/eval.py`.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tools\eval.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\eval.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Grep**

`^DROP_K|^HIGH|^ALIGN_DETECTOR|^ALIGN_METHOD`

<details><summary>result</summary>

```
cv\config.py:24:ALIGN_METHOD = "homography"
cv\config.py:26:ALIGN_DETECTOR = "sift"
cv\config.py:154:DROP_K = 3.8
cv\inspect.py:55:HIGH = "high"
```

</details>

### 🤖 Claude

Now the tests for the new pure functions.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_eval.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tests\test_eval.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_eval.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tests\test_eval.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run eval tests

```
.venv\Scripts\python.exe -m pytest tests/test_eval.py -q 2>&1 | Select-Object -Last 5
```

<details><summary>result</summary>

```
..........                                                               [100%]
10 passed in 5.28s
```

</details>

### 🤖 Claude

Tests pass. Running the full eval with 12 MP timing (a few minutes).

**🔧 PowerShell** — Run the full evaluation with 12 MP timing

```
.venv\Scripts\python.exe tools/eval.py --timing *> "$env:TEMP\claude\eea02d2d6fbee2a4\[id]\scratchpad\eval_run.txt"; "exit $LASTEXITCODE"
```

<details><summary>result</summary>

```
exit 0
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\results\eval\summary.md`

<details><summary>result</summary>

```
1	# Evaluation headline
2	
3	k = 3.8, spread floor 0.01, alignment homography (sift). MISSING is the positive class. Only `dev` is the headline; `colour-matched` (fakes made by transplanting parts) and `camera-moved` (synthetic moves of the dev photos) are separate groups. One board only: leave-one-board-out was not possible, see the leave-one-part-out section in each board's summary.
4	
5	| board | parts | group | photos | part checks | precision | recall | photos fully correct | false alarms on complete boards | zero-error k range | k inside |
6	|---|---|---|---|---|---|---|---|---|---|---|
7	| test_board_1 | parts | dev | 18 | 108 | 1.000 | 1.000 | 18/18 | 0/18 | 2.982 to 26.691 | yes |
8	| test_board_1 | parts | colour-matched | 22 | 132 | 1.000 | 1.000 | 22/22 | - | 2.658 to 5.780 | yes |
9	| test_board_1 | parts | camera-moved | 90 | 540 | 0.994 | 1.000 | 89/90 | 0/90 | 3.859 to 23.590 | NO |
10	| test_board_1 | parts_experiment | dev | 18 | 198 | 1.000 | 1.000 | 18/18 | 0/33 | 2.982 to 26.691 | yes |
11	| test_board_1 | parts_experiment | colour-matched | 22 | 242 | 1.000 | 1.000 | 22/22 | - | 2.658 to 5.780 | yes |
12	| test_board_1 | parts_experiment | camera-moved | 90 | 990 | 0.994 | 1.000 | 89/90 | 0/165 | 3.859 to 23.590 | NO |
13
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\results\eval\test_board_1\parts_experiment\summary.md`

<details><summary>result</summary>

```
1	# Evaluation: test_board_1, parts_experiment.json
2	
3	k = 3.8; spread floor 0.01; alignment homography (sift); 11 parts; 18 dev photos (headline); 22 colour-matched fakes; 90 camera-moved photos (5 synthetic moves of each dev photo). Only the dev photos count in the headline; the others are separate groups.
4	
5	## 1. Calibration
6	
7	8.1 s for 11 parts.
8	
9	| part | zncc median | zncc spread | core median | core spread | ring kept | reliable | warnings |
10	|---|---|---|---|---|---|---|---|
11	| UP | 0.926 | 0.043 | 0.936 | 0.007 | 91% | yes | - |
12	| U4 | 0.953 | 0.026 | 0.930 | 0.007 | 93% | yes | - |
13	| U2 | 0.974 | 0.012 | 0.803 | 0.005 | 100% | yes | - |
14	| L1 | 0.978 | 0.013 | 0.926 | 0.011 | 100% | yes | - |
15	| Y1 | 0.970 | 0.013 | 0.984 | 0.011 | 97% | yes | - |
16	| D3 | 0.985 | 0.005 | 0.966 | 0.019 | 100% | yes | - |
17	| C5_top | 0.965 | 0.016 | 0.958 | 0.025 | 100% | yes | - |
18	| C7 | 0.968 | 0.014 | 0.969 | 0.026 | 100% | yes | - |
19	| R1 | 0.968 | 0.015 | 0.952 | 0.029 | 100% | yes | - |
20	| R3_b | 0.966 | 0.016 | 0.967 | 0.022 | 100% | yes | - |
21	| R4 | 0.940 | 0.031 | 0.874 | 0.063 | 100% | yes | - |
22	
23	## 2. Accuracy (MISSING = positive)
24	
25	| group | part checks | TP | FP | FN | TN | precision | recall | photos fully correct |
... (163 more lines)
```

</details>

### 🤖 Claude

Results look sound. One tweak: the headline's camera-moved "k inside: NO" needs context (the only error is on a photo the app flags HIGH), so I'll add an errors column that says so.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\eval.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\eval.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\tools\eval.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\eval.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\eval.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\tools\eval.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Re-run eval, then the full test suite

```
.venv\Scripts\python.exe tools/eval.py --timing *> "$env:TEMP\claude\eea02d2d6fbee2a4\[id]\scratchpad\eval_run.txt"; "eval exit $LASTEXITCODE"; .venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 3
```

<details><summary>result</summary>

```
eval exit 0

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
307 passed, 1 warning in 112.11s (0:01:52)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\results\eval\summary.md`

<details><summary>result</summary>

```
1	# Evaluation headline
2	
3	k = 3.8, spread floor 0.01, alignment homography (sift). MISSING is the positive class. Only `dev` is the headline; `colour-matched` (fakes made by transplanting parts) and `camera-moved` (synthetic moves of the dev photos) are separate groups. One board only: leave-one-board-out was not possible, see the leave-one-part-out section in each board's summary.
4	
5	| board | parts | group | photos | part checks | precision | recall | photos fully correct | wrong part verdicts | false alarms on complete boards | zero-error k range | k inside |
6	|---|---|---|---|---|---|---|---|---|---|---|---|
7	| test_board_1 | parts | dev | 18 | 108 | 1.000 | 1.000 | 18/18 | 0 (0 on HIGH-flagged photos) | 0/18 | 2.982 to 26.691 | yes |
8	| test_board_1 | parts | colour-matched | 22 | 132 | 1.000 | 1.000 | 22/22 | 0 (0 on HIGH-flagged photos) | - | 2.658 to 5.780 | yes |
9	| test_board_1 | parts | camera-moved | 90 | 540 | 0.994 | 1.000 | 89/90 | 1 (1 on HIGH-flagged photos) | 0/90 | 3.859 to 23.590 | NO |
10	| test_board_1 | parts_experiment | dev | 18 | 198 | 1.000 | 1.000 | 18/18 | 0 (0 on HIGH-flagged photos) | 0/33 | 2.982 to 26.691 | yes |
11	| test_board_1 | parts_experiment | colour-matched | 22 | 242 | 1.000 | 1.000 | 22/22 | 0 (0 on HIGH-flagged photos) | - | 2.658 to 5.780 | yes |
12	| test_board_1 | parts_experiment | camera-moved | 90 | 990 | 0.994 | 1.000 | 89/90 | 1 (1 on HIGH-flagged photos) | 0/165 | 3.859 to 23.590 | NO |
13	
14	A HIGH-flagged photo shows an amber banner telling the user to retake it (e.g. part of the board left the frame), so its errors are reported, not hidden.
15
```

</details>

**🔧 Grep**

`At 4000|Calibration:|camera-moved photo|Wrong part`

<details><summary>result</summary>

```
3:k = 3.8; spread floor 0.01; alignment homography (sift); 6 parts; 18 dev photos (headline); 22 colour-matched fakes; 90 camera-moved photos (5 synthetic moves of each dev photo). Only the dev photos count in the headline; the others are separate groups.
62:Wrong part verdicts (all groups): 1:
164:- Calibration: 6.2 s (6 parts).
166:- Inspection per camera-moved photo (warped): median 227 ms, max 295 ms.
167:- At 4000x2684 (upscaled): calibration 6.1 s; inspection median 278 ms unmoved, 275 ms moved (rotate 8 deg, zoom 0.85; warped) over 5 photos each; 3 photos per check is about 0.8 s at worst.
```

</details>

### 🤖 Claude

I've built step 5.2 (full eval) and run it. All 307 tests pass, and the results are saved. Since there is only one board, everything below is on board #1.

**Results with SIFT alignment** (11 parts; the 6-part file gives the same picture):

| Group | Photos fully correct | Precision / recall | False alarms on complete boards |
|---|---|---|---|
| Dev photos (headline) | 18/18 | 1.0 / 1.0 | 0 of 33 part checks |
| Colour-matched fakes (separate) | 22/22 | 1.0 / 1.0 | – |
| Camera moved (separate) | 89/90 | 0.994 / 1.0 | 0 of 165 part checks |

- **Camera moved:** 5 synthetic moves of each dev photo. Resize-only alignment gets 0/90 on the same photos.
- **The one error:** U4 is flagged as missing when the photo is rotated 3° and part of U4 leaves the frame. The app flags that photo HIGH (amber banner, "retake").

**What leave-one-part-out shows** (my stand-in for leave-one-board-out):
- I picked k each time from the other 10 parts, and it came out between 4.22 and 5.08.
- That k gave **0 errors** on the part left out, for every part.
- So a k chosen without seeing a part still works on that part. That's the closest I can get to "carries over to a new board" with one board.

**Floor and ceiling:**
- **Range of k with zero errors:** 2.98 to 5.78.
  - The lowest working k is set by U4: its worst score while present is 2.98.
  - The highest working k (the ceiling) is set by UP in the "same colour with pads" fakes: the smallest score while missing is 5.78.
  - Our k = 3.8 has 0.82 of room below and 1.98 above.
  - On the dev photos alone the ceiling would be 26.7, so the colour-matched fakes are what limit how high k can go.
- **Spread floor:** with no floor, 0.005, 0.01 or 0.02, the zero-error range is identical. At 0.03 it narrows to 2.63–4.34. So 0.01 has no effect on the results today; it only guards parts whose scores barely vary between test copies.

**Timing (SIFT), at 4000×2684:**
- calibration takes 6 s with 6 parts and 16 s with 11;
- each photo takes about 280–290 ms, moved or not, so about 0.9 s for 3 photos.

## ⛔ Your decision
1. **k:** keep 3.8? I recommend yes: it sits inside every zero-error range on still photos, and leave-one-part-out gave no errors.
2. **Spread floor:** keep 0.01? I recommend yes: the floor sweep shows it doesn't change any result.
3. **Single board:** I'll record "no leave-one-board-out, only one board; leave-one-part-out used instead" as a known limitation.

**Files changed:**
- [tools/eval.py](tools/eval.py): new camera-moved group, leave-one-part-out, spread-floor sweep, 12 MP timing for moved photos, and a summary table across both part files. `--no-moves` skips the camera-moved group.
- [tests/test_eval.py](tests/test_eval.py): 7 new tests.
- `results/eval/`: regenerated, with the summary table in `results/eval/summary.md`.
- Local docs: CP9 marked done in ROADMAP (SIFT chosen, alignment in), and DECISIONS #12 updated to say SIFT was chosen.

**Choices I made myself:**
- The k picked from the other parts is the middle of their zero-error range.
- Floor values swept: none, 0.005, 0.01, 0.02 and 0.03.
- I copied `camera_move` into tools so tools doesn't import from tests.

Once you decide, I'll log it in DECISIONS.md, AI_COLLAB.md and ROADMAP.md.

Suggested commit: `step 5.2: full eval with camera-moved group, leave-one-part-out, spread-floor sweep`
