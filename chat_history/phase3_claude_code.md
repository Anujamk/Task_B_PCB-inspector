# Phase 3 - Claude Code session (API: steps 3.1-3.4, CP5)

_Exported from the Claude Code session log. Internal reasoning, system context and long tool outputs are trimmed; personal identifiers are redacted._

---

## 🧑 User

1. yes pin both 2. ok 3. use the browsers

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\requirements.txt`

<details><summary>result</summary>

```
1	fastapi==0.165.0
2	uvicorn==0.54.0
3	python-multipart==0.0.34
4	numpy==2.5.5
5	opencv-python-headless==5.1.0.95
6	pytest==9.2.0
7
```

</details>

### 🤖 Claude

python-multipart is already pinned, so only Pydantic is added.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\requirements.txt`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\requirements.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\app\schemas.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\schemas.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\schemas.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\schemas.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\schemas.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now the schema tests.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_schemas.py`

**🔧 PowerShell** — Run schema tests

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q tests\test_schemas.py 2>&1 | Select-Object -Last 20
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_schemas.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
.............                                                            [100%]
13 passed in 2.94s
```

</details>

### 🤖 Claude

Schema tests pass (13 of 13). Now generating real example JSON for the CP5 review.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_examples.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_examples.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Generate example API JSON from real results

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_examples.py" > "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_examples.md"; Get-Content "C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_examples.md" | Select-Object -Skip 0 -First 400
```

<details><summary>result</summary>

```
#### PUT /profiles/{id}/parts -> CalibrationReport (2 of 6 parts shown)

