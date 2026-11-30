# PCB Inspector

An offline web app that finds missing parts on a printed circuit board.

1. Upload one photo of a good board (the **reference**).
2. Draw a box around each part you care about and name it. You do this once per board.
3. Upload up to 3 **test photos** of the same board, taken from about the same camera position.

For each test photo the app says which named parts are missing and shows where. If nothing is missing it shows a green **OK**.

It runs entirely on your own computer. There are no network calls, CDNs or telemetry, and the server listens on `127.0.0.1` only.

Take-home Task B (Data Analytics / ML internship).

---

## Quick start (Windows)

You need **Python 3.14** installed from python.org, so that the `py` launcher works.

```
run.bat
```

`run.bat` does the following:
1. Checks that Python 3.14 is installed.
2. Creates `.venv` the first time.
3. Installs the pinned dependencies (`requirements.txt` + `constraints.txt`). It does this only when one of those files changes.
4. Starts the server on `127.0.0.1` (port 8000, or a free one if 8000 is taken) and opens your browser.

- **First run:** needs internet once, for `pip install`.
- **After that:** the app runs with Wi-Fi off. All JavaScript, CSS and fonts are inside `static/`, including Konva, which is copied into `static/vendor/` rather than loaded from the web.

To stop the app, close the console window.

### Manual setup (any OS)

```
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -c constraints.txt
.venv\Scripts\python -m app
```

---

## Using it

### 1 Set up a board

1. **Upload the reference photo.** JPG, PNG or WebP, up to 30 MB and 50 MP. Take it from the same camera position you will use for the test photos.
2. **Draw a box around each part.** Drag on the photo to draw a box, then type a name for it in the parts panel.
   - Delete removes the selected box.
   - Esc deselects it.
   - Scroll zooms.
   - Space + drag pans the view.
3. **Save board.** The app calibrates each part from the reference photo. This takes about 6–16 s and a progress bar shows how far it has got. Parts that will be hard to judge get a warning here, for example a part that is too small or one that looks like the board around it.
4. **Go to inspect.**

Saved boards stay in `profiles/`. You can reopen one from the board menu without drawing the boxes again.

### 2 Inspect

1. Pick up to 3 test photos and press **Check photos**.
2. Each photo gets its own result:
   - **"N missing"** (cross icon): the missing parts are listed and drawn on the photo with a thick box, a cross and the part's name. Present parts get a thin box.
   - **OK** (check icon): every part was found and nothing looked wrong with the photo.
   - **A banner** above the photo when something about the photo may affect the result. Examples: much darker than the reference, blurry, the camera moved, or a part outside the frame. The banner says what to do, usually "retake". When the problem is serious, the boxes are greyed out and the headline reads "OK, check photo".
3. **Details** (collapsed by default) lists, for each part, how far each of the two checks fell below normal and which check decided the verdict.

The app never discards a result. Even a photo with a serious warning gets OK or MISSING plus every part's result, because a missed part is the expensive error.

Status is never shown by colour alone. Every status also has a word, an icon or a different line thickness or style, so the app can be used by someone who is colour-blind.

---

## How it works

This is a short summary. [ARCHITECTURE.md](ARCHITECTURE.md) has the full pipeline, the trade-offs and the data and API formats.

The app uses classical computer vision only (OpenCV + NumPy), with no trained model. One good photo per board is all it needs.

1. **Line up the photo.** SIFT keypoints are matched between the test photo and the reference, and a homography is fitted with MAGSAC. That fit undoes camera shift, rotation, zoom and tilt.
   - Before it is used, the fit is sanity-checked: enough consistent matches, sensible zoom, no mirror image, and it must cover the board.
   - If the fit fails those checks, the photo is only resized and gets a warning.
2. **Two checks per part, both "higher = present":**
   - **ZNCC** (normalized cross-correlation in grey) searches a small window around the box. It finds where the part is and how well its shape matches. It ignores brightness changes.
   - **Core vs ring** compares the colours in the middle of the box with the board just around it, in the same photo. If the part is gone, the centre looks like bare board.
   - In short: *pins locate, centre decides.*
3. **Normalized drop.** When you save a board, each part is calibrated from 200 slightly jittered copies of the reference: shifted, rotated, brightened and blurred a little. That gives a "normal" median and spread for each check.
   - In a test photo, `drop = (median − score) / spread`.
   - A part is **MISSING if either check drops more than k = 3.8 spreads**.
   - Because the drop is divided by each part's own spread, one k works for both large chips and tiny resistors.
4. **Photo-quality caveats** (camera moved, part out of frame, too dark/bright, blurry, many parts missing, stretched, unreliable part) add a plain-English warning. They never change a verdict.

