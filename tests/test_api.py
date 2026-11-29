"""API tests (step 3.4): FastAPI TestClient against create_app(tmp folder); never touches profiles/.

One module-level profile (board #1, 6 parts, real calibration) is shared; the timing
cases (progress, background recalibration, failures) use a pausable fake calibration.
"""

from __future__ import annotations

import json
import re
import threading
from pathlib import Path

import cv2
import pytest
from fastapi.testclient import TestClient

from app.main import STATIC_DIR, create_app
from cv import config
from test_calibration_jobs import FakeCalibrate  # tests/test_calibration_jobs.py
from test_io import jpeg_with_orientation, make_marked_image  # tests/test_io.py

BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"
LABELS = json.loads((BOARD / "labels.json").read_text(encoding="utf-8"))
PARTS = json.loads((BOARD / "parts.json").read_text(encoding="utf-8"))["parts"]
REF = (BOARD / "reference.webp").read_bytes()


def upload(client: TestClient, data: bytes = REF, name: str = "reference.webp", **form) -> dict:
    r = client.post("/api/profiles", files={"reference": (name, data)}, data=form)
    assert r.status_code == 201, r.text
    return r.json()


def photos(*names: str) -> list:
    return [("photos", (n, (BOARD / n).read_bytes())) for n in names]


@pytest.fixture(scope="module")
def root(tmp_path_factory) -> Path:
    return tmp_path_factory.mktemp("profiles")


@pytest.fixture(scope="module")
def client(root):
    with TestClient(create_app(root)) as c:
        yield c


@pytest.fixture(scope="module")
def board(client) -> str:
    """Board #1 uploaded and its 6 parts saved (real calibration, ~6 s)."""
    pid = upload(client, name="Board 1")["id"]
    r = client.put(f"/api/profiles/{pid}/parts", json={"parts": PARTS})
    assert r.status_code == 200, r.text
    return pid


@pytest.fixture
def fresh(tmp_path):
    """A separate app for the timing cases; its calibration function is swapped per test."""
    app = create_app(tmp_path / "profiles")
    with TestClient(app) as c:
        yield app, c


# --- Basics ------------------------------------------------------------------------------

def test_health_and_index(client) -> None:
    assert client.get("/api/health").json() == {"status": "ok"}
    r = client.get("/")
    assert r.status_code == 200 and "<html" in r.text.lower()


def test_frontend_loads_nothing_from_the_network() -> None:
    """Offline rule: no external URLs in our HTML, CSS and JS (vendored Konva and licence files aside)."""
    for f in [STATIC_DIR / "index.html", *STATIC_DIR.glob("css/*.css"), *STATIC_DIR.glob("js/*.js")]:
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"""(src|href)\s*=\s*["']?\s*(https?:)?//""", text, re.I), f
        assert not re.search(r"url\(\s*['\"]?(https?:)?//", text, re.I), f
        assert not re.search(r"""(fetch|import)\s*\(?\s*["'`](https?:)?//""", text, re.I), f
        assert not re.search(r"""from\s+["'](https?:)?//""", text, re.I), f


def test_static_files_have_browser_mime_types(client) -> None:
    """ES modules only run with a JavaScript MIME type (Windows registry can say text/plain)."""
    expected = {"/static/js/main.js": "text/javascript", "/static/css/style.css": "text/css",
                "/static/fonts/Geist-Variable.woff2": "font/woff2",
                "/static/vendor/konva.min.js": "text/javascript"}
    for url, mime in expected.items():
        r = client.get(url)
        assert r.status_code == 200 and r.headers["content-type"].split(";")[0] == mime, url


def test_frontend_files_are_revalidated(client) -> None:
    """No stale JS after an update: page and static files say no-cache, and a repeat
    request with the ETag gets a cheap 304."""
    for url in ("/", "/static/js/main.js", "/static/css/style.css"):
        r = client.get(url)
        assert r.headers.get("cache-control") == "no-cache", url
    r = client.get("/static/js/main.js")
    again = client.get("/static/js/main.js", headers={"If-None-Match": r.headers["etag"]})
    assert again.status_code == 304 and again.headers.get("cache-control") == "no-cache"


def test_index_references_only_existing_local_files(client) -> None:
    html = client.get("/").text
    for ref in re.findall(r"""(?:src|href)="(/static/[^"]+)\"""", html):
        assert client.get(ref).status_code == 200, ref


def test_docs_are_off_by_default(client) -> None:
    assert client.get("/docs").status_code == 404 and client.get("/redoc").status_code == 404