'''json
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
      "zncc": {
        "median": 0.9255,
        "spread": 0.043
      },
      "core": {
        "median": 0.9164,
... (374 more lines)
```

</details>

### 🤖 Claude

The examples look right. I'll put them in ARCHITECTURE.md with short number arrays kept on one line, so the section stays readable.

**🔧 Edit**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_examples.py`

<details><summary>result</summary>

```
The file C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_examples.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Regenerate compact API examples

```
cd "c:\Studies\Projects\pcb-inspector"; $sp="C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; .\.venv\Scripts\python.exe "$sp\api_examples.py" | Out-File -Encoding utf8 "$sp\api_examples.md"; (Get-Content "$sp\api_examples.md").Count; Get-Content "$sp\api_examples.md" | Select-Object -First 30
```

<details><summary>result</summary>

```
294

#### PUT /profiles/{id}/parts -> CalibrationReport (2 of 6 parts shown)

'''json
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
... (6 more lines)
```

</details>

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_header.md`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\api_header.md (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Append API section to ARCHITECTURE.md and run tests

```
cd "c:\Studies\Projects\pcb-inspector"; $sp="C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; $add = (Get-Content -Raw -Encoding utf8 "$sp\api_header.md") + (Get-Content -Raw -Encoding utf8 "$sp\api_examples.md"); $add = $add.TrimStart([char]0xFEFF); $cur = Get-Content -Raw -Encoding utf8 ARCHITECTURE.md; [IO.File]::WriteAllText("$PWD\ARCHITECTURE.md", $cur.TrimEnd() + "`n" + $add, (New-Object Text.UTF8Encoding $false)); (Get-Content ARCHITECTURE.md).Count; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2; git status --short
```

<details><summary>result</summary>

```
413
......................                                                   [100%]
166 passed in 48.63s
 M ARCHITECTURE.md
 M requirements.txt
?? app/schemas.py
?? chat_history/phase2_claude_code.md
?? tests/test_schemas.py
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\ROADMAP.md`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\ROADMAP.md has been updated successfully.
```

</details>

### 🤖 Claude

Step 3.1 is done and all 166 tests pass. This is ⛔ **CP5**: please review the JSON contract, because the UI will be built on it.

## What changed
- **`requirements.txt`:** pinned `pydantic==2.14.4`. `python-multipart==0.0.34` was already pinned.
- **[app/schemas.py](app/schemas.py):** the Pydantic models, plus the functions that convert `cv/` results into them (`cv/` itself is unchanged).

  | Model | Used for |
  |---|---|
  | `PartsIn` / `PartIn` | `PUT /parts`; validated with the same rules and messages as `parts.json` |
  | `CalibrationStatus` | state `none`, `running`, `ready` or `failed`, plus progress, notice, error and elapsed time |
  | `CalibrationReport` | the `PUT /parts` response |
  | `ProfileSummary` / `Profile` | `GET /profiles` and `GET /profiles/{id}` |
  | `InspectResponse` → `PhotoResultOut` → `PartResultOut` | `POST /inspect` |

  - HIGH caveats are sorted first, so the banner can show `caveats[0]`.
  - Scores are rounded to 4 decimals.
- **[tests/test_schemas.py](tests/test_schemas.py), 13 tests:**
  - a real result round-trips through JSON unchanged;
  - HIGH caveats come first and mark the result untrustworthy;
  - invalid values are rejected;
  - invalid part lists get the `parts.json` messages.
- **[ARCHITECTURE.md](ARCHITECTURE.md), new section "API (draft for CP5)":** the endpoint table, the error codes, and real example JSON from board #1:
  - the calibration report, plus the "running" and "recalibrated" states;
  - a profile and the profile list;
  - an inspect response with three photos: OK, MISSING, and a camera-moved HIGH caveat.

## Points to check in the contract
1. **`POST /profiles` returns the whole `Profile`** (including the `id`), not just the id. The UI can go straight to annotation without a second request.
2. **Background recalibration needs no extra endpoint.** It shows up in `GET /profiles/{id}` as `calibration.status`. The `notice` is shown once, and the UI polls while `state = "running"`.
3. **`POST /inspect` waits if calibration is still running,** rather than returning an error.
4. **Photo coordinates:** inspect results carry each photo's `image_size`. Boxes are in that photo's full-resolution pixels, and the UI scales them onto the photo it shows.
5. **Endpoint paths:** the table and CLAUDE.md say `/profiles/...`, but the example `display_url` is `/api/profiles/...`, matching the existing `/api/health`. I'd put everything under `/api/`.

## Uncommitted
- `requirements.txt`
- `app/schemas.py`
- `tests/test_schemas.py`
- `ARCHITECTURE.md`
- `chat_history/phase2_claude_code.md`, the phase 2 log, which you wanted to look over before it goes public.

ROADMAP 3.1 is ticked (local only).

Suggested commit: `step 3.1: app/schemas.py API contract (Pydantic) + examples for CP5`, with the chat log as a separate commit, `phase 2: chat log`.

---

## 🧑 User

CP5 ok, use /api/, commit and push

**🔧 Grep**

``(POST|GET|PUT) /profiles`

<details><summary>result</summary>

```
ARCHITECTURE.md:109:| `POST /profiles` | multipart: `reference` image, optional `name` (default: file name) | `Profile` (with its new `id`, a short random hex id) |
ARCHITECTURE.md:110:| `GET /profiles` | | `list[ProfileSummary]` |
ARCHITECTURE.md:111:| `GET /profiles/{id}` | | `Profile`, incl. `calibration` (`CalibrationReport`). Loading a profile whose calibration is out of date starts recalibration in the background: `state = "running"` with `progress`, then `notice = "Board recalibrated (settings changed)"`, shown once |
ARCHITECTURE.md:112:| `PUT /profiles/{id}/parts` | `PartsIn` `{parts: [{name, box}]}`, boxes in full-res reference px | `CalibrationReport` (calibrates, then saves `parts.json` + `calibration.json`) |
ARCHITECTURE.md:113:| `POST /profiles/{id}/inspect` | multipart: 1-3 `photos` | `InspectResponse` `{photos: [PhotoResultOut]}`, in upload order; waits if calibration is still running. Field rules: "Inspect result" above |
CLAUDE.md:35:- `POST /profiles` (reference upload) → profile id
CLAUDE.md:36:- `GET /profiles`, `GET /profiles/{id}`
CLAUDE.md:37:- `PUT /profiles/{id}/parts` (boxes + names) → runs calibration, returns per-part warnings
CLAUDE.md:38:- `POST /profiles/{id}/inspect` (≤3 photos) → per photo: overall verdict (OK/MISSING, never "not inspected"), display (ok_green/ok_amber/missing), results_trustworthy, caveats [{code, severity high|warning, message}], checks (edge count/threshold, brightness, sharpness ratios), alignment status, per part: name, expected_box + matched_box + offset (test-photo px), verdict, zncc, core-vs-ring, both drops, k (and which check triggered). Details: ARCHITECTURE.md "Inspect result".
```

</details>

**🔧 Grep**

`(POST|GET|PUT) /profiles`

<details><summary>result</summary>

```
41:    """Body of PUT /profiles/{id}/parts. Checked against the reference size by ``check_parts``."""
86:    """Response of PUT /profiles/{id}/parts (and the calibration part of GET /profiles/{id})."""
110:    """One entry of GET /profiles."""
120:    """GET /profiles/{id} (and POST /profiles, which returns the new profile incl. its id):
190:    """Response of POST /profiles/{id}/inspect: one entry per photo, in upload order."""
```

</details>

**🔧 PowerShell** — Prefix all endpoint paths with /api/ in docs and schemas

```
cd "c:\Studies\Projects\pcb-inspector"; foreach ($f in "ARCHITECTURE.md","CLAUDE.md","app\schemas.py","ROADMAP.md") { $t = [IO.File]::ReadAllText("$PWD\$f"); $n = ([regex]::Matches($t, '(POST|GET|PUT) /profiles')).Count; $t = [regex]::Replace($t, '(POST|GET|PUT) /profiles', '$1 /api/profiles'); $t = $t.Replace('`POST /api/profiles/{id}/inspect`, image routes', '`POST /api/profiles/{id}/inspect`, image routes'); [IO.File]::WriteAllText("$PWD\$f", $t, (New-Object Text.UTF8Encoding $false)); "$f : $n" }; Select-String -Path CLAUDE.md -Pattern '/api/profiles' | ForEach-Object { $_.Line.Substring(0, [Math]::Min(70, $_.Line.Length)) }
```

<details><summary>result</summary>

```
ARCHITECTURE.md : 10
CLAUDE.md : 5
app\schemas.py : 7
ROADMAP.md : 5
- `POST /api/profiles` (reference upload) → profile id
- `GET /api/profiles`, `GET /api/profiles/{id}`
- `PUT /api/profiles/{id}/parts` (boxes + names) → runs calibration, r
- `POST /api/profiles/{id}/inspect` (≤3 photos) → per photo: overall v
```

</details>

**🔧 PowerShell** — Mark API section agreed, test, commit 3.1 and push

```
cd "c:\Studies\Projects\pcb-inspector"; $t = [IO.File]::ReadAllText("$PWD\ARCHITECTURE.md"); $t = $t.Replace("## API (draft for CP5)", "## API (agreed at CP5; all paths under /api/)"); [IO.File]::WriteAllText("$PWD\ARCHITECTURE.md", $t, (New-Object Text.UTF8Encoding $false)); .\.venv\Scripts\python.exe -m pytest -q tests\test_schemas.py 2>&1 | Select-Object -Last 1; git add requirements.txt app/schemas.py tests/test_schemas.py ARCHITECTURE.md CLAUDE.md; git commit -q -m "step 3.1: app/schemas.py API contract (Pydantic) + examples, CP5 agreed (paths under /api/)" -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git push origin main 2>&1 | Select-Object -Last 1; git log --oneline -1; git status --short
```

<details><summary>result</summary>

```
13 passed in 2.96s
warning: in the working copy of 'ARCHITECTURE.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/schemas.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_schemas.py', LF will be replaced by CRLF the next time Git touches it
   97e95a2..5805bd1  main -> main
5805bd1 step 3.1: app/schemas.py API contract (Pydantic) + examples, CP5 agreed (paths under /api/)
?? chat_history/phase2_claude_code.md
```

</details>

### 🤖 Claude

Step 3.1 is pushed. Now the phase 2 chat log, as a separate commit.

**🔧 PowerShell** — Commit and push the phase 2 chat log

```
cd "c:\Studies\Projects\pcb-inspector"; git add chat_history/phase2_claude_code.md; git commit -q -m "phase 2: chat log" -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git push origin main 2>&1 | Select-Object -Last 1; git log --oneline -1
```

<details><summary>result</summary>

```
warning: in the working copy of 'chat_history/phase2_claude_code.md', LF will be replaced by CRLF the next time Git touches it
   5805bd1..54a29ce  main -> main
54a29ce phase 2: chat log
```

</details>

### 🤖 Claude

CP5 is agreed, every endpoint path is now under `/api/`, and both commits are pushed to origin.

- **`5805bd1` step 3.1:**
  - `app/schemas.py` and `tests/test_schemas.py`, with `pydantic` pinned in `requirements.txt`;
  - ARCHITECTURE.md: the API section is marked agreed at CP5, with paths under `/api/`;
  - CLAUDE.md: the API contract now uses `/api/` paths.

  The schema docstrings use the new paths too. ROADMAP has the same change, but it's gitignored, so that stays local.
- **`54a29ce` phase 2: chat log**, which went through this time.

Next is **3.2, profile storage**: `profiles/<id>/` with `reference.jpg`, `display.jpg`, `parts.json` and `calibration.json`, including the background recalibration you asked for. I'll post a plan for it when you're ready.

---

## 🧑 User

plan 3.2

**🔧 Grep**

`profiles`

<details><summary>result</summary>

```
11:# Runtime data: saved board profiles (keep the folder itself)
12:profiles/*
13:!profiles/.gitkeep
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\cv\io.py`

<details><summary>result</summary>

```
28	
29	class ImageLoadError(ValueError):
30	    """The input is empty, not an image, or in an unsupported format."""
31	
32	
33	@dataclass(frozen=True)
34	class LoadedImage:
35	    """An upright BGR image plus the facts about the file it came from."""
36	
37	    image: np.ndarray  # H x W x 3, uint8, BGR, upright (EXIF rotation applied)
38	    format: str  # "jpeg" | "png" | "webp", detected from the file's magic bytes
39	    orientation: int  # EXIF Orientation tag value (1 = upright / no tag)
40	    byte_size: int
41	
42	    @property
43	    def width(self) -> int:
44	        return int(self.image.shape[1])
45	
46	    @property
47	    def height(self) -> int:
48	        return int(self.image.shape[0])
49	
50	    @property
51	    def was_rotated(self) -> bool:
52	        """True if EXIF asked for a rotation/flip, i.e. the pixels were turned on load."""
... (5 more lines)
```

</details>

### 🤖 Claude

# Plan: step 3.2, profile storage and background recalibration

No FastAPI in this step: the endpoints come in 3.3, and these modules stay plain Python so they're easy to test. `profiles/` is already gitignored, apart from its `.gitkeep`.

## `app/storage.py`: profiles on disk
- **`ProfileStore(root=profiles/)`** with `create(reference_bytes, name)`, `list()`, `get(id)` and `save_parts(id, parts, calibration)`.
- **Ids:** `secrets.token_hex(4)`, 8 hex characters.
  - Every lookup checks the id against `^[0-9a-f]{8}$`, so a crafted id like `../..` can't reach outside `profiles/`.
  - An unknown id raises `ProfileNotFound`, which 3.3 turns into a 404.
- **`create`:** `load_image(bytes)` validates the file and fixes EXIF rotation. Then it writes:
  - the reference (see question 1);
  - `display.jpg` via `make_display_copy` and `encode_jpeg`;
  - `meta.json` with id, name, created_at, image_size, display_size and display_scale (see question 2).
- **`save_parts`:** writes `parts.json` and `calibration.json` only after calibration succeeds.
  - Each is written to a temporary file and then swapped in with `os.replace`, so a crash mid-write never leaves a half-written file.

## `app/calibration_jobs.py`: background recalibration
- **`CalibrationManager`:** one background thread per running job, at most one job per profile, with a lock per profile.
  - **State per profile:** `none`, `running` (with `progress` from the `calibrate(progress=...)` callback), `ready`, or `failed` (with a plain-English error).
- **`ensure_current(id)`** is called when a profile is loaded (`GET /api/profiles/{id}`). It starts recalibration in the background when the profile has parts and:
  - `calibration.json` is missing or unreadable, or
  - it's out of date (`is_current` fails, or the parts changed).
  - When the job finishes, it saves `calibration.json` and sets `notice = "Board recalibrated (settings changed)"` (or "(parts changed)").
- **`calibrate_now(id, parts)`** for `PUT /parts`: it runs as a job too, so a `GET` can show progress while the PUT is running. The PUT waits for it and returns the report.
- **`inspector(id)`** for `POST /inspect`: it waits if a job is running, then returns a cached `Inspector`.
  - The `Inspector` is built once per profile and calibration, which saves reloading a 12 MP reference on every inspect.
- **A server restart forgets running jobs.** The next load sees the calibration missing or out of date and starts again, so nothing is lost.

## Tests
Both test files use `tmp_path`, never the real `profiles/`.
- **`tests/test_storage.py`:**
  - create from a JPEG with an EXIF rotation, and check the stored size is upright;
  - display copy and scale;
  - list and get;
  - an invalid or unknown id is rejected;
  - parts and calibration round-trip;
  - writes leave no half-written file behind.
- **`tests/test_calibration_jobs.py`:**
  - out-of-date settings → background job → notice;
  - the notice is delivered once;
  - progress is visible while the job runs;
  - inspect waits for a running job;
  - a corrupt `calibration.json` triggers recalibration;
  - a failed job gets `state = "failed"` with a message;
  - PUT calibration is reported through the same state.

## Questions
1. **How to store the reference.** The locked decision says `reference.jpg`. I'd store the **uploaded bytes unchanged**, under their real extension (`reference.jpg`, `.png` or `.webp`), with the file name recorded in `parts.json` (`"reference"`).
   - **Why:** there's no re-compression, and EXIF rotation is applied on every load, the same way as for dev boards.
   - **The alternative** is to re-encode every upload as an upright `reference.jpg` (JPEG quality 95). That loses a little quality, once.

   Which do you prefer?
2. **`meta.json`** is a new file in each profile folder: name, created time, sizes. It isn't in the locked file list (`reference`, `display.jpg`, `parts.json`, `calibration.json`). OK to add?
3. **Where the upload limits live:** max 3 photos, max file size (I'd suggest 30 MB), max image pixels (I'd suggest 50 MP).
   - CLAUDE.md says tunable numbers live in `cv/config.py`, so I'd add an "API limits" section there.
   - The alternative is a small `app/config.py`.
4. **When the notice clears.** The notice ("Board recalibrated…") is cleared after it has been sent once, in either a `GET /api/profiles/{id}` response or an inspect response. OK?

---

## 🧑 User

answer in short. can we handle all types: .jpg, .png or .webp right now or do we need a specific type of image for the app to work in tis current condition?

**🔧 Grep**

`def detect_format|return "|orientation =|webp|png|HEIC|heic`

<details><summary>result</summary>

```
26:SUPPORTED_FORMATS = ("jpeg", "png", "webp")
38:    format: str  # "jpeg" | "png" | "webp", detected from the file's magic bytes
56:def detect_format(data: bytes) -> str | None:
59:        return "jpeg"
61:        return "png"
63:        return "webp"
121:            "iPhone HEIC photos must be converted to JPG first)"
128:    orientation = read_jpeg_orientation(data) if fmt == "jpeg" else 1
```

</details>

### 🤖 Claude

Yes, all three work right now. No specific type is needed.

- **What's accepted:** `cv/io.py` recognises JPEG, PNG and WebP from the file contents, not the extension, so a misnamed file still works. The dev board itself uses `.webp` and `.png` files.
- **What's rejected:** anything else, with a clear message. That includes iPhone HEIC photos, which must be converted to JPG first.
- **One difference: rotation.** EXIF rotation is read only from JPEGs. A PNG or WebP that carries a rotation tag would load sideways. That's rare in practice, since phone cameras save JPEG (or HEIC) and editors usually save rotated pixels.

So storing the uploaded bytes unchanged under their real extension (question 1) works for all three.

---

## 🧑 User

answer in short. in 3. is the upload limit for test photos or the reference?

### 🤖 Claude

Both, but they're separate rules:

- **Max 3 photos** applies only to test photos, per inspect request. The reference is always one file.
- **Max file size (30 MB) and max pixels (50 MP)** apply to every uploaded image: the reference and each test photo.

The size and pixel limits protect the server from huge or malformed files. A normal 12 MP phone photo is about 3–8 MB, well under both.

---

## 🧑 User

can it handle 5 uploads for test?

### 🤖 Claude

Technically yes. Five photos at 12 MP would take well under a second to inspect (about 70–90 ms each, plus about 60 ms each to decode) and need about 200 MB of memory. The limit would just be one config number.

But the brief, the API contract and CLAUDE.md all say **up to 3 test photos**, so 3 is the requirement for the demo. Allowing 5 would change the API contract, which needs your approval. I'd keep 3 to match the brief, unless you want to go beyond it on purpose.

---

## 🧑 User

1. original bytes 2. yes 3. yes, use max 3 and the suggested lmits 4.OK

### 🤖 Claude

Implementing 3.2: config limits first, then storage, then the job manager.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\cv\config.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\app\storage.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\cv\config.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\app\storage.py (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

Now the background calibration manager.

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\app\calibration_jobs.py`

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\app\calibration_jobs.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\calibration_jobs.py`

**🔧 Grep**

`class InspectResponse`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\calibration_jobs.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
189:class InspectResponse(BaseModel):
190-    """Response of POST /api/profiles/{id}/inspect: one entry per photo, in upload order."""
191-
192-    photos: list[PhotoResultOut]
193-
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

<details><summary>result</summary>

```
186	        return sorted(v, key=lambda c: c.severity != "high")
187	
188	
189	class InspectResponse(BaseModel):
190	    """Response of POST /api/profiles/{id}/inspect: one entry per photo, in upload order."""
191	
192	    photos: list[PhotoResultOut]
193
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\schemas.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\schemas.py has been updated successfully.
```

</details>

### 🤖 Claude

Now the tests. Checking whether test_io.py already has a helper that builds a JPEG with an EXIF rotation.

**🔧 Grep**

`^def |exif`

<details><summary>result</summary>

```
1:"""Tests for cv/io.py: decoding, EXIF rotation, display copy, error handling."""
26:def make_marked_image(w: int = 200, h: int = 100) -> np.ndarray:
33:def exif_app1(orientation: int, endian: str = "<") -> bytes:
34:    """Minimal EXIF APP1 segment holding only the Orientation tag."""
39:    payload = b"Exif\x00\x00" + tiff + ifd
43:def jpeg_with_orientation(img: np.ndarray, orientation: int, endian: str = "<") -> bytes:
47:    return jpg[:2] + exif_app1(orientation, endian) + jpg[2:]  # right after SOI
50:def red_centre(img: np.ndarray) -> tuple[float, float]:
56:# --- EXIF rotation (roadmap check: "rotated phone photo loads upright") -------
69:def test_exif_rotation_is_applied(orientation: int, endian: str) -> None:
82:def test_jpeg_without_exif_reports_orientation_1() -> None:
87:def test_broken_exif_does_not_block_loading() -> None:
89:    broken = jpg[:2] + b"\xff\xe1\x00\x10Exif\x00\x00XXXXXXXX" + jpg[2:]
96:def test_formats_load_as_bgr(ext: str, fmt: str) -> None:
104:def test_grayscale_and_alpha_become_3_channel() -> None:
111:def test_load_from_path(tmp_path: Path) -> None:
122:def test_bad_input_raises(data: bytes, msg: str) -> None:
127:def test_detect_format_ignores_name() -> None:
134:def test_display_copy_shrinks_long_side() -> None:
141:def test_display_copy_never_enlarges() -> None:
150:def test_all_dev_images_load_at_reference_size() -> None:
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_storage.py`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_calibration_jobs.py`

**🔧 PowerShell** — Run storage and calibration job tests

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q tests\test_storage.py tests\test_calibration_jobs.py 2>&1 | Select-Object -Last 30
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_storage.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_calibration_jobs.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
.................                                                        [100%]
17 passed in 6.02s
```

</details>

### 🤖 Claude

All 17 new tests pass. Updating the docs: the profile folder now has `meta.json` and the reference keeps its real extension.

**🔧 Grep**

`reference\.jpg|Always `reference`

<details><summary>result</summary>

```
ARCHITECTURE.md:23:| `reference` | File name of the reference image in the same folder. Always `reference.jpg` in app profiles; kept anyway so dev boards and profiles share one format. |
CLAUDE.md:31:7. On-disk profiles (`profiles/<id>/reference.jpg`, `display.jpg`, `parts.json`, `calibration.json`). Formats in ARCHITECTURE.md "Data formats". Boxes in **full-res reference pixels**. Per-part scale `s = min(1, 96 / short_side)` (96 chosen over 48, AI_COLLAB decision 7), same `s` for reference/calibration/test crops, `INTER_AREA`. Search tolerance in full-res px × s. Fix EXIF rotation on load.
```

</details>

**🔧 PowerShell** — Update ARCHITECTURE and CLAUDE.md for the profile folder layout

```
cd "c:\Studies\Projects\pcb-inspector"; $t = [IO.File]::ReadAllText("$PWD\ARCHITECTURE.md"); $t = $t.Replace('| `reference` | File name of the reference image in the same folder. Always `reference.jpg` in app profiles; kept anyway so dev boards and profiles share one format. |', '| `reference` | File name of the reference image in the same folder. In app profiles `reference.jpg`, `.png` or `.webp`: the uploaded bytes, unchanged (no re-compression; EXIF rotation is applied on every load). |'); $t = $t.Replace("### ``parts.json``: the annotation", "### Profile folder (``profiles/<id>/``)`n`n| File | Written by | Content |`n|---|---|---|`n| ``reference.<jpg/png/webp>`` | ``POST /api/profiles`` | the uploaded reference, byte for byte |`n| ``display.jpg`` | ``POST /api/profiles`` | downscaled upright copy for the browser (long side 1600) |`n| ``meta.json`` | ``POST /api/profiles`` | ``id``, ``name``, ``created_at``, ``reference`` (file name), ``image_size``, ``display_size``, ``display_scale`` |`n| ``parts.json`` | ``PUT /api/profiles/{id}/parts`` | the annotation (below), saved only after its calibration succeeds |`n| ``calibration.json`` | calibration (PUT parts, or background recalibration) | below |`n`nEvery file is written to a ``.tmp`` file first and swapped in with ``os.replace``.`n`n### ``parts.json``: the annotation"); $t = $t.Replace('| `POST /api/profiles/{id}/inspect` | multipart: 1-3 `photos` | `InspectResponse` `{photos: [PhotoResultOut]}`, in upload order;', '| `POST /api/profiles/{id}/inspect` | multipart: 1-3 `photos` | `InspectResponse` `{photos: [PhotoResultOut], notice}`, in upload order (`notice`: the one-time recalibration message, if not yet shown);'); [IO.File]::WriteAllText("$PWD\ARCHITECTURE.md", $t, (New-Object Text.UTF8Encoding $false)); $c = [IO.File]::ReadAllText("$PWD\CLAUDE.md"); $c = $c.Replace('7. On-disk profiles (`profiles/<id>/reference.jpg`, `display.jpg`, `parts.json`, `calibration.json`).', '7. On-disk profiles (`profiles/<id>/reference.<jpg|png|webp>` (uploaded bytes unchanged), `display.jpg`, `meta.json`, `parts.json`, `calibration.json`).'); [IO.File]::WriteAllText("$PWD\CLAUDE.md", $c, (New-Object Text.UTF8Encoding $false)); Select-String -Path ARCHITECTURE.md -Pattern 'Profile folder|uploaded bytes, unchanged|notice\}' | ForEach-Object { $_.LineNumber }; Select-String -Path CLAUDE.md -Pattern 'meta.json' | ForEach-Object { $_.LineNumber }
```

<details><summary>result</summary>

```
8
35
125
31
```

</details>

**🔧 PowerShell** — Tick 3.2, run full suite, show changes

```
cd "c:\Studies\Projects\pcb-inspector"; $t = [IO.File]::ReadAllText("$PWD\ROADMAP.md"); $t = $t.Replace("- [ ] **3.2 Profile storage**", "- [x] **3.2 Profile storage**"); [IO.File]::WriteAllText("$PWD\ROADMAP.md", $t, (New-Object Text.UTF8Encoding $false)); .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2; git status --short
```

<details><summary>result</summary>

```
.......................................                                  [100%]
183 passed in 61.37s (0:01:01)
 M ARCHITECTURE.md
 M CLAUDE.md
 M app/schemas.py
 M cv/config.py
?? app/calibration_jobs.py
?? app/storage.py
?? tests/test_calibration_jobs.py
?? tests/test_storage.py
```

</details>

### 🤖 Claude

Step 3.2 is implemented and all 183 tests pass. Nothing is committed yet.

## What's new
- **[app/storage.py](app/storage.py), `ProfileStore`:**
  - `create` keeps the uploaded reference byte for byte (`reference.jpg`, `.png` or `.webp`), and writes `display.jpg` and `meta.json`.
  - `list`, `meta`, `parts`, `reference` (loaded upright), `calibration`, `save_parts` and `save_calibration`.
  - **Ids** are 8 hex characters. A malformed or unknown id gives `ProfileNotFound`, so a crafted id like `../..` can't reach outside `profiles/`.
  - **Writes** go to a temporary file first and are then swapped in.
  - **`load_upload` limits:** files over 30 MB or images over 50 MP get `too_large` (→ 413 in 3.3); unreadable images get a plain message (→ 400).
- **[app/calibration_jobs.py](app/calibration_jobs.py), `CalibrationManager`:** calibration runs in background threads.

  | method | used by | what it does |
  |---|---|---|
  | `calibrate_now` | PUT parts | waits for the job; saves parts and calibration only on success |
  | `ensure_current` | profile load | recalibrates in the background if the calibration is missing, unreadable, out of date ("settings changed") or doesn't match the parts ("parts changed") |
  | `inspector` | inspect | waits for a running job, then returns an `Inspector` cached per calibration |
  | `status` / `take_notice` | GET profile / inspect | state, progress, and the one-time notice ("Board recalibrated (settings changed)"), cleared after it's delivered once |

- **`cv/config.py`:** `MAX_PHOTOS = 3`, `MAX_UPLOAD_MB = 30`, `MAX_IMAGE_MP = 50`.
- **[app/schemas.py](app/schemas.py):** `InspectResponse` gets an optional `notice`, so the one-time message can also arrive with an inspect result. This is the small contract addition behind your answer to question 4.
- **Tests, 17 new:**
  - `tests/test_storage.py`: an EXIF-rotated JPEG is stored as is but loads upright; bad ids; upload limits; round trip with no temporary files left behind.
  - `tests/test_calibration_jobs.py`:
    - progress is visible while a job runs;
    - an out-of-date calibration is recalibrated in the background, and the notice is delivered exactly once;
    - inspect waits for a running job, and its `Inspector` is cached;
    - a failed job reports `failed` and saves nothing.
  - These use a fake calibration function that can be paused, so the timing-dependent cases are reproducible and fast.
- **Docs:**
  - ARCHITECTURE.md: a new "Profile folder" table, `reference` described as the uploaded bytes unchanged, and `notice` added to the inspect endpoint;
  - CLAUDE.md: locked decision 7 now lists `reference.<jpg|png|webp>` and `meta.json`, as you approved;
  - ROADMAP 3.2 ticked (local only).

Suggested commit: `step 3.2: app/storage.py profiles on disk + app/calibration_jobs.py background recalibration`.

Next is 3.3, the endpoints. Should I commit and push 3.2 first?

---

## 🧑 User

commit and push. plan 3.3 after

**🔧 PowerShell** — Commit step 3.2 and push

```
cd "c:\Studies\Projects\pcb-inspector"; git add ARCHITECTURE.md CLAUDE.md app/schemas.py cv/config.py app/calibration_jobs.py app/storage.py tests/test_calibration_jobs.py tests/test_storage.py; git commit -q -m "step 3.2: app/storage.py profiles on disk + app/calibration_jobs.py background recalibration" -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git push origin main 2>&1 | Select-Object -Last 1; git log --oneline -1; git status --short
```

<details><summary>result</summary>

```
warning: in the working copy of 'ARCHITECTURE.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/schemas.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/calibration_jobs.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/storage.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_calibration_jobs.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_storage.py', LF will be replaced by CRLF the next time Git touches it
   54a29ce..196ad77  main -> main
196ad77 step 3.2: app/storage.py profiles on disk + app/calibration_jobs.py background recalibration
```

</details>

### 🤖 Claude

Pushed (`196ad77`). Checking two things before the 3.3 plan: whether `httpx` (needed by FastAPI's TestClient) is installed, and how the server is launched.

**🔧 PowerShell** — Check httpx availability and the server launcher

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -c "import httpx; print('httpx', httpx.__version__)"; Get-Content app\__main__.py
```

<details><summary>result</summary>

```
Exit code 1
Traceback (most recent call last):
  File "<string>", line 1, in <module>
    import httpx; print('httpx', httpx.__version__)
    ^^^^^^^^^^^^
ModuleNotFoundError: No module named 'httpx'
"""Launcher: ``python -m app``.

Picks a free port on 127.0.0.1, starts uvicorn, and opens the browser once the
server answers. Done in Python rather than in run.bat because port probing and
"wait until ready" are fragile in batch.
"""

import socket
import threading
import time
import urllib.request
import webbrowser

import uvicorn

HOST = "127.0.0.1"  # local only: never expose the app on the network
PREFERRED_PORT = 8000
READY_TIMEOUT_S = 15.0

... (37 more lines)
```

</details>

### 🤖 Claude

`main` is pushed as `196ad77`.

# Plan: 3.3 endpoints (`app/main.py`)
**Approach:** the existing `app/main.py` (static frontend and `/api/health`) gets the five contract endpoints, plus a display-image route. All the work is done by `ProfileStore`, `CalibrationManager` and `app/schemas.py` from 3.1–3.2, so `main.py` only reads requests, calls them and translates errors. No new folders, and the server still binds to `127.0.0.1` only.

## App setup
- **`create_app(profiles_root)`:** a factory, so tests can use a temporary profiles folder. The module-level `app = create_app(ROOT / "profiles")` stays, because `python -m app` and `run.bat` use it.
- **Lifespan:** builds one `ProfileStore` and one `CalibrationManager`, and shuts the manager's threads down on exit.
- **Endpoints are plain `def`, not `async`:** FastAPI then runs them in its thread pool, so a 6–16 s calibration or an inspect doesn't block other requests. For example, the UI can poll progress while `PUT /parts` is running.

## Endpoints
| Endpoint | What it does |
|---|---|
| `POST /api/profiles` | multipart `reference` (file) + optional `name`. Reads at most 30 MB + 1 byte, so an oversized file is refused without loading it all. `store.create` → `Profile` with `calibration_state = "none"`. |
| `GET /api/profiles` | `list[ProfileSummary]`, newest first; `n_parts` and the calibration state for each. |
| `GET /api/profiles/{id}` | `manager.ensure_current(id)` (starts background recalibration if needed) → `Profile` with `calibration` (the report plus status; the notice is handed out once). |
| `PUT /api/profiles/{id}/parts` | `PartsIn` → `check_parts` (the `parts.json` rules, checked against the reference size) → `manager.calibrate_now` → `CalibrationReport`. |
| `POST /api/profiles/{id}/inspect` | multipart `photos`, 1–3 files → `manager.inspector(id)` (waits if recalibrating) → each photo through `load_upload` → `inspect` → `photo_result_out(filename, image_size)` → `InspectResponse` with `notice`. |
| `GET /api/profiles/{id}/display.jpg` | `FileResponse`, for the annotation screen. |

No other image routes are needed. Annotation uses `display.jpg`, and inspect uses the photo already in the browser, as agreed. There's no endpoint to delete a profile; it isn't in the contract.

## Errors
FastAPI's standard `{"detail": "..."}` with plain-English messages, through exception handlers:

| Exception | HTTP status |
|---|---|
| `ProfileNotFound` | 404, "Board profile not found." |
| `UploadError` | 413 if too large, else 400 |
| `PartsError` | 400, the `parts.json` rule message |
| 0 or more than 3 photos | 400 / 413 |
| `CalibrationError` (no parts yet) | 409, "Draw and save the parts first." |
| calibration crash | 500, "Calibration failed: …", with the profile status set to `failed` |

## Checking it in 3.3
- **Manual run:** `python -m app`, then use `/docs` (FastAPI's built-in test page, served locally) to create a profile from board #1, save the 6 parts, and inspect 3 dev photos. I'll paste the responses.
- **Automated tests belong to 3.4.** They need FastAPI's `TestClient`, which needs **`httpx`**. It isn't installed, so that's a new dependency (test-only, but pinned in `requirements.txt`). **Can I add `httpx`?** I'd pin the current release after checking the version.

## Docs
ARCHITECTURE.md's API table gets the display route and the error table.

---

## 🧑 User

yes add httpx and implement 3.3

**🔧 PowerShell** — Install httpx into the venv and print its version

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pip install httpx 2>&1 | Select-Object -Last 2; .\.venv\Scripts\python.exe -c "import httpx; print(httpx.__version__)"
```

<details><summary>result</summary>

```
Successfully installed certifi-2026.11.20 httpcore-1.0.9 httpx-0.29.0
0.29.0
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\requirements.txt`

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\app\main.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\requirements.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\main.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

### 🤖 Claude

The endpoints are written. Now a live check: start the real server on 127.0.0.1 with a scratch profiles folder, then call it over HTTP the way the UI will.

**🔧 Write**

`C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\live_api.py`

<details><summary>result</summary>

```
File created successfully at: C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad\live_api.py (file state is current in your context — no need to Read it back)
```

</details>

**🔧 PowerShell** — Run live API check against a local server

```
cd "c:\Studies\Projects\pcb-inspector"; $sp="C:\Users\Lenovo\AppData\Local\Temp\claude\eea02d2d6fbee2a4\[id]\scratchpad"; Remove-Item -Recurse -Force "$sp\live_profiles" -ErrorAction SilentlyContinue; .\.venv\Scripts\python.exe "$sp\live_api.py"
```

<details><summary>result</summary>

```
--- POST /api/profiles: HTTP 201
{
 "id": "a98ffe3a",
 "name": "Board 1",
 "created_at": "2026-11-28T18:06:25Z",
 "n_parts": 0,
 "calibration_state": "none",
 "image_size": [
  1264,
  848
 ],
 "display_size": [
  1264,
  848
 ],
 "display_scale": 1.0,
 "display_url": "/api/profiles/a98ffe3a/display.jpg",
 "parts": [],
 "calibration": null
}

--- GET /api/profiles: HTTP 200
[
 {
  "id": "a98ffe3a",
... (51 more lines)
```

</details>

### 🤖 Claude

Everything behaves as planned. Adding the display route and the error table to ARCHITECTURE.md.

**🔧 PowerShell** — Add display route and error table to the API section

```
cd "c:\Studies\Projects\pcb-inspector"; $t = [IO.File]::ReadAllText("$PWD\ARCHITECTURE.md"); $old = "Test photos are not stored or sent back:"; $new = "| ``GET /api/profiles/{id}/display.jpg`` | | the display copy of the reference (for the annotation screen) |`n`nErrors (``{`"detail`": `"...`"}``, plain English):`n`n| Status | When |`n|---|---|`n| 400 | not an image / unsupported format, a parts rule broken (same messages as ``parts.json``), no test photo |`n| 404 | unknown or malformed profile id |`n| 409 | inspect before any parts are saved |`n| 413 | file over 30 MB, image over 50 MP, more than 3 test photos |`n| 500 | calibration crashed (``Calibration failed: ...``; the profile's calibration state becomes ``failed``) |`n`nTest photos are not stored or sent back:"; if (-not $t.Contains($old)) { "marker missing" } ; $t = $t.Replace($old, $new); $t = $t.Replace("`n`n| ``GET /api/profiles/{id}/display.jpg``", "`n| ``GET /api/profiles/{id}/display.jpg``"); [IO.File]::WriteAllText("$PWD\ARCHITECTURE.md", $t, (New-Object Text.UTF8Encoding $false)); Select-String -Path ARCHITECTURE.md -Pattern 'inspect\` \| multipart|display.jpg\` \| \||^Errors|^Test photos' | ForEach-Object { "$($_.LineNumber): $($_.Line.Substring(0, [Math]::Min(60, $_.Line.Length)))" }
```

<details><summary>result</summary>

```
125: | `POST /api/profiles/{id}/inspect` | multipart: 1-3 `photos
126: | `GET /api/profiles/{id}/display.jpg` | | the display copy 
128: Errors (`{"detail": "..."}`, plain English):
138: Test photos are not stored or sent back: the UI shows the fi
```

</details>

**🔧 PowerShell** — Tick 3.3, run full test suite, show changes

```
cd "c:\Studies\Projects\pcb-inspector"; $t = [IO.File]::ReadAllText("$PWD\ROADMAP.md"); $t = $t.Replace("- [ ] **3.3 Endpoints**", "- [x] **3.3 Endpoints**"); [IO.File]::WriteAllText("$PWD\ROADMAP.md", $t, (New-Object Text.UTF8Encoding $false)); .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 2; git status --short
```

<details><summary>result</summary>

```
.......................................                                  [100%]
183 passed in 51.25s
 M ARCHITECTURE.md
 M app/main.py
 M requirements.txt
```

</details>

### 🤖 Claude

Step 3.3 is implemented and checked against a live server. Nothing is committed yet.

## What changed
- **`requirements.txt`:** `httpx==0.29.0` (installed and pinned; used only by the tests).
- **[app/main.py](app/main.py):**
  - `create_app(profiles_root)`, so tests can use a temporary folder. The `app` used by `python -m app` and `run.bat` is unchanged.
  - The six routes: create, list, get profile, display image, PUT parts, inspect.
  - Plain-English errors (400 / 404 / 409 / 413 / 500).
  - Endpoints are plain `def`, so calibration and inspection run in the thread pool and don't block other requests.
- **ARCHITECTURE.md:** the display route and the error table.

## Live check
I ran the real server on 127.0.0.1 with a scratch profiles folder (not your `profiles/`) and made real HTTP calls:

| call | result |
|---|---|
| `POST /api/profiles` (board #1) | 201, id `a98ffe3a`, 0 parts, state `none` |
| `GET /api/profiles`, `GET display.jpg` | 200 (list, 379 KB JPEG) |
| inspect before any parts | 409 "This board has no parts yet: draw and save the parts first." |
| PUT parts with a duplicate name | 400 "duplicate part name 'UP'" |
| **PUT the 6 parts** | 200 in **6.4 s**, all reliable; a parallel GET saw progress `running 0/6 → 5/6 → ready` |
| **inspect 3 photos** | 200 in **214 ms**: `complete_02` OK [ok_green]; `tp_06` MISSING UP, L1; `tp_11` MISSING 5 parts with the many-missing caveat |
| 4 photos / a text file named `.jpg` | 413 "at most 3 test photos" / 400 "unsupported image format (use JPEG, PNG, WEBP; iPhone HEIC photos must be converted…)" |
| unknown id / crafted `../../etc` | 404 |
| **settings changed on disk** → GET | background recalibration starts (`running 0/6`) |
| inspect straight after | waits, then 200 OK with `notice = "Board recalibrated (settings changed)"` |
| next GET | `notice = None` (delivered once) |

All 183 existing tests still pass. The automated API tests come in 3.4 (`tests/test_api.py` with `TestClient`). ROADMAP 3.3 is ticked (local only).

Suggested commit: `step 3.3: API endpoints (profiles, parts -> calibration, inspect, display), httpx for tests`.

Should I commit and push, then plan 3.4?

---

## 🧑 User

commit and push. plan 3.4 after

**🔧 PowerShell** — Commit step 3.3 and push

```
cd "c:\Studies\Projects\pcb-inspector"; git add ARCHITECTURE.md app/main.py requirements.txt; git commit -q -m "step 3.3: API endpoints (profiles, parts -> calibration, inspect, display), httpx for tests" -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git push origin main 2>&1 | Select-Object -Last 1; git log --oneline -1
```

<details><summary>result</summary>

```
warning: in the working copy of 'ARCHITECTURE.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/main.py', LF will be replaced by CRLF the next time Git touches it
   196ad77..52ace91  main -> main
52ace91 step 3.3: API endpoints (profiles, parts -> calibration, inspect, display), httpx for tests
```

</details>

### 🤖 Claude

Pushed (`52ace91`).

# Plan: 3.4 API tests (`tests/test_api.py`)
**Approach:** FastAPI's `TestClient` (via httpx) against `create_app(tmp_path)`, so the tests never touch your real `profiles/`.
- **One shared profile:** a module-level fixture uploads board #1 and saves its 6 parts once, with real calibration (about 6.5 s). Most tests reuse it.
- **Timing-dependent cases:** these swap in a pausable fake calibration function (as in `test_calibration_jobs.py`), so they're fast and repeatable.

## Test cases
- **Basics:** `/api/health`; `/` serves `index.html`; `index.html` and `static/` reference no external URLs (the offline rule).
- **Create a profile:**
  - 201 with all fields, and `display.jpg` comes back as `image/jpeg`;
  - JPEG, PNG and WebP all accepted;
  - an EXIF-rotated JPEG reports an upright `image_size`;
  - a non-image gives 400; over the size limit gives 413 (with the limit lowered in the test).
- **List:** newest first, with `n_parts` and the calibration state.
- **PUT parts:**
  - valid parts give 200, all reliable, and the parts appear in `GET`;
  - a duplicate name, a box outside the image, an empty list or a zero width each give 400 with the `parts.json` message;
  - an unknown profile gives 404.
- **Inspect:**
  - **all 18 dev photos, sent in batches of 3, return exactly their labelled missing parts.** This is the end-to-end version of `tools/eval.py`.
  - before parts: 409. 0 photos: 400. 4 photos: 413. A bad image: 400.
  - a half-size photo: `image_size` and boxes come back at half scale.
  - photo order is preserved.
- **Calibration flow (fake calibration):**
  - `GET` during `PUT` shows `running` with progress;
  - a settings change gives background recalibration, then inspect waits, gets the notice once, and the next `GET` has none;
  - a crash gives 500 and the state `failed`.
- **Persistence:** a fresh `create_app` on the same folder sees the profile and its calibration as `ready`, with no recalibration.

## Two things the plan turned up
1. **Malformed request bodies currently return 422, not 400.** For example, a box with 3 numbers, or a missing `photos` field. That's FastAPI's default, but the contract says 400 for bad input, and its default message is a technical JSON list. I'd add one handler that turns these into **400 with a plain message** (for example "parts[0].box: needs 4 whole numbers"). OK?
2. **`/docs` breaks the offline rule.** FastAPI's `/docs` page loads Swagger UI from a CDN (cdn.jsdelivr.net), so opening it makes network calls and fails offline. I'd **turn `/docs` and `/redoc` off by default**, and switch them on only when an environment variable (`PCB_DEV_DOCS=1`) is set during development. The other option is to copy the Swagger files into `static/vendor/`, about 1.5 MB. Which do you prefer?

ROADMAP 3.4 also says "check via /docs". With the default above, I'd do that check with `PCB_DEV_DOCS=1` while online, and the live HTTP script from 3.3 covers the rest.

---

## 🧑 User

1. yes 2. disable by default. implement 3.4

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\main.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\main.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\main.py`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\main.py`

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\main.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\main.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\main.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\main.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

**🔧 Glob**

`static/**/*`

<details><summary>result</summary>

```
static\vendor\VENDOR.md
static\index.html
static\css\style.css
static\js\main.js
static\vendor\konva.min.js
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\tests\test_api.py`

**🔧 PowerShell** — Run the API tests

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q tests\test_api.py 2>&1 | Select-Object -Last 40
```

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\tests\test_api.py (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
Exit code 1
.venv\Lib\site-packages\anyio\to_thread.py:65: in run_sync
    return await get_async_backend().run_sync_in_worker_thread(
.venv\Lib\site-packages\anyio\_backends\_asyncio.py:2779: in run_sync_in_worker_thread
    return await future
           ^^^^^^^^^^^^
.venv\Lib\site-packages\anyio\_backends\_asyncio.py:1124: in run
    result = context.run(func, *args)
             ^^^^^^^^^^^^^^^^^^^^^^^^
.venv\Lib\site-packages\fastapi\telemetry\_api.py:244: in _run_sync_endpoint
    return function(**arguments)
           ^^^^^^^^^^^^^^^^^^^^^
app\main.py:164: in create_profile
    meta = store.create(read_upload(reference), name=name, filename=reference.filename or "reference")
                        ^^^^^^^^^^^^^^^^^^^^^^
app\main.py:59: in read_upload
    data = f.file.read(limit + 1)
           ^^^^^^^^^^^^^^^^^^^^^^
C:\Users\Lenovo\AppData\Local\Python\pythoncore-3.14-64\Lib\tempfile.py:828: in read
    return self._file.read(*args)
           ^^^^^^^^^^^^^^^^^^^^^^
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _

args = (104858.6,), kwargs = {}

... (16 more lines)
```

</details>

### 🤖 Claude

One failure, my bug: the size limit can be fractional, and `read()` needs a whole number. Fixing.

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\app\main.py`

**🔧 PowerShell** — Run the full test suite

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pytest -q 2>&1 | Select-Object -Last 6
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\app\main.py has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
.venv\Lib\site-packages\fastapi\testclient.py:1
  C:\Studies\Projects\pcb-inspector\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
214 passed, 1 warning in 60.42s (0:01:00)
```

</details>

### 🤖 Claude

All 214 tests pass. Adding the two API behaviour changes to ARCHITECTURE.md and ticking 3.4.

**🔧 PowerShell** — Document 400 handling and docs flag, tick 3.4

```
cd "c:\Studies\Projects\pcb-inspector"; $t = [IO.File]::ReadAllText("$PWD\ARCHITECTURE.md"); $old = "Test photos are not stored or sent back:"; $new = "A malformed body or form (e.g. a box with 3 numbers, no ``photos`` field) is also a 400 with a readable message (FastAPI's default would be a 422 with a technical list).`n`n``/docs`` and ``/redoc`` are off by default: they load Swagger UI / ReDoc from a CDN, which breaks the offline rule. Set ``PCB_DEV_DOCS=1`` (development, with a network) to switch them on.`n`nTest photos are not stored or sent back:"; $t = $t.Replace($old, $new); [IO.File]::WriteAllText("$PWD\ARCHITECTURE.md", $t, (New-Object Text.UTF8Encoding $false)); $r = [IO.File]::ReadAllText("$PWD\ROADMAP.md"); $r = $r.Replace("- [ ] **3.4 API tests**", "- [x] **3.4 API tests**"); [IO.File]::WriteAllText("$PWD\ROADMAP.md", $r, (New-Object Text.UTF8Encoding $false)); git status --short
```

<details><summary>result</summary>

```
M ARCHITECTURE.md
 M app/main.py
?? tests/test_api.py
```

</details>

### 🤖 Claude

Step 3.4 is done: 31 API tests, and all 214 tests pass. Nothing is committed yet.

## What changed
- **[app/main.py](app/main.py):**
  - **Malformed requests → 400 with a readable message**, instead of FastAPI's 422 with a technical list. Examples: "parts[0].box: needs 4 whole numbers [x, y, w, h].", "Upload at least one test photo.", "Upload a reference photo."
  - **`/docs` and `/redoc` are off by default.** They load from a CDN, which breaks the offline rule. `PCB_DEV_DOCS=1` switches them on for development.
  - **Bug fix:** the upload size limit now works with a fractional MB value. The test that lowers the limit found it.
- **[tests/test_api.py](tests/test_api.py), 31 tests** against `create_app(tmp folder)`:
  - **Basics:** health and index; `index.html` and CSS load nothing from the network; docs off by default and on with the flag.
  - **Profiles:**
    - all fields present, and the display image is returned;
    - JPG, PNG and WebP accepted, and an EXIF-rotated JPEG gives an upright size;
    - bad image → 400, missing file → 400, too large → 413;
    - the list is newest first;
    - unknown or crafted ids → 404.
  - **Parts:** saved and returned with calibration; 6 kinds of rule violation → 400 with a readable message, and nothing is saved.
  - **Inspect:**
    - **all 18 dev photos, in batches of 3, return exactly their labelled missing parts**, in upload order;
    - a half-size photo gets half-size boxes;
    - errors: 409 (no parts), 400 (no photo or a bad image), 413 (4 photos), 404.
  - **Calibration flow** (pausable fake calibration):
    - progress is visible during PUT;
    - a settings change → background recalibration → inspect waits and gets the notice, and the next GET has none;
    - a crash → 500 and `failed`, with nothing saved.
  - **Persistence:** after a restart, the profile is `ready` with no recalibration.
- **ARCHITECTURE.md:** both changes documented. ROADMAP 3.4 is ticked (local only).

**Checking `/docs`** (ROADMAP said "check via /docs"): it now opens only with `PCB_DEV_DOCS=1`, and the test confirms it serves. The live HTTP run from 3.3 already exercised every endpoint.

## One warning for you
The test run prints: *"Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead."* It's only a warning and everything works with the pinned `httpx==0.29.0`. Switching to `httpx2` would be another dependency change, so I've left it. I'd keep `httpx` for now, since our versions are pinned and the warning doesn't affect the app.

Suggested commit: `step 3.4: API tests (TestClient), 400 for malformed requests, /docs off by default (offline)`.

🎯 This finishes Phase 3's backend (3.1–3.4). Should I commit and push, then plan Phase 4 (frontend)?

---

## 🧑 User

commit and push. and give me the command to run the API server

**🔧 PowerShell** — Commit step 3.4, push, show run.bat

```
cd "c:\Studies\Projects\pcb-inspector"; git add ARCHITECTURE.md app/main.py tests/test_api.py; git commit -q -m "step 3.4: API tests (TestClient), 400 for malformed requests, /docs off by default (offline)" -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git push origin main 2>&1 | Select-Object -Last 1; git log --oneline -1; Get-Content run.bat
```

<details><summary>result</summary>

```
warning: in the working copy of 'ARCHITECTURE.md', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'app/main.py', LF will be replaced by CRLF the next time Git touches it
warning: in the working copy of 'tests/test_api.py', LF will be replaced by CRLF the next time Git touches it
   52ace91..6d19a02  main -> main
6d19a02 step 3.4: API tests (TestClient), 400 for malformed requests, /docs off by default (offline)
@echo off
rem PCB Inspector launcher: checks Python, sets up .venv once, starts the app.
setlocal
cd /d "%~dp0"

rem 1. Python 3.14 via the Windows py launcher
py -3.14 --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3.14 not found. Install it from python.org, then run this again.
    pause
    exit /b 1
)

rem 2. Create the virtual environment if missing
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -3.14 -m venv .venv
    if errorlevel 1 goto :fail
)

... (33 more lines)
```

</details>

**🔧 Grep**

`httpcore|certifi|pydantic|h11|anyio`

<details><summary>result</summary>

```
6:anyio==4.16.0
10:h11==0.16.0
18:pydantic==2.14.4
19:pydantic_core==2.50.5
```

</details>

### 🤖 Claude

I committed and pushed step 3.4 as `6d19a02`.

## Running the API server
From the project folder:

```
.venv\Scripts\python.exe -m app
```

It starts on **http://127.0.0.1:8000/** (or a free port if 8000 is taken), opens the browser, and prints the address. Stop it with Ctrl+C. Double-clicking `run.bat` does the same and also sets up the venv if needed.

To call the endpoints by hand from a second terminal, for example:

```
curl http://127.0.0.1:8000/api/health
curl http://127.0.0.1:8000/api/profiles
```

To use the interactive `/docs` page while developing (it needs the internet, because it loads Swagger from a CDN):

```
$env:PCB_DEV_DOCS = "1"; .venv\Scripts\python.exe -m app
```

Then open http://127.0.0.1:8000/docs.

The browser page is still the Phase 0 placeholder. The real UI comes in Phase 4, so for now the API is used through `curl` or `/docs`.

## Small gap: `constraints.txt`
`httpx` pulled in `httpcore 1.0.9` and `certifi 2026.11.20`. Neither is pinned in `constraints.txt`, so a fresh `run.bat` install would pick whatever versions are current. Should I add both pins? That's a one-line change in each file.

---

## 🧑 User

yes add both pins
when i start the app using the bat will docs be disabled by default?

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\constraints.txt`

<details><summary>result</summary>

```
1	# Full pinned set (direct + indirect) for reproducible installs.
2	# Used as: pip install -r requirements.txt -c constraints.txt
3	# Regenerate after changing requirements.txt: pip freeze --all (drop the pip line).
4	annotated-doc==0.0.7
5	annotated-types==0.8.0
6	anyio==4.16.0
7	click==8.5.1
8	colorama==0.4.6
9	fastapi==0.165.0
10	h11==0.16.0
11	idna==3.20
12	iniconfig==2.3.1
13	numpy==2.5.5
14	opencv-python-headless==5.1.0.95
15	opentelemetry-api==1.45.2
16	packaging==26.4
17	pluggy==1.7.0
18	pydantic==2.14.4
19	pydantic_core==2.50.5
20	Pygments==2.21.0
21	pytest==9.2.0
22	python-multipart==0.0.34
23	starlette==1.10.0
24	typing-inspection==0.4.5
25	typing_extensions==4.16.0
... (2 more lines)
```

</details>

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\constraints.txt`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\constraints.txt`

**🔧 PowerShell** — Verify requirements and constraints resolve together

```
cd "c:\Studies\Projects\pcb-inspector"; .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check -q --dry-run -r requirements.txt -c constraints.txt 2>&1 | Select-Object -Last 3; "pip check:"; .\.venv\Scripts\python.exe -m pip check
```

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\constraints.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\constraints.txt has been updated successfully. (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
pip check:
No broken requirements found.
```

</details>

### 🤖 Claude

I've added the pins. `constraints.txt` now also lists `certifi==2026.11.20`, `httpcore==1.0.9` and `httpx==0.29.0`, since it holds the full pinned set. The dry-run install resolves with no conflicts, and `pip check` reports no broken requirements. Not committed yet; suggested message: `deps: pin httpx, httpcore, certifi in constraints.txt`.

**Yes, the docs are disabled when you start with `run.bat`.** It runs `python -m app` without setting `PCB_DEV_DOCS`, so `/docs` and `/redoc` return 404.

The only exception is if `PCB_DEV_DOCS=1` is already set in your environment, for example from earlier in the same terminal or as a Windows user variable. A double-clicked `run.bat` opens a fresh window, so that won't normally happen. To check whether it's set somewhere permanent:

```
[Environment]::GetEnvironmentVariable("PCB_DEV_DOCS", "User")
```

---

## 🧑 User

commit and push

**🔧 PowerShell** — Commit constraints pins and push

```
cd "c:\Studies\Projects\pcb-inspector"; git add constraints.txt; git commit -q -m "deps: pin httpx, httpcore, certifi in constraints.txt" -m "Co-Authored-By: Claude Opus 5.5 <[email redacted]>"; git push origin main 2>&1 | Select-Object -Last 1; git log --oneline -1; git status --short
```

<details><summary>result</summary>

```
6d19a02..4d6966b  main -> main
4d6966b deps: pin httpx, httpcore, certifi in constraints.txt
```

</details>

### 🤖 Claude

I committed and pushed the pins as `4d6966b`, and there are no uncommitted changes left.

Phase 3 (the API) is complete. Next is Phase 4, the frontend: the annotation and inspect screens, built on the agreed API. Say when you want the plan.

---

## 🧑 User

make me a file with the architecture, separate from ARCHITECTURE.md, of the project and gitignore it

---

_[Context compacted here: the automatic summary is omitted.]_

**🔧 PowerShell** — Show gitignore, tracked files, ARCHITECTURE.md length

```
Get-Content .gitignore; git ls-files; (Get-Content ARCHITECTURE.md | Measure-Object -Line).Lines
```

<details><summary>result</summary>

```
# Python / venv
.venv/
__pycache__/
*.pyc
*.egg-info/
.pytest_cache/

# Editor
.vscode/

# Runtime data: saved board profiles (keep the folder itself)
profiles/*
!profiles/.gitkeep

# Offline wheelhouse (built in step 5.3)
wheels/

# Personal planning file
ROADMAP.md
DECISIONS.md
.gitattributes
.gitignore
AI_COLLAB.md
ARCHITECTURE.md
CLAUDE.md
... (140 more lines)
```

</details>

**🔧 Read**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE.md`

<details><summary>result</summary>

```
1	# Architecture
2	
3	## Data formats
4	
5	Agreed at checkpoint CP1. The same `parts.json` format is used by the dev
6	boards (`data/dev/<board>/`) and by saved app profiles (`profiles/<id>/`).
7	
8	### Profile folder (`profiles/<id>/`)
9	
10	| File | Written by | Content |
11	|---|---|---|
12	| `reference.<jpg/png/webp>` | `POST /api/profiles` | the uploaded reference, byte for byte |
13	| `display.jpg` | `POST /api/profiles` | downscaled upright copy for the browser (long side 1600) |
14	| `meta.json` | `POST /api/profiles` | `id`, `name`, `created_at`, `reference` (file name), `image_size`, `display_size`, `display_scale` |
15	| `parts.json` | `PUT /api/profiles/{id}/parts` | the annotation (below), saved only after its calibration succeeds |
16	| `calibration.json` | calibration (PUT parts, or background recalibration) | below |
17	
18	Every file is written to a `.tmp` file first and swapped in with `os.replace`.
19	
20	### `parts.json`: the annotation (written by the user, never by calibration)
21	
22	'''json
23	{
24	  "reference": "reference.webp",
25	  "image_size": [1264, 848],
... (416 more lines)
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

**🔧 PowerShell** — Show launcher, alignment code and function list

```
Get-Content app\__main__.py, run.bat, cv\align.py | Select-Object -First 200; Select-String -Path cv\*.py,app\*.py,tools\*.py -Pattern '^(def|class) ' | ForEach-Object { "$($_.Filename): $($_.Line)" }; (Get-Content static\js\main.js | Measure-Object -Line).Lines
```

<details><summary>result</summary>

```
"""Launcher: ``python -m app``.

Picks a free port on 127.0.0.1, starts uvicorn, and opens the browser once the
server answers. Done in Python rather than in run.bat because port probing and
"wait until ready" are fragile in batch.
"""

import socket
import threading
import time
import urllib.request
import webbrowser

import uvicorn

HOST = "127.0.0.1"  # local only: never expose the app on the network
PREFERRED_PORT = 8000
READY_TIMEOUT_S = 15.0


def find_free_port(preferred: int = PREFERRED_PORT) -> int:
    """Return ``preferred`` if it is free on HOST, else any free port from the OS."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        try:
            sock.bind((HOST, preferred))
... (349 more lines)
```

</details>

**🔧 Grep**

`class Inspector`

<details><summary>result</summary>

```
209:class Inspector:
210-    """One board, ready to inspect photos: part models and reference board stats prepared once."""
211-
212-    def __init__(self, reference: np.ndarray, parts: PartsFile, calibration: Calibration,
213-                 k: float | None = None) -> None:
214-        self.k = config.DROP_K if k is None else k
215-        if self.k is None:
216-            raise ValueError("DROP_K is not set (chosen at CP3)")
217-        if not is_current(calibration):
218-            raise StaleCalibrationError("Board recalibrated (settings changed)")
219-        if {p.name for p in parts.parts} != set(calibration.parts):
220-            raise StaleCalibrationError("Board recalibrated (parts changed)")
221-        self.reference = reference
222-        self.calibration = calibration
223-        self.models = prepare_parts(reference, make_regions(parts))
224-        self.mask = board_mask(reference.shape, [p.box for p in parts.parts])
225-        self.ref_brightness, self.ref_sharpness = board_stats(reference, self.mask)
226-
227-    def inspect(self, photo: np.ndarray) -> PhotoResult:
228-        t0 = time.perf_counter()
229-        aligned, info = align(self.reference, photo)
230-        ref_to_test = np.linalg.inv(info.matrix)  # info.matrix maps test px -> reference px
231-
232-        results = []
233-        for m in self.models:
... (32 more lines)
```

</details>

**🔧 Write**

`c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md`

**🔧 Edit**

`c:\Studies\Projects\pcb-inspector\.gitignore`

<details><summary>result</summary>

```
File created successfully at: c:\Studies\Projects\pcb-inspector\ARCHITECTURE_OVERVIEW.md (file state is current in your context — no need to Read it back)
```

</details>

<details><summary>result</summary>

```
The file c:\Studies\Projects\pcb-inspector\.gitignore has been updated successfully.
```

</details>

### 🤖 Claude

I wrote the overview file and am checking two details against the code before reporting.

**🔧 PowerShell** — Confirm file is ignored and check save order

```
git check-ignore -v ARCHITECTURE_OVERVIEW.md; git status --short; Select-String -Path app\calibration_jobs.py -Pattern 'save_parts|save_calibration|max_workers|workers'
```

<details><summary>result</summary>

```
.gitignore:21:ARCHITECTURE_OVERVIEW.md	ARCHITECTURE_OVERVIEW.md
 M .gitignore

app\calibration_jobs.py:48:    def __init__(self, store: ProfileStore, calibrate_fn: CalibrateFn = calibrate, workers: 
int = 2) -> None:
app\calibration_jobs.py:51:        self.pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="calibrate")
app\calibration_jobs.py:78:    def _start(self, pid: str, parts: PartsFile, save_parts: bool, notice: str | None) -> 
Job:
app\calibration_jobs.py:88:                if save_parts:
app\calibration_jobs.py:89:                    self.store.save_parts(pid, parts, cal)
app\calibration_jobs.py:91:                    self.store.save_calibration(pid, cal)
app\calibration_jobs.py:126:            self._start(pid, self.store.parts(pid), save_parts=False, notice=notice)
app\calibration_jobs.py:134:                    job = self._start(pid, parts, save_parts=True, notice=None)
```

</details>

**🔧 Grep**

`def save_parts`

<details><summary>result</summary>

```
164:    def save_parts(self, pid: str, parts: PartsFile, cal: Calibration) -> None:
165-        """Save a new annotation together with its calibration (calibration first: a parts.json
166-        never points at a stale calibration for long, and a mismatch is detected anyway)."""
167-        self.save_calibration(pid, cal)
168-        write_json(self.folder(pid) / "parts.json", parts_to_dict(parts))
```

</details>

### 🤖 Claude

I made [ARCHITECTURE_OVERVIEW.md](ARCHITECTURE_OVERVIEW.md) in the project root. Git now ignores it; I checked with `git check-ignore`. It gives the big-picture view and leaves the exact file formats and API fields to [ARCHITECTURE.md](ARCHITECTURE.md). It covers:

1. **Layers:** the browser, `app/` and `cv/`, what each file does, and the rule that each layer only calls the one below it.
2. **Main flows:** creating a profile, saving parts (which runs calibration), loading a profile (which recalibrates in the background if out of date), and inspecting photos.
3. **The detection steps:** alignment, the per-part crop, the two checks and drop rule (k = 3.8), the photo-quality caveats, how boxes map back to the test photo, and how calibration works.
4. **Concurrency and state:** the thread pools, the cached inspector, and what's saved to disk versus kept in memory only.
5. **Error codes:** which error becomes which HTTP status.
6. **Runtime:** how `run.bat` and the launcher start the app, and the offline rules.
7. **Planned changes:** feature-based alignment in Phase 5, the deep-feature fallback, the Phase 4 frontend, and deleting `cv/parked/` later.
8. **Key numbers:** the results, margins, timings and upload limits.

I checked the details against the code, including that calibration is saved before the parts file.

The `.gitignore` change isn't committed yet. Should I commit and push it as `chore: gitignore ARCHITECTURE_OVERVIEW.md`?