---

## Results

These numbers are from `python tools/eval.py --timing` on dev board #1, with 11 annotated parts. The full tables are in [results/eval/summary.md](results/eval/summary.md).

| Photos | Photos fully correct | Precision / recall (MISSING) | False alarms on complete boards |
|---|---|---|---|
| Dev photos (headline) | 18/18 | 1.00 / 1.00 | 0 of 33 part checks |
| Colour-matched fakes (part replaced by plain board colour) | 22/22 | 1.00 / 1.00 | – |
| Synthetic camera moves (shift, rotate 3–8°, zoom 0.8, tilt) | 89/90 | 0.99 / 1.00 | 0 of 165 part checks |

- **Camera moves:** the one error is a part rotated partly out of the frame, and the app flags that photo HIGH ("retake"). With resize-only alignment, the same 90 photos score 0/90.
- **Choice of k:** any k from 2.98 to 5.78 gets every still photo right; k = 3.8 sits inside that range.
- **Leave-one-part-out:** k was picked from 10 parts and then tested on the 11th. That gave 0 errors for every part.
- **Speed at 12 MP:** calibrating a board takes 6–16 s and checking a photo about 0.3 s.

---

## Repository layout

```
app/            FastAPI layer: routes, request checks, profile storage, calibration jobs (no CV maths)
cv/             pure OpenCV + NumPy: loading, alignment, scoring, calibration, inspection; config.py holds every tunable number
static/         the web page: plain HTML/CSS/JS + Konva (vendored), fonts; no build step
tests/          pytest (307 tests); API tests use a temporary profile folder
tools/          dev scripts: eval.py, experiments, score dumps
data/dev/       dev board #1: reference, test photos, parts.json, labels.json (ground truth)
results/        saved experiment and evaluation outputs
profiles/       saved boards (created at runtime, not committed)
chat_history/   exported AI-assistant sessions (see AI_COLLAB.md)
```

### Developer commands

```
.venv\Scripts\python -m pytest -q              # all tests
.venv\Scripts\python tools\eval.py --timing    # full evaluation -> results/eval/
```

---

## Docs

- [ARCHITECTURE.md](ARCHITECTURE.md): the pipeline, its trade-offs, and the data formats and API.
- [RESEARCH.md](RESEARCH.md): the papers and articles behind the choices.
- [AI_COLLAB.md](AI_COLLAB.md): how I worked with the AI assistant: the decisions and chat excerpts.
- [DESIGN.md](DESIGN.md): the UI design rules.

---

## Known limitations

- **Evaluated on one board.** Only one dev board was available, so leave-one-board-out could not run. Leave-one-part-out was used instead: k chosen from 10 parts got the 11th right for every part. How well k = 3.8 carries over to a different board is untested.
- **Alignment is tested on synthetic camera moves only.** No real re-shot photos were available.
  - Feature-based alignment (keypoints → homography) undoes shift, rotation, zoom and tilt.
  - On 18 dev photos × 5 synthetic moves (up to 8° rotation, 0.8× zoom, tilt), every verdict was right except where a part left the frame, and that photo is flagged.
  - A real camera move also brings parallax on tall parts (a homography assumes a flat board) and lighting changes, which synthetic warps don't have.
- **Parts outside the photo.** If the photo is framed tighter than the reference, a part partly outside it reads as missing. The photo gets the "camera moved" warning naming that part ("Part of the board is outside this photo (U4) ...").
- **When alignment can't find a believable fit,** for example a very different view, heavy blur or a different board:
  - The photo is checked as taken (resize-only), with the warning "Couldn't line the photo up with the reference ...".
  - Only drift within ±1.5% of the long side is then absorbed. A 3° rotation gives mostly MISSING plus "Many parts are missing".
- **Few annotated parts weaken the edge check.** This is the camera-moved check used when alignment falls back. It fires when at least max(2, 30% of the parts) are found at the edge of their search area, so with 2 or 3 parts, both or 2 of 3 must hit the edge.
- **Lighting and focus outside the calibrated range.** Calibration covers ±15% brightness and blur up to σ 1 px.
  - Much darker or brighter photos (×0.6 / ×1.4) and strong blur (σ 3) can give false MISSING.
  - They get a warning ("Photo is much darker/brighter/blurrier than the reference ... Retake ..."), but the verdicts are not changed.
- **Clipped highlights.** At +60% exposure, bright parts such as a shiny metal can clip at 255 and lose edge contrast. The sharpness ratio drops to about 0.56. That is still far above the blur limit, so only the brightness warning fires.
- **First install needs internet.** `pip install` runs once. After that the app is fully offline.
