"""FastAPI application: serves the static frontend and the inspection API.

All front-end assets are served from the local ``static/`` folder so the app
works with no network connection. The server binds 127.0.0.1 only (app/__main__.py).

The endpoints only read requests, call the storage / calibration / inspection
code and translate errors; the work happens in app/storage.py,
app/calibration_jobs.py and cv/. Contract: ARCHITECTURE.md "API".

Endpoints are plain ``def`` (not ``async``): FastAPI runs them in its thread
pool, so a 6-16 s calibration or an inspect does not block other requests
(the UI can poll progress while PUT parts is running).
"""

from __future__ import annotations

import mimetypes
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, Form, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.calibration_jobs import CalibrationManager
from app.schemas import (
    CalibrationReport,
    InspectResponse,
    PartIn,
    PartsIn,
    Profile,
    ProfileSummary,
    calibration_report,
    check_parts,
    photo_result_out,
)
from app.storage import ProfileMeta, ProfileNotFound, ProfileStore, UploadError, load_upload
from cv import config
from cv.calibrate import CalibrationError
from cv.regions import Part, PartsError, PartsFile

ROOT_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT_DIR / "static"
PROFILES_DIR = ROOT_DIR / "profiles"

# On Windows, Python's mimetypes reads the registry, and some installs map .js to
# text/plain; browsers then refuse to run <script type="module">. Set the types
# the frontend needs explicitly, so the app works on any machine.
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("font/woff2", ".woff2")


# Without a Cache-Control header browsers guess how long to keep a file, and after an
# app update one can keep running an old main.js against a new geometry.js (a module
# import error and a blank page). "no-cache" makes the browser ask every time; an
# unchanged file comes back as a tiny 304 (ETag), so it costs nothing on localhost.
NO_CACHE = {"Cache-Control": "no-cache"}


class NoCacheStaticFiles(StaticFiles):
    """StaticFiles that always revalidates, so the browser never runs stale JS or CSS."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers.update(NO_CACHE)
        return response


class ApiError(Exception):
    """An error with an HTTP status and a plain-English message."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status


def read_upload(f: UploadFile) -> bytes:
    """Read at most MAX_UPLOAD_MB + 1 byte, so an oversized file is refused without loading it all."""
    limit = int(config.MAX_UPLOAD_MB * 1024 * 1024)
    data = f.file.read(limit + 1)
    if len(data) > limit:
        raise UploadError(f"{f.filename or 'File'} is larger than {config.MAX_UPLOAD_MB} MB.", too_large=True)
    return data


def validation_message(exc: RequestValidationError) -> str:
    """First validation problem as plain text, e.g. 'parts[0].box: needs 4 whole numbers [x, y, w, h]'."""
    errs = exc.errors()
    if not errs:
        return "Bad request."
    e = errs[0]
    loc = [str(x) for x in e.get("loc", ()) if x not in ("body", "query", "path")]
    if loc and loc[0] in ("photos", "reference") and e.get("type") == "missing":
        return "Upload at least one test photo." if loc[0] == "photos" else "Upload a reference photo."
    if len(loc) >= 3 and loc[0] == "parts" and loc[2] == "box":
        return f"parts[{loc[1]}].box: needs 4 whole numbers [x, y, w, h]."
    where = "".join(f"[{x}]" if x.isdigit() else (f".{x}" if i else x) for i, x in enumerate(loc))
    return f"{where}: {e.get('msg', 'invalid')}" if where else str(e.get("msg", "Bad request."))


