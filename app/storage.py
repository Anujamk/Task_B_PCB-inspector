"""Board profiles on disk: ``profiles/<id>/``.

    reference.<jpg|png|webp>  the uploaded bytes, unchanged (no re-compression;
                              EXIF rotation is applied on every load, as for dev boards)
    display.jpg               downscaled upright copy for the browser
    meta.json                 id, name, created_at, sizes, reference file name
    parts.json                the annotation (written by PUT parts, never by calibration)
    calibration.json          per-part statistics (written by calibration only)

Formats: ARCHITECTURE.md "Data formats". Plain Python, no FastAPI: the API layer
turns the exceptions into HTTP errors (ProfileNotFound -> 404, UploadError -> 400/413).
Every write goes to a temporary file first and is swapped in with ``os.replace``,
so a crash never leaves a half-written file.
"""

from __future__ import annotations

import json
import os
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from cv import config
from cv.calibrate import Calibration, load_calibration, to_dict
from cv.io import ImageLoadError, LoadedImage, encode_jpeg, load_image, make_display_copy
from cv.regions import PartsFile, load_parts

ID_RE = re.compile(r"^[0-9a-f]{8}$")
EXT = {"jpeg": "jpg", "png": "png", "webp": "webp"}


class ProfileNotFound(LookupError):
    """No profile with this id (or a malformed id)."""


class UploadError(ValueError):
    """An uploaded image is not usable. ``too_large`` -> HTTP 413, else 400."""

    def __init__(self, message: str, too_large: bool = False) -> None:
        super().__init__(message)
        self.too_large = too_large


@dataclass(frozen=True)
class ProfileMeta:
    id: str
    name: str
    created_at: datetime
    reference: str  # file name inside the profile folder
    image_size: tuple[int, int]  # full-res, upright (width, height)
    display_size: tuple[int, int]
    display_scale: float  # display_px = full_res_px * display_scale


# --- Uploads ------------------------------------------------------------------------------

def load_upload(data: bytes, label: str = "image") -> LoadedImage:
    """Decode an uploaded image with the API limits (file size, megapixels)."""
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise UploadError(f"{label} is {len(data) / 2**20:.0f} MB; the limit is {config.MAX_UPLOAD_MB} MB.",
                          too_large=True)
    try:
        img = load_image(data)
    except ImageLoadError as exc:
        raise UploadError(f"{label}: {exc}") from exc
    mp = img.width * img.height / 1e6
    if mp > config.MAX_IMAGE_MP:
        raise UploadError(f"{label} is {mp:.0f} megapixels; the limit is {config.MAX_IMAGE_MP}.", too_large=True)
    return img


# --- Files --------------------------------------------------------------------------------

def write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def write_json(path: Path, obj) -> None:
    write_atomic(path, (json.dumps(obj, indent=2) + "\n").encode("utf-8"))


def parts_to_dict(parts: PartsFile) -> dict:
    return {"reference": parts.reference, "image_size": list(parts.image_size),
            "parts": [{"name": p.name, "box": list(p.box)} for p in parts.parts]}


# --- Store --------------------------------------------------------------------------------

def board_name(name: str | None, filename: str, pid: str) -> str:
    """The typed name, else the photo's file name, else the id; at most 100 characters.

    Each candidate is stripped *before* falling back, so a name of only spaces
    falls back to the file name instead of being saved as an empty name.
    """
    for candidate in (name, Path(filename).stem, pid):
        cleaned = (candidate or "").strip()[:100].strip()
        if cleaned:
            return cleaned
    return pid


class ProfileStore:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def folder(self, pid: str) -> Path:
        """The profile's folder; rejects malformed ids so a crafted id cannot leave ``root``."""
        if not ID_RE.match(pid or ""):
            raise ProfileNotFound(pid)
        d = self.root / pid
        if not (d / "meta.json").is_file():
            raise ProfileNotFound(pid)
        return d

    def create(self, data: bytes, name: str | None = None, filename: str = "reference") -> ProfileMeta:
        """New profile from an uploaded reference photo (validated, display copy made)."""
        img = load_upload(data, "Reference photo")
        pid = secrets.token_hex(4)
        while (self.root / pid).exists():
            pid = secrets.token_hex(4)
        d = self.root / pid
        d.mkdir()
        ref_name = f"reference.{EXT[img.format]}"
        write_atomic(d / ref_name, data)
        display, scale = make_display_copy(img.image)
        write_atomic(d / "display.jpg", encode_jpeg(display))
        meta = ProfileMeta(id=pid, name=board_name(name, filename, pid),
                           created_at=datetime.now(timezone.utc).replace(microsecond=0), reference=ref_name,
                           image_size=(img.width, img.height), display_size=(display.shape[1], display.shape[0]),
                           display_scale=scale)
        write_json(d / "meta.json", {**meta.__dict__, "created_at": meta.created_at.isoformat()})
        return meta

    def meta(self, pid: str) -> ProfileMeta:
        m = json.loads((self.folder(pid) / "meta.json").read_text(encoding="utf-8"))
        return ProfileMeta(id=m["id"], name=m["name"], created_at=datetime.fromisoformat(m["created_at"]),
                           reference=m["reference"], image_size=tuple(m["image_size"]),
                           display_size=tuple(m["display_size"]), display_scale=float(m["display_scale"]))

    def list(self) -> list[ProfileMeta]:
        """All profiles, newest first (folders without a readable meta.json are skipped)."""
        out = []
        for d in self.root.iterdir():
            try:
                out.append(self.meta(d.name))
            except (ProfileNotFound, ValueError, KeyError, OSError):
                continue
        return sorted(out, key=lambda m: m.created_at, reverse=True)

    def parts(self, pid: str) -> PartsFile | None:
        p = self.folder(pid) / "parts.json"
        return load_parts(p) if p.is_file() else None

    def reference(self, pid: str) -> np.ndarray:
        """The reference, upright (EXIF applied), full resolution."""
        return load_image(self.folder(pid) / self.meta(pid).reference).image

    def display_path(self, pid: str) -> Path:
        return self.folder(pid) / "display.jpg"

    def calibration(self, pid: str) -> Calibration | None:
        """The saved calibration, None if there is none. Raises CalibrationError if unreadable."""
        p = self.folder(pid) / "calibration.json"
        return load_calibration(p) if p.is_file() else None

    def save_calibration(self, pid: str, cal: Calibration) -> None:
        write_json(self.folder(pid) / "calibration.json", to_dict(cal))

    def save_parts(self, pid: str, parts: PartsFile, cal: Calibration) -> None:
        """Save a new annotation together with its calibration (calibration first: a parts.json
        never points at a stale calibration for long, and a mismatch is detected anyway)."""
        self.save_calibration(pid, cal)
        write_json(self.folder(pid) / "parts.json", parts_to_dict(parts))
