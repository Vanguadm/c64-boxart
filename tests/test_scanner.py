"""adapters/roms/scanner.py: walk a ROM folder, hash files, look inside zips. Temp-dir fixtures only."""

import hashlib
import pathlib
import tempfile
import unittest
import zipfile

from adapters.roms import scanner as sc
from core.taxonomy import RomFormat


class Scan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        (self.root / "Elite (1985)(Firebird).d64").write_bytes(b"d64" * 100)
        (self.root / "sub").mkdir()
        (self.root / "sub" / "Paradroid (Europe).crt").write_bytes(b"crt" * 50)
        (self.root / "notes.txt").write_bytes(b"ignore me")
        (self.root / "Thumbs.db").write_bytes(b"x")
        with zipfile.ZipFile(self.root / "Uridium (1986)(Hewson).zip", "w") as z:
            z.writestr("Uridium (1986)(Hewson).prg", b"prg" * 20)
            z.writestr("readme.txt", b"hi")
        with zipfile.ZipFile(self.root / "Empty.zip", "w") as z:
            z.writestr("readme.txt", b"hi")

    def tearDown(self):
        self.tmp.cleanup()

    def test_finds_rom_files_recursively_and_skips_noise(self):
        roms = sc.scan(self.root)
        names = sorted(r.path.name for r in roms)
        self.assertEqual(names, ["Elite (1985)(Firebird).d64", "Paradroid (Europe).crt", "Uridium (1986)(Hewson).zip"])

    def test_hashes_and_sizes(self):
        r = next(r for r in sc.scan(self.root) if r.path.suffix == ".d64")
        self.assertEqual(r.sha1, hashlib.sha1(b"d64" * 100).hexdigest())
        self.assertEqual(r.size, 300)
        self.assertIs(r.format, RomFormat.D64)
        self.assertEqual(r.inner_format, None)

    def test_zip_reports_the_inner_rom_and_its_format(self):
        r = next(r for r in sc.scan(self.root) if r.path.suffix == ".zip")
        self.assertIs(r.format, RomFormat.ZIP)
        self.assertIs(r.inner_format, RomFormat.PRG)
        self.assertEqual(r.inner_name, "Uridium (1986)(Hewson).prg")
        self.assertEqual(r.inner_sha1, hashlib.sha1(b"prg" * 20).hexdigest())

    def test_zip_without_a_rom_inside_is_skipped_and_reported(self):
        roms, skipped = sc.scan(self.root, report=True)
        self.assertIn("Empty.zip", [s[0].name for s in skipped])
        self.assertNotIn("Empty.zip", [r.path.name for r in roms])

    def test_results_are_sorted_and_relative_to_root(self):
        roms = sc.scan(self.root)
        rels = [r.relpath for r in roms]
        self.assertEqual(rels, sorted(rels))
        self.assertIn("sub/Paradroid (Europe).crt", rels)

    def test_missing_folder_is_an_error(self):
        with self.assertRaises(sc.ScanError):
            sc.scan(self.root / "nope")


if __name__ == "__main__":
    unittest.main()
