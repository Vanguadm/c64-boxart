"""Image port selection: Pillow when installed in the project .venv, else the stdlib port."""

from __future__ import annotations


def get_image_port():
    try:
        from adapters.image.pillow_image import PillowImage
        return PillowImage()
    except ImportError:
        from adapters.image.stdlib_image import StdlibImage
        return StdlibImage()
