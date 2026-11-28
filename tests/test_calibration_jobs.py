"""Tests for app/calibration_jobs.py: background recalibration, progress, notices, inspect waiting."""

from __future__ import annotations

import dataclasses
import threading
from pathlib import Path

import pytest

from app.calibration_jobs import CalibrationManager
from app.storage import ProfileStore
from cv.calibrate import calibrate
from cv.inspect import Inspector
from cv.io import load_image
from cv.regions import PartsFile, load_parts

BOARD = Path(__file__).resolve().parent.parent / "data" / "dev" / "test_board_1"


@pytest.fixture(scope="module")
def real_cal():
    """One real calibration of UP + D3, reused by the fake calibrate (keeps the tests fast)."""
    full = load_parts(BOARD / "parts.json")
    parts = PartsFile("reference.webp", full.image_size, tuple(p for p in full.parts if p.name in ("UP", "D3")))
    return parts, calibrate(load_image(BOARD / "reference.webp").image, parts)


class FakeCalibrate:
    """Returns the real calibration; can be held mid-job (gate) or made to fail."""

    def __init__(self, cal, hold: bool = False, fail: bool = False) -> None:
        self.cal, self.fail, self.calls = cal, fail, 0
        self.gate = threading.Event()
        self.started = threading.Event()
        if not hold:
            self.gate.set()

    def __call__(self, reference, parts, progress=None):
        self.calls += 1
        if progress:
            progress(1, len(parts.parts))
        self.started.set()
        self.gate.wait(10)
        if self.fail:
            raise RuntimeError("boom")
        return self.cal


@pytest.fixture
def setup(tmp_path, real_cal):
    parts, cal = real_cal
    store = ProfileStore(tmp_path / "profiles")
    meta = store.create((BOARD / "reference.webp").read_bytes())
    return store, meta.id, parts, cal


def test_put_parts_saves_and_reports_ready(setup) -> None:
    store, pid, parts, cal = setup
    mgr = CalibrationManager(store, FakeCalibrate(cal))
    assert mgr.status(pid).state == "none"
    assert mgr.calibrate_now(pid, parts) == cal
    assert store.parts(pid) == parts and store.calibration(pid) == cal
    st = mgr.status(pid)
    assert st.state == "ready" and st.notice is None and st.elapsed_s is not None


def test_progress_is_visible_while_running(setup) -> None:
    store, pid, parts, cal = setup
    fake = FakeCalibrate(cal, hold=True)
    mgr = CalibrationManager(store, fake)
    t = threading.Thread(target=mgr.calibrate_now, args=(pid, parts))
    t.start()
    assert fake.started.wait(5)
    st = mgr.status(pid)
    assert st.state == "running" and (st.progress.done, st.progress.total) == (1, 2)
    fake.gate.set()
    t.join(10)
    assert mgr.status(pid).state == "ready"


def test_stale_settings_recalibrate_in_background_with_one_notice(setup) -> None:
    store, pid, parts, cal = setup
    store.save_parts(pid, parts, dataclasses.replace(cal, settings={**cal.settings, "n_jitter": 7}))
    fake = FakeCalibrate(cal)
    mgr = CalibrationManager(store, fake)
    mgr.ensure_current(pid)
    mgr.jobs[pid].future.result(10)
    assert fake.calls == 1 and store.calibration(pid) == cal
    first = mgr.status(pid)
    assert first.state == "ready" and first.notice == "Board recalibrated (settings changed)"
    assert mgr.status(pid).notice is None  # delivered once
    mgr.ensure_current(pid)  # now current: no second job
    assert fake.calls == 1


def test_changed_parts_and_corrupt_file_also_recalibrate(setup) -> None:
    store, pid, parts, cal = setup
    one = PartsFile(parts.reference, parts.image_size, parts.parts[:1])
    store.save_parts(pid, one, cal)  # calibration has 2 parts, parts.json 1
    mgr = CalibrationManager(store, FakeCalibrate(cal))
    assert mgr.stale_reason(pid) == "parts changed"
    (store.root / pid / "calibration.json").write_text("{nope", encoding="utf-8")
    assert mgr.stale_reason(pid) == "calibration file unreadable"


def test_inspect_waits_for_running_job_and_takes_the_notice(setup) -> None:
    store, pid, parts, cal = setup
    store.save_parts(pid, parts, dataclasses.replace(cal, settings={**cal.settings, "n_jitter": 7}))
    fake = FakeCalibrate(cal, hold=True)
    mgr = CalibrationManager(store, fake)
    got = {}
    t = threading.Thread(target=lambda: got.setdefault("insp", mgr.inspector(pid)))
    t.start()
    assert fake.started.wait(5)
    assert "insp" not in got  # still waiting
    fake.gate.set()
    t.join(10)
    assert isinstance(got["insp"], Inspector)
    assert mgr.inspector(pid) is got["insp"]  # cached
    assert mgr.take_notice(pid) == "Board recalibrated (settings changed)" and mgr.take_notice(pid) is None


def test_failed_job_reports_failed_and_keeps_old_files(setup) -> None:
    store, pid, parts, cal = setup
    mgr = CalibrationManager(store, FakeCalibrate(cal, fail=True))
    with pytest.raises(RuntimeError):
        mgr.calibrate_now(pid, parts)
    st = mgr.status(pid)
    assert st.state == "failed" and "Calibration failed" in st.error
    assert store.parts(pid) is None  # nothing saved


def test_no_parts_means_nothing_to_do(setup) -> None:
    store, pid, _, cal = setup
    mgr = CalibrationManager(store, FakeCalibrate(cal))
    mgr.ensure_current(pid)
    assert pid not in mgr.jobs and mgr.status(pid).state == "none"