def create_app(profiles_root: Path = PROFILES_DIR) -> FastAPI:
    store = ProfileStore(profiles_root)
    manager = CalibrationManager(store)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        manager.shutdown()

    # /docs and /redoc load Swagger UI / ReDoc from a CDN, which breaks the offline rule:
    # off by default, on only for development with PCB_DEV_DOCS=1 (and a network).
    dev_docs = os.environ.get("PCB_DEV_DOCS") == "1"
    app = FastAPI(title="PCB Missing-Component Inspector", lifespan=lifespan,
                  docs_url="/docs" if dev_docs else None, redoc_url="/redoc" if dev_docs else None)
    app.state.store, app.state.manager = store, manager
    app.mount("/static", NoCacheStaticFiles(directory=STATIC_DIR), name="static")

    # --- Errors -------------------------------------------------------------------------

    def error(status: int, message: str) -> JSONResponse:
        return JSONResponse(status_code=status, content={"detail": message})

    @app.exception_handler(ProfileNotFound)
    def not_found(_: Request, __: ProfileNotFound) -> JSONResponse:
        return error(404, "Board profile not found.")

    @app.exception_handler(UploadError)
    def bad_upload(_: Request, exc: UploadError) -> JSONResponse:
        return error(413 if exc.too_large else 400, str(exc))

    @app.exception_handler(PartsError)
    def bad_parts(_: Request, exc: PartsError) -> JSONResponse:
        return error(400, str(exc))

    @app.exception_handler(CalibrationError)
    def no_calibration(_: Request, exc: CalibrationError) -> JSONResponse:
        return error(409, str(exc))

    @app.exception_handler(ApiError)
    def api_error(_: Request, exc: ApiError) -> JSONResponse:
        return error(exc.status, str(exc))

    @app.exception_handler(RequestValidationError)
    def bad_request(_: Request, exc: RequestValidationError) -> JSONResponse:
        """Malformed body or form -> 400 with a readable message (FastAPI's default is a 422 JSON list)."""
        return error(400, validation_message(exc))

    # --- Helpers -----------------------------------------------------------------------

    def summary_fields(meta: ProfileMeta) -> dict:
        parts = store.parts(meta.id)
        return {"id": meta.id, "name": meta.name, "created_at": meta.created_at,
                "n_parts": len(parts.parts) if parts else 0,
                "calibration_state": manager.status(meta.id, consume_notice=False).state}

    def profile_out(pid: str) -> Profile:
        meta = store.meta(pid)
        parts = store.parts(pid)
        status = manager.status(pid)  # hands out the one-time notice
        report = None
        if status.state == "ready":
            report = calibration_report(store.calibration(pid), status)
        elif status.state != "none":
            report = CalibrationReport(status=status, all_reliable=False, parts=[])
        return Profile(**summary_fields(meta), image_size=meta.image_size, display_size=meta.display_size,
                       display_scale=meta.display_scale, display_url=f"/api/profiles/{pid}/display.jpg",
                       parts=[PartIn(name=p.name, box=p.box) for p in parts.parts] if parts else [],
                       calibration=report)

    # --- Routes ------------------------------------------------------------------------

    @app.get("/", include_in_schema=False)
    def index() -> FileResponse:
        """Serve the single-page frontend."""
        return FileResponse(STATIC_DIR / "index.html", headers=NO_CACHE)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        """Liveness check used by the launcher before it opens the browser."""
        return {"status": "ok"}

    @app.post("/api/profiles", response_model=Profile, status_code=201)
    def create_profile(reference: UploadFile = File(...), name: str | None = Form(None)) -> Profile:
        """Upload the reference photo of a good board; returns the new profile (incl. its id)."""
        meta = store.create(read_upload(reference), name=name, filename=reference.filename or "reference")
        return profile_out(meta.id)

    @app.get("/api/profiles", response_model=list[ProfileSummary])
    def list_profiles() -> list[ProfileSummary]:
        return [ProfileSummary(**summary_fields(m)) for m in store.list()]

    @app.get("/api/profiles/{pid}", response_model=Profile)
    def get_profile(pid: str) -> Profile:
        """Profile + calibration; starts background recalibration if the saved one is out of date."""
        store.meta(pid)  # 404 first
        manager.ensure_current(pid)
        return profile_out(pid)

    @app.get("/api/profiles/{pid}/display.jpg", include_in_schema=False)
    def display_image(pid: str) -> FileResponse:
        return FileResponse(store.display_path(pid), media_type="image/jpeg")

    @app.put("/api/profiles/{pid}/parts", response_model=CalibrationReport)
    def put_parts(pid: str, body: PartsIn) -> CalibrationReport:
        """Save the named boxes and calibrate (waits ~6-16 s); returns per-part reliability and warnings."""
        meta = store.meta(pid)
        check_parts(body, meta.image_size, meta.reference)
        parts = PartsFile(meta.reference, meta.image_size, tuple(Part(p.name, tuple(p.box)) for p in body.parts))
        try:
            cal = manager.calibrate_now(pid, parts)
        except Exception as exc:
            raise ApiError(500, f"Calibration failed: {exc}") from exc
        return calibration_report(cal, manager.status(pid))

    @app.post("/api/profiles/{pid}/inspect", response_model=InspectResponse)
    def inspect(pid: str, photos: list[UploadFile] = File(...)) -> InspectResponse:
        """1-3 test photos of the same board; per photo: verdict, caveats and every part's result."""
        store.meta(pid)
        if not photos:
            raise ApiError(400, "Upload at least one test photo.")
        if len(photos) > config.MAX_PHOTOS:
            raise ApiError(413, f"Upload at most {config.MAX_PHOTOS} test photos at a time.")
        if store.parts(pid) is None:
            raise ApiError(409, "This board has no parts yet: draw and save the parts first.")
        images = [(f.filename or f"photo {i + 1}", load_upload(read_upload(f), f.filename or f"Photo {i + 1}"))
                  for i, f in enumerate(photos)]
        inspector = manager.inspector(pid)  # waits if recalibrating
        out = [photo_result_out(name, (img.width, img.height), inspector.inspect(img.image)) for name, img in images]
        return InspectResponse(photos=out, notice=manager.take_notice(pid))

    return app


app = create_app()
