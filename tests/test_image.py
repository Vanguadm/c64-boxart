"""adapters/image: the ImagePort. Stdlib path reads PNG headers and passes PNG through; Pillow is optional and isolated."""

import pathlib
import unittest

from adapters.image import stdlib_image as si
from core import ports

PNG = (pathlib.Path(__file__).parent / "fixtures" / "one_pixel.png").read_bytes()


class StdlibImage(unittest.TestCase):
    def test_conforms(self):
        self.assertIsInstance(si.StdlibImage(), ports.ImagePort)

    def test_inspect_reads_png_dimensions_from_ihdr(self):
        info = si.StdlibImage().inspect(PNG)
        self.assertEqual((info.width, info.height, info.mime), (1, 1, "image/png"))

    def test_inspect_reads_jpeg_dimensions_from_sof(self):
        # minimal JPEG: SOI, APP0 stub, SOF0 with 7x5, then EOI
        jpeg = (b"\xff\xd8" + b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
                + b"\xff\xc0\x00\x11\x08\x00\x05\x00\x07\x03\x01\x22\x00\x02\x11\x01\x03\x11\x01" + b"\xff\xd9")
        info = si.StdlibImage().inspect(jpeg)
        self.assertEqual((info.width, info.height, info.mime), (7, 5, "image/jpeg"))

    def test_unknown_bytes_are_an_error(self):
        with self.assertRaises(si.ImageError):
            si.StdlibImage().inspect(b"GIF89a....")

    def test_to_png_passes_png_through_and_refuses_the_rest_with_the_pillow_hint(self):
        self.assertEqual(si.StdlibImage().to_png(PNG), PNG)
        with self.assertRaises(si.ImageError) as c:
            si.StdlibImage().to_png(b"\xff\xd8\xff\xe0JFIF")
        self.assertIn("Pillow", str(c.exception))


class Selection(unittest.TestCase):
    def test_default_picks_pillow_when_importable_else_stdlib(self):
        from adapters.image import get_image_port
        port = get_image_port()
        self.assertIsInstance(port, ports.ImagePort)
        try:
            import PIL  # noqa: F401
            self.assertEqual(type(port).__name__, "PillowImage")
        except ImportError:
            self.assertEqual(type(port).__name__, "StdlibImage")


if __name__ == "__main__":
    unittest.main()
