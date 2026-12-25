"""ImagePort without third-party code: header parsing for PNG and JPEG, PNG pass-through, no conversion."""

from __future__ import annotations

import struct

from core.ports import ImageInfo

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


class ImageError(RuntimeError):
    pass


def _png_size(b: bytes) -> tuple[int, int]:
    if len(b) < 24 or b[12:16] != b"IHDR":
        raise ImageError("PNG without IHDR")
    w, h = struct.unpack(">II", b[16:24])
    return w, h


def _jpeg_size(b: bytes) -> tuple[int, int]:
    i = 2
    while i + 9 < len(b):
        if b[i] != 0xFF:
            i += 1
            continue
        marker = b[i + 1]
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        length = struct.unpack(">H", b[i + 2:i + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + length
    raise ImageError("JPEG without a frame header")


class StdlibImage:
    def inspect(self, content: bytes) -> ImageInfo:
        if content.startswith(PNG_SIGNATURE):
            w, h = _png_size(content)
            return ImageInfo(w, h, "image/png")
        if content.startswith(b"\xff\xd8"):
            w, h = _jpeg_size(content)
            return ImageInfo(w, h, "image/jpeg")
        raise ImageError("not a PNG or JPEG")

    def to_png(self, content: bytes) -> bytes:
        if content.startswith(PNG_SIGNATURE):
            return content
        raise ImageError("conversion to PNG needs Pillow (pip install Pillow into the project .venv); "
                         "the stdlib image port only passes PNG through")
