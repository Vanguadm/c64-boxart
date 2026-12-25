"""ImagePort backed by Pillow. The ONLY module in the repo allowed to import PIL (tests/test_architecture.py)."""

from __future__ import annotations

import io

from PIL import Image  # noqa: E402

from core.ports import ImageInfo


class PillowImage:
    def inspect(self, content: bytes) -> ImageInfo:
        with Image.open(io.BytesIO(content)) as im:
            return ImageInfo(im.width, im.height, Image.MIME.get(im.format or "", "application/octet-stream"))

    def to_png(self, content: bytes) -> bytes:
        with Image.open(io.BytesIO(content)) as im:
            out = io.BytesIO()
            im.convert("RGBA" if im.mode in ("P", "LA", "RGBA") else "RGB").save(out, format="PNG", optimize=True)
            return out.getvalue()
