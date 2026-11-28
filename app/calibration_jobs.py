"""Calibration jobs per profile: background recalibration, progress, one-time notices.

Calibration takes ~6-16 s at 12 MP, so it runs in a worker thread:

- **PUT parts** (``calibrate_now``): runs as a job and waits for it, so a
  concurrent GET can show progress. Parts and calibration are saved only on success.
- **Profile loaded** (``ensure_current``): if the saved calibration is missing,
  unreadable or out of date (settings or parts changed), recalibrate in the
  background, so the user never has to re-save their parts. When done, a notice
  ("Board recalibrated (settings changed)") is delivered **once**, with the next
  profile or inspect response.
- **Inspect** (``inspector``): waits if a job is running, then returns a cached
  ``Inspector`` (the reference and part models are prepared once per calibration).

State lives in memory: a server restart forgets running jobs, and the next
profile load simply starts again (nothing is lost; files are written atomically).
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Callable

from cv.calibrate import Calibration, CalibrationError, calibrate, is_current
from cv.inspect import Inspector
from cv.regions import PartsFile

from app.schemas import CalibrationStatus, Progress
from app.storage import ProfileStore

CalibrateFn = Callable[..., Calibration]


@dataclass
class Job:
    future: Future
    done: int = 0
    total: int = 0
    started: float = field(default_factory=time.perf_counter)
    elapsed_s: float | None = None
    error: str | None = None


class CalibrationManager:
    def __init__(self, store: ProfileStore, calibrate_fn: CalibrateFn = calibrate, workers: int = 2) -> None:
        self.store = store
        self.calibrate_fn = calibrate_fn
        self.pool = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="calibrate")
        self.lock = threading.Lock()
        self.jobs: dict[str, Job] = {}
        self.notices: dict[str, str] = {}
        self.inspectors: dict[str, tuple[int, Inspector]] = {}

    # --- Why recalibrate? ----------------------------------------------------------------

    def stale_reason(self, pid: str) -> str | None:
        """None if the saved calibration fits the saved parts and current settings, else why not."""
        parts = self.store.parts(pid)
        if parts is None:
            return None
        try:
            cal = self.store.calibration(pid)
        except CalibrationError:
            return "calibration file unreadable"
        if cal is None:
            return "not calibrated yet"
        if not is_current(cal):
            return "settings changed"
        if set(cal.parts) != {p.name for p in parts.parts}:
            return "parts changed"
        return None

    # --- Jobs --------------------------------------------------------------------------------

    def _start(self, pid: str, parts: PartsFile, save_parts: bool, notice: str | None) -> Job:
        """Start a calibration job (caller holds ``self.lock`` and checked no job is running)."""
        job = Job(future=Future(), total=len(parts.parts))

        def progress(done: int, total: int) -> None:
            job.done, job.total = done, total

        def run() -> Calibration:
            try:
                cal = self.calibrate_fn(self.store.reference(pid), parts, progress=progress)
                if save_parts:
                    self.store.save_parts(pid, parts, cal)
                else:
                    self.store.save_calibration(pid, cal)
                job.elapsed_s = round(time.perf_counter() - job.started, 1)
                with self.lock:
                    self.inspectors.pop(pid, None)
                    if notice:
                        self.notices[pid] = notice
                return cal
            except Exception as exc:  # reported to the user as state "failed"
                job.error = f"Calibration failed: {exc}"
                raise

        self.jobs[pid] = job
        self.pool.submit(lambda: self._finish(job.future, run))
        return job

    @staticmethod
    def _finish(future: Future, fn: Callable[[], Calibration]) -> None:
        try:
            future.set_result(fn())
        except Exception as exc:
            future.set_exception(exc)

    def _running(self, pid: str) -> Job | None:
        job = self.jobs.get(pid)
        return job if job is not None and not job.future.done() else None

    def ensure_current(self, pid: str) -> None:
        """Start background recalibration if the saved calibration does not fit (profile load)."""
        with self.lock:
            if self._running(pid):
                return
            reason = self.stale_reason(pid)
            if reason is None:
                return
            notice = None if reason == "not calibrated yet" else f"Board recalibrated ({reason})"
            self._start(pid, self.store.parts(pid), save_parts=False, notice=notice)

    def calibrate_now(self, pid: str, parts: PartsFile) -> Calibration:
        """PUT parts: calibrate the new annotation as a job and wait; save parts + calibration on success."""
        while True:
            with self.lock:
                running = self._running(pid)
                if running is None:
                    job = self._start(pid, parts, save_parts=True, notice=None)
                    break
            running.future.exception()  # wait for the older job, then start ours
        return job.future.result()

    def inspector(self, pid: str) -> Inspector:
        """A ready Inspector for the profile; waits for (or starts) recalibration if needed."""
        self.ensure_current(pid)
        job = self.jobs.get(pid)
        if job is not None:
            job.future.result()  # raises if the job failed
        cal = self.store.calibration(pid)
        if cal is None:
            raise CalibrationError("This board has no parts yet: draw and save the parts first.")
        # Cache keyed by the calibration file's modification time: a new calibration -> new Inspector.
        version = self.store.folder(pid).joinpath("calibration.json").stat().st_mtime_ns
        with self.lock:
            cached = self.inspectors.get(pid)
            if cached is not None and cached[0] == version:
                return cached[1]
        insp = Inspector(self.store.reference(pid), self.store.parts(pid), cal)
        with self.lock:
            self.inspectors[pid] = (version, insp)
        return insp

    # --- Status -------------------------------------------------------------------------------

    def status(self, pid: str, consume_notice: bool = True) -> CalibrationStatus:
        """Calibration state for the API. The notice is handed out once (then cleared)."""
        with self.lock:
            job = self.jobs.get(pid)
            notice = self.notices.pop(pid, None) if consume_notice else self.notices.get(pid)
        if job is not None and not job.future.done():
            return CalibrationStatus(state="running", progress=Progress(done=job.done, total=job.total))
        if job is not None and job.error:
            return CalibrationStatus(state="failed", error=job.error)
        if self.store.parts(pid) is not None and self.stale_reason(pid) is None:
            return CalibrationStatus(state="ready", notice=notice, elapsed_s=job.elapsed_s if job else None)
        return CalibrationStatus(state="none")

    def take_notice(self, pid: str) -> str | None:
        """The pending notice, cleared (for the inspect response)."""
        with self.lock:
            return self.notices.pop(pid, None)

    def shutdown(self) -> None:
        self.pool.shutdown(wait=False, cancel_futures=True)
