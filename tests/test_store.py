"""adapters/store/sqlite_store.py: sqlite + content-addressed files + MANIFEST.jsonl. Idempotent, counted, gated."""

import hashlib
import json
import pathlib
import tempfile
import unittest

from adapters.store import sqlite_store as st
from core import ports
from core.ontology import Asset, Game, Release, Source
from core.taxonomy import AssetKind, LicenceClass, NamingScheme, Platform, Region, SourceTrust

PNG = (pathlib.Path(__file__).parent / "fixtures" / "one_pixel.png").read_bytes()


def asset(content=PNG, **over):
    base = dict(sha256=hashlib.sha256(content).hexdigest(), kind=AssetKind.BOX_FRONT, game_id="game:elite",
                depicts_release_id=None, source_name="libretro-thumbnails",
                url="https://raw.githubusercontent.com/x/Elite.png", retrieved_at="2026-12-24",
                licence=LicenceClass.FAIR_USE_GREY, attribution="libretro-thumbnails", width=1, height=1, mime="image/png")
    base.update(over)
    return Asset(**base)


def seed(store):
    store.add_source(Source(name="libretro-thumbnails", hosts=("github.com",), trust=SourceTrust.COMMUNITY,
                            licence_default=LicenceClass.FAIR_USE_GREY, honours_robots=True, min_interval_s=1.0,
                            needs_credentials=False))
    store.add_game(Game(id="game:elite", title="Elite", platform=Platform.C64))
    store.add_release(Release(id="rel:elite-eu", game_id="game:elite", region=Region.EUROPE, year=1985,
                              publisher="Firebird", media=None, scheme=NamingScheme.NO_INTRO, scheme_name="Elite (Europe)"))


class Store(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name) / "store"
        self.store = st.SqliteStore(self.root)
        seed(self.store)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_conforms_and_creates_layout(self):
        self.assertIsInstance(self.store, ports.StorePort)
        self.assertTrue((self.root / "store.sqlite").exists())
        self.assertTrue((self.root / "objects").is_dir())

    def test_put_writes_bytes_by_hash_and_a_manifest_line(self):
        a = asset()
        self.store.put(a, PNG)
        obj = self.root / "objects" / a.sha256[:2] / f"{a.sha256}.png"
        self.assertEqual(obj.read_bytes(), PNG)
        lines = (self.root / "MANIFEST.jsonl").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 1)
        rec = json.loads(lines[0])
        self.assertEqual(rec["sha256"], a.sha256)
        self.assertEqual(rec["licence"], "fair-use-grey")
        self.assertEqual(rec["source"], "libretro-thumbnails")
        self.assertEqual(rec["retrieved_at"], "2026-12-24")
        self.assertEqual(self.store.get(a.sha256), PNG)

    def test_put_refuses_bytes_that_do_not_hash_to_the_asset(self):
        with self.assertRaises(st.StoreError):
            self.store.put(asset(), b"not the png")

    def test_put_is_idempotent(self):
        a = asset()
        self.store.put(a, PNG)
        self.store.put(a, PNG)
        self.assertEqual(len(list(self.store.assets())), 1)
        self.assertEqual(len((self.root / "MANIFEST.jsonl").read_text(encoding="utf-8").splitlines()), 1)

    def test_put_enforces_the_ontology_relations(self):
        with self.assertRaises(st.StoreError):
            self.store.put(asset(game_id="game:nope"), PNG)
        with self.assertRaises(st.StoreError):
            self.store.put(asset(source_name="rogue"), PNG)
        with self.assertRaises(st.StoreError):
            self.store.put(asset(depicts_release_id="rel:nope"), PNG)
        self.store.put(asset(depicts_release_id="rel:elite-eu"), PNG)

    def test_assets_round_trip_through_sqlite(self):
        a = asset(depicts_release_id="rel:elite-eu", attribution="x; y")
        self.store.put(a, PNG)
        self.store.close()
        again = st.SqliteStore(self.root)
        self.assertEqual(list(again.assets()), [a])
        self.assertEqual(again.games()[0].title, "Elite")
        self.assertEqual(again.releases_of("game:elite")[0].id, "rel:elite-eu")
        again.close()

    def test_check_agrees_when_consistent_and_names_every_drift(self):
        self.store.put(asset(), PNG)
        self.assertEqual(self.store.check(), [])
        # drift 1: an object file vanished
        obj = next((self.root / "objects").rglob("*.png"))
        obj.unlink()
        problems = self.store.check()
        self.assertTrue(any("missing object" in p for p in problems))
        obj.write_bytes(PNG)
        # drift 2: manifest has a line the db lacks
        with (self.root / "MANIFEST.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"sha256": "f" * 64, "source": "x", "licence": "cc0", "retrieved_at": "2026-12-24"}) + "\n")
        self.assertTrue(any("manifest" in p for p in self.store.check()))

    def test_pending_matches_are_stored_for_human_review(self):
        self.store.put_pending("Uridium (1986)(Hewson).d64", [("Paradroid", 0.3), ("Elite", 0.1)], reason="no-match")
        p = self.store.pending()
        self.assertEqual(p[0]["rom"], "Uridium (1986)(Hewson).d64")
        self.assertEqual(p[0]["top"][0], ["Paradroid", 0.3])
        self.assertEqual(p[0]["reason"], "no-match")


if __name__ == "__main__":
    unittest.main()


class SharedBytes(unittest.TestCase):
    def test_same_picture_for_two_games_is_two_assets_one_object(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            s = st.SqliteStore(root); seed(s)
            s.add_game(Game(id="game:elite-plus", title="Elite Plus", platform=Platform.C64))
            s.put(asset(), PNG)
            s.put(asset(game_id="game:elite-plus"), PNG)
            self.assertEqual(len(list(s.assets())), 2)
            self.assertEqual(len(s.assets_of("game:elite-plus")), 1)
            self.assertEqual(len(list((root / "objects").rglob("*.png"))), 1)
            self.assertEqual(len((root / "MANIFEST.jsonl").read_text(encoding="utf-8").splitlines()), 2)
            self.assertEqual(s.check(), [])
            s.close()


class RomsOfGame(unittest.TestCase):
    def test_roms_of_walks_releases(self):
        with tempfile.TemporaryDirectory() as d:
            s = st.SqliteStore(pathlib.Path(d)); seed(s)
            from core.ontology import RomFile
            from core.taxonomy import RomFormat
            s.add_rom(RomFile(path="b/Elite.d64", sha1="b" * 40, size=1, format=RomFormat.D64, release_id="rel:elite-eu"))
            s.add_rom(RomFile(path="a/Elite.crt", sha1="c" * 40, size=1, format=RomFormat.CRT, release_id="rel:elite-eu"))
            self.assertEqual([r.path for r in s.roms_of("game:elite")], ["a/Elite.crt", "b/Elite.d64"])
            self.assertEqual(s.roms_of("game:nope"), [])
            s.close()
