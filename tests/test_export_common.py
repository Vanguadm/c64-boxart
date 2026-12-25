"""adapters/export/common.py: plan -> apply with policy gating, NOTICE.md, safe filenames. Layout-agnostic."""

import pathlib
import tempfile
import unittest

from adapters.export import common as ex
from adapters.store.sqlite_store import SqliteStore
from core.ontology import Game
from core.taxonomy import AssetKind, ExportTarget, LicenceClass, Platform
from tests.test_store import PNG, asset, seed


class Filenames(unittest.TestCase):
    def test_windows_reserved_characters_and_names_are_made_safe(self):
        self.assertEqual(ex.safe_filename('Bard\'s Tale II: The Destiny Knight'), "Bard's Tale II_ The Destiny Knight")
        self.assertEqual(ex.safe_filename("A<B>C|D?E*F/G\\H\"I"), "A_B_C_D_E_F_G_H_I")
        self.assertEqual(ex.safe_filename("CON"), "CON_")
        self.assertEqual(ex.safe_filename("trailing dot."), "trailing dot")
        self.assertEqual(ex.safe_filename("   "), "_")


class Plan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.store = SqliteStore(root / "store"); seed(self.store)
        self.store.add_game(Game(id="game:cc0", title="Free Game", platform=Platform.C64))
        self.store.add_game(Game(id="game:unk", title="Mystery", platform=Platform.C64))
        self.store.put(asset(), PNG)                                                   # fair-use-grey, Elite
        self.store.put(asset(game_id="game:cc0", licence=LicenceClass.CC_BY, attribution="Jane Doe"), PNG)
        self.store.put(asset(game_id="game:unk", licence=LicenceClass.UNKNOWN), PNG)
        self.dest = root / "out"

    def tearDown(self):
        self.store.close(); self.tmp.cleanup()

    def layout(self, a, game):
        return pathlib.Path(game.title + ".png")

    def test_plan_gates_every_asset_and_reports_refusals(self):
        plan = ex.plan(self.store, ExportTarget.PLAIN_TREE, ex.LOCAL, self.layout)
        kept = {p.game.title for p in plan.items}
        self.assertEqual(kept, {"Elite", "Free Game"})
        self.assertEqual([r.game.title for r in plan.refused], ["Mystery"])
        self.assertIn("unknown", plan.refused[0].reason)

    def test_pack_mode_keeps_only_redistributable(self):
        plan = ex.plan(self.store, ExportTarget.PLAIN_TREE, ex.PACK, self.layout)
        self.assertEqual({p.game.title for p in plan.items}, {"Free Game"})
        self.assertEqual({r.game.title for r in plan.refused}, {"Elite", "Mystery"})

    def test_apply_writes_files_and_notice_and_returns_what_it_wrote(self):
        plan = ex.plan(self.store, ExportTarget.PLAIN_TREE, ex.LOCAL, self.layout)
        written = ex.apply(plan, self.dest, self.store)
        self.assertEqual(sorted(p.name for p in written), ["Elite.png", "Free Game.png", "NOTICE.md"])
        self.assertEqual((self.dest / "Elite.png").read_bytes(), PNG)
        notice = (self.dest / "NOTICE.md").read_text(encoding="utf-8")
        self.assertIn("fair-use-grey", notice)
        self.assertIn("Jane Doe", notice)
        self.assertIn("https://raw.githubusercontent.com/x/Elite.png", notice)
        self.assertIn("local use", notice.lower())
        self.assertIn("Mystery", notice)  # refusals are listed, loudly

    def test_apply_is_idempotent_and_never_overwrites_a_different_file(self):
        plan = ex.plan(self.store, ExportTarget.PLAIN_TREE, ex.LOCAL, self.layout)
        ex.apply(plan, self.dest, self.store)
        ex.apply(plan, self.dest, self.store)
        (self.dest / "Elite.png").write_bytes(b"user's own picture")
        with self.assertRaises(ex.ExportError):
            ex.apply(plan, self.dest, self.store)
        self.assertEqual((self.dest / "Elite.png").read_bytes(), b"user's own picture")
        ex.apply(plan, self.dest, self.store, overwrite=True)
        self.assertEqual((self.dest / "Elite.png").read_bytes(), PNG)

    def test_dry_run_describes_without_writing(self):
        plan = ex.plan(self.store, ExportTarget.PLAIN_TREE, ex.LOCAL, self.layout)
        lines = ex.describe(plan, self.dest)
        self.assertTrue(any("Elite.png" in l for l in lines))
        self.assertTrue(any("REFUSED" in l and "Mystery" in l for l in lines))
        self.assertFalse(self.dest.exists())


if __name__ == "__main__":
    unittest.main()
