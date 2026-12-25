"""adapters/export/plain_tree.py: <platform>/<asset-kind>/<Title>.<ext>, NOTICE.md, --pack keeps only redistributable."""

import pathlib
import tempfile
import unittest

from adapters.export import common as ex
from adapters.export import plain_tree as pt
from adapters.store.sqlite_store import SqliteStore
from core import ports
from core.ontology import Game
from core.taxonomy import AssetKind, LicenceClass, Platform
from tests.test_store import PNG, asset, seed


class PlainTree(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.store = SqliteStore(root / "store"); seed(self.store)
        self.store.add_game(Game(id="game:cc0", title="Free: Game?", platform=Platform.C64))
        self.store.put(asset(), PNG)
        self.store.put(asset(game_id="game:cc0", licence=LicenceClass.CC0), PNG)
        self.dest = root / "tree"

    def tearDown(self):
        self.store.close(); self.tmp.cleanup()

    def test_conforms_and_lays_out_platform_kind_title(self):
        e = pt.PlainTreeExporter(self.store)
        self.assertIsInstance(e, ports.ExportPort)
        written = e.write(e.plan(mode=ex.LOCAL), self.dest)
        rel = sorted(str(p.relative_to(self.dest)).replace("\\", "/") for p in written)
        self.assertEqual(rel, ["NOTICE.md", "c64/box-front/Elite.png", "c64/box-front/Free_ Game_.png"])

    def test_pack_mode_leaves_the_grey_asset_out_and_says_so(self):
        e = pt.PlainTreeExporter(self.store)
        plan = e.plan(mode=ex.PACK)
        written = e.write(plan, self.dest)
        rel = sorted(str(p.relative_to(self.dest)).replace("\\", "/") for p in written)
        self.assertEqual(rel, ["NOTICE.md", "c64/box-front/Free_ Game_.png"])
        self.assertIn("Elite", (self.dest / "NOTICE.md").read_text(encoding="utf-8"))

    def test_layout_is_declared_in_the_ontology(self):
        lay = pt.LAYOUT
        self.assertEqual(lay.target.value, "plain-tree")
        self.assertEqual(lay.metadata_file, "NOTICE.md")


if __name__ == "__main__":
    unittest.main()