def test_docs_on_with_dev_flag(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("PCB_DEV_DOCS", "1")
    with TestClient(create_app(tmp_path)) as c:
        assert c.get("/docs").status_code == 200


# --- Profiles ----------------------------------------------------------------------------

def test_create_profile_fields_and_display(client) -> None:
    p = upload(client, name="Fields")
    assert re.fullmatch(r"[0-9a-f]{8}", p["id"]) and p["name"] == "Fields"
    assert p["image_size"] == [1264, 848] and p["parts"] == [] and p["n_parts"] == 0
    assert p["calibration_state"] == "none" and p["calibration"] is None
    r = client.get(p["display_url"])
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg"


@pytest.mark.parametrize("ext", [".jpg", ".png", ".webp"])
def test_all_three_formats_are_accepted(client, ext) -> None:
    ok, buf = cv2.imencode(ext, cv2.imread(str(BOARD / "reference.webp")))
    assert upload(client, buf.tobytes(), f"ref{ext}")["image_size"] == [1264, 848]


def test_exif_rotated_reference_reports_upright_size(client) -> None:
    p = upload(client, jpeg_with_orientation(make_marked_image(200, 100), 6), "phone.jpg")
    assert p["image_size"] == [100, 200] and p["name"] == "phone"


def test_bad_reference_uploads(client, monkeypatch) -> None:
    r = client.post("/api/profiles", files={"reference": ("x.jpg", b"not an image")})
    assert r.status_code == 400 and "unsupported image format" in r.json()["detail"]
    r = client.post("/api/profiles", data={"name": "no file"})
    assert r.status_code == 400 and r.json()["detail"] == "Upload a reference photo."
    monkeypatch.setattr(config, "MAX_UPLOAD_MB", 0.1)
    r = client.post("/api/profiles", files={"reference": ("big.webp", REF)})
    assert r.status_code == 413 and "MB" in r.json()["detail"]


def test_list_is_newest_first(client, board) -> None:
    items = client.get("/api/profiles").json()
    times = [i["created_at"] for i in items]
    assert times == sorted(times, reverse=True)
    mine = next(i for i in items if i["id"] == board)
    assert mine["n_parts"] == 6 and mine["calibration_state"] == "ready"


def test_unknown_and_crafted_ids_are_404(client) -> None:
    for pid in ("deadbeef", "..%2F..%2Fetc", "ABCDEF12"):
        assert client.get(f"/api/profiles/{pid}").status_code == 404
    assert client.put("/api/profiles/deadbeef/parts", json={"parts": PARTS}).status_code == 404


# --- Parts -------------------------------------------------------------------------------

def test_saved_parts_and_calibration_are_returned(client, board) -> None:
    p = client.get(f"/api/profiles/{board}").json()
    assert [x["name"] for x in p["parts"]] == [x["name"] for x in PARTS]
    cal = p["calibration"]
    assert cal["status"]["state"] == "ready" and cal["all_reliable"] is True
    assert {x["name"] for x in cal["parts"]} == {x["name"] for x in PARTS}


@pytest.mark.parametrize("parts, msg", [
    (PARTS + [PARTS[0]], "duplicate part name 'UP'"),
    ([{"name": "U9", "box": [1200, 10, 100, 40]}], "not fully inside"),
    ([{"name": "U9", "box": [10, 10, 0, 40]}], "> 0"),
    ([], "no parts"),
    ([{"name": "U9", "box": [10, 10, 40]}], "parts[0].box: needs 4 whole numbers"),
    ([{"name": "U9", "box": [10.5, 10, 40, 40]}], "parts[0].box: needs 4 whole numbers"),
])
def test_part_rule_violations_are_400_with_a_readable_message(client, parts, msg) -> None:
    pid = upload(client)["id"]
    r = client.put(f"/api/profiles/{pid}/parts", json={"parts": parts})
    assert r.status_code == 400 and msg in r.json()["detail"], r.json()
    assert client.get(f"/api/profiles/{pid}").json()["parts"] == []  # nothing saved


# --- Inspect -----------------------------------------------------------------------------

@pytest.mark.parametrize("batch", [sorted(LABELS)[i:i + 3] for i in range(0, len(LABELS), 3)])
def test_every_dev_photo_end_to_end(client, board, batch) -> None:
    r = client.post(f"/api/profiles/{board}/inspect", files=photos(*batch))
    assert r.status_code == 200, r.text
    out = r.json()["photos"]
    assert [p["filename"] for p in out] == batch  # upload order kept
    for p in out:
        assert set(p["missing"]) == set(LABELS[p["filename"]]["missing"]), p["filename"]
        assert p["verdict"] == ("MISSING" if p["missing"] else "OK")
        assert len(p["parts"]) == 6 and p["image_size"] == [1264, 848]


def test_half_size_photo_gets_half_size_boxes(client, board) -> None:
    img = cv2.imread(str(BOARD / "complete_01.webp"))
    ok, buf = cv2.imencode(".png", cv2.resize(img, (632, 424), interpolation=cv2.INTER_AREA))
    r = client.post(f"/api/profiles/{board}/inspect", files=[("photos", ("half.png", buf.tobytes()))])
    p = r.json()["photos"][0]
    assert p["image_size"] == [632, 424] and p["verdict"] == "OK"
    for part, ref in zip(p["parts"], PARTS):
        assert all(abs(a - b / 2) <= 1 for a, b in zip(part["expected_box"], ref["box"])), part["name"]


def test_inspect_errors(client, board) -> None:
    pid = upload(client)["id"]
    r = client.post(f"/api/profiles/{pid}/inspect", files=photos("complete_01.webp"))
    assert r.status_code == 409 and "draw and save the parts first" in r.json()["detail"]
    r = client.post(f"/api/profiles/{board}/inspect")
    assert r.status_code == 400 and r.json()["detail"] == "Upload at least one test photo."
    r = client.post(f"/api/profiles/{board}/inspect", files=photos(*sorted(LABELS)[:4]))
    assert r.status_code == 413 and "at most 3" in r.json()["detail"]
    r = client.post(f"/api/profiles/{board}/inspect", files=[("photos", ("x.jpg", b"nope"))])
    assert r.status_code == 400 and "x.jpg" in r.json()["detail"]
    assert client.post("/api/profiles/deadbeef/inspect", files=photos("complete_01.webp")).status_code == 404


# --- Calibration flow (fake calibration) ----------------------------------------------------

def real_cal(root: Path, board: str):
    from cv.calibrate import load_calibration
    return load_calibration(root / board / "calibration.json")


def test_progress_visible_during_put(fresh, root, board) -> None:
    app, c = fresh
    fake = FakeCalibrate(real_cal(root, board), hold=True)
    app.state.manager.calibrate_fn = fake
    pid = upload(c)["id"]
    t = threading.Thread(target=lambda: c.put(f"/api/profiles/{pid}/parts", json={"parts": PARTS}))
    t.start()
    assert fake.started.wait(5)
    st = c.get(f"/api/profiles/{pid}").json()["calibration"]["status"]
    assert st["state"] == "running" and st["progress"] == {"done": 1, "total": 6}
    fake.gate.set()
    t.join(10)
    assert c.get(f"/api/profiles/{pid}").json()["calibration"]["status"]["state"] == "ready"


def test_settings_change_recalibrates_and_inspect_gets_the_notice_once(fresh, root, board) -> None:
    app, c = fresh
    cal = real_cal(root, board)
    app.state.manager.calibrate_fn = FakeCalibrate(cal)
    pid = upload(c)["id"]
    assert c.put(f"/api/profiles/{pid}/parts", json={"parts": PARTS}).status_code == 200
    path = app.state.store.folder(pid) / "calibration.json"
    data = json.loads(path.read_text())
    data["settings"]["n_jitter"] = 7
    path.write_text(json.dumps(data))
    fake = FakeCalibrate(cal, hold=True)
    app.state.manager.calibrate_fn = fake
    assert c.get(f"/api/profiles/{pid}").json()["calibration"]["status"]["state"] == "running"
    threading.Timer(0.3, fake.gate.set).start()
    r = c.post(f"/api/profiles/{pid}/inspect", files=photos("complete_01.webp"))  # waits for the job
    assert r.status_code == 200 and r.json()["notice"] == "Board recalibrated (settings changed)"
    assert c.get(f"/api/profiles/{pid}").json()["calibration"]["status"]["notice"] is None


def test_calibration_crash_is_500_and_failed(fresh, root, board) -> None:
    app, c = fresh
    app.state.manager.calibrate_fn = FakeCalibrate(real_cal(root, board), fail=True)
    pid = upload(c)["id"]
    r = c.put(f"/api/profiles/{pid}/parts", json={"parts": PARTS})
    assert r.status_code == 500 and r.json()["detail"].startswith("Calibration failed")
    p = c.get(f"/api/profiles/{pid}").json()
    assert p["calibration"]["status"]["state"] == "failed" and p["parts"] == []


def test_profile_survives_a_restart_without_recalibrating(root, board) -> None:
    app = create_app(root)
    with TestClient(app) as c:
        p = c.get(f"/api/profiles/{board}").json()
        assert p["calibration"]["status"]["state"] == "ready" and p["n_parts"] == 6
        assert board not in app.state.manager.jobs
