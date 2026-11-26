"""Image loading for the CV core: decode, fix rotation, make a display copy.

Why everything goes through ``cv2.imdecode`` (bytes) instead of ``cv2.imread``
(path): uploads arrive as bytes anyway, and ``imread`` cannot open Windows paths
containing non-ASCII characters. One decode path for files and uploads.

EXIF rotation: phones store photos sideways and set an EXIF "Orientation" tag
that says how to turn them for display. If it were ignored, the boxes drawn on
the reference would land on the wrong pixels. OpenCV's ``IMREAD_COLOR``
already applies the tag (verified for OpenCV 5.1 in tests/test_io.py), so the
returned image is upright. We additionally read the tag ourselves only to
*report* it, because OpenCV does not say whether it rotated anything.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from cv import config

SUPPORTED_FORMATS = ("jpeg", "png", "webp")


class ImageLoadError(ValueError):
    """The input is empty, not an image, or in an unsupported format."""


@dataclass(frozen=True)
class LoadedImage:
    """An upright BGR image plus the facts about the file it came from."""

    image: np.ndarray  # H x W x 3, uint8, BGR, upright (EXIF rotation applied)
    format: str  # "jpeg" | "png" | "webp", detected from the file's magic bytes
    orientation: int  # EXIF Orientation tag value (1 = upright / no tag)
    byte_size: int

    @property
    def width(self) -> int:
        return int(self.image.shape[1])

    @property
    def height(self) -> int:
        return int(self.image.shape[0])

    @property
    def was_rotated(self) -> bool:
        """True if EXIF asked for a rotation/flip, i.e. the pixels were turned on load."""
        return self.orientation != 1


def detect_format(data: bytes) -> str | None:
    """Identify the format from magic bytes, not the file name (names can lie)."""
    if data[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return None


def read_jpeg_orientation(data: bytes) -> int:
    """Return the EXIF Orientation tag (1-8) of a JPEG, or 1 if absent/unreadable.

    Walks the JPEG marker segments until the APP1 "Exif" block, then reads
    IFD0 of the embedded TIFF structure looking for tag 0x0112. Never raises:
    a broken EXIF block must not stop an otherwise valid photo from loading.
    """
    try:
        pos = 2  # skip SOI (FF D8)
        while pos + 4 <= len(data):
            if data[pos] != 0xFF:
                return 1
            marker = data[pos + 1]
            if marker in (0xD9, 0xDA):  # EOI / start of scan: no more metadata
                return 1
            seg_len = struct.unpack(">H", data[pos + 2:pos + 4])[0]
            seg = data[pos + 4:pos + 2 + seg_len]
            if marker == 0xE1 and seg[:6] == b"Exif\x00\x00":
                return _tiff_orientation(seg[6:])
            pos += 2 + seg_len
    except (struct.error, IndexError):
        pass
    return 1


def _tiff_orientation(tiff: bytes) -> int:
    endian = {b"II": "<", b"MM": ">"}.get(tiff[:2])
    if endian is None:
        return 1
    ifd = struct.unpack(endian + "I", tiff[4:8])[0]
    count = struct.unpack(endian + "H", tiff[ifd:ifd + 2])[0]
    for i in range(count):
        entry = ifd + 2 + 12 * i
        tag, typ = struct.unpack(endian + "HH", tiff[entry:entry + 4])
        if tag == 0x0112 and typ == 3:  # Orientation, SHORT
            value = struct.unpack(endian + "H", tiff[entry + 8:entry + 10])[0]
            return value if 1 <= value <= 8 else 1
    return 1


def load_image(source: Path | str | bytes) -> LoadedImage:
    """Decode a JPEG/PNG/WebP file or byte string into an upright 3-channel BGR image.

    ``IMREAD_COLOR`` always yields 3 channels: grayscale is expanded and a PNG
    alpha channel is dropped, so every later step can assume BGR uint8.
    """
    data = Path(source).read_bytes() if isinstance(source, (str, Path)) else bytes(source)
    if not data:
        raise ImageLoadError("empty file")

    fmt = detect_format(data)
    if fmt is None:
        raise ImageLoadError(
            f"unsupported image format (use {', '.join(f.upper() for f in SUPPORTED_FORMATS)}; "
            "iPhone HEIC photos must be converted to JPG first)"
        )

    image = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ImageLoadError(f"could not decode the {fmt.upper()} data (file damaged?)")

    orientation = read_jpeg_orientation(data) if fmt == "jpeg" else 1
    return LoadedImage(image=image, format=fmt, orientation=orientation, byte_size=len(data))


def make_display_copy(image: np.ndarray, max_side: int = config.DISPLAY_MAX_SIDE) -> tuple[np.ndarray, float]:
    """Shrink ``image`` so its long side is at most ``max_side``; never enlarge.

    Returns ``(display, scale)`` with ``display_px = full_res_px * scale``, so the
    UI can map canvas coordinates back to full-resolution boxes.
    ``INTER_AREA`` averages the source pixels under each output pixel, which
    avoids the aliasing (jagged edges, moiré on fine traces) of other filters
    when downscaling.
    """
    h, w = image.shape[:2]
    scale = min(1.0, max_side / max(h, w))
    if scale == 1.0:
        return image.copy(), 1.0
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    return cv2.resize(image, size, interpolation=cv2.INTER_AREA), scale


def encode_jpeg(image: np.ndarray, quality: int = config.DISPLAY_JPEG_QUALITY) -> bytes:
    """Encode a BGR image as JPEG bytes (used for display.jpg)."""
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ImageLoadError("JPEG encoding failed")
    return buf.tobytes()
