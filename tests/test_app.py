"""app.py: the application services behind the CLI (scan, identify, acquire), driven with fakes. No network."""

import json
import pathlib
import tempfile
import unittest
import zipfile

import app
from adapters.catalog.snapshot import LibretroNamesCatalog
from adapters.sources.fetcher import Fetcher
from adapters.sources.libretro_thumbnails import LibretroThumbnails
from adapters.store.sqlite_store import SqliteStore
from core.taxonomy import LicenceClass
from tests.test_fetcher import FakeClock, FakeTransport, ROBOTS_ALLOW
from tests.test_libretro_thumbnails import LISTING, PNG

FIX = pathlib.Path(__file__).parent / "fixtures"


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(self.tmp.name)
        self.roms = root / "roms"; self.roms.mkdir()
        (self.roms / "Elite (1985)(Firebird).d64").write_bytes(b"d64" * 10)
        (self.roms / "Last Ninja, The (Europe).crt").write_bytes(b"crt" * 10)
        (self.roms / "Uridium (1986)(Hewson).d64").write_bytes(b"x" * 10)
        with zipfile.ZipFile(self.roms / "Paradroid (Europe).zip", "w") as z:
            z.writestr("Paradroid (Europe).prg", b"prg")
        self.store = SqliteStore(root / "store")
        pages = {"https://raw.githubusercontent.com/robots.txt": ROBOTS_ALLOW}
        for e in json.loads(LISTING):
            pages[e["download_url"]] = (200, "image/png", PNG)
        self.transport = FakeTransport(pages)
        self.fetcher = Fetcher(transport=self.transport, clock=FakeClock(), user_agent="t")
        self.catalog = LibretroNamesCatalog(FIX / "github_contents_c64_named_boxarts.json")
        self.source = LibretroThumbnails(self.fetcher, offline_listing=FIX / "github_contents_c64_named_boxarts.json")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()


class Scan(Fixture):
    def test_scan_lists_parsed_roms(self):
        rows = app.run_scan(self.roms)
        self.assertEqual([r["title"] for r in rows], ["Elite", "Last Ninja, The", "Paradroid", "Uridium"])
        self.assertEqual(rows[0]["scheme"], "tosec")
        self.assertEqual(rows[2]["format"], "zip")
        self.assertEqual(rows[2]["inner_format"], "prg")


class Identify(Fixture):
    def test_identify_records_games_releases_roms_and_pending(self):
        summary = app.run_identify(self.roms, [self.catalog], self.store)
        self.assertEqual(summary["identified"], 3)
        self.assertEqual(summary["pending"], 1)
        self.assertEqual({g.title for g in self.store.games()}, {"Elite", "Last Ninja, The", "Paradroid"})
        pend = self.store.pending()
        self.assertEqual(pend[0]["rom"], "Uridium (1986)(Hewson).d64")
        self.assertEqual(pend[0]["reason"], "no-match")

    def test_identify_honours_accepted_overrides(self):
        app.run_identify(self.roms, [self.catalog], self.store,
                         accepted={"Uridium (1986)(Hewson).d64": "Paradroid"})
        self.assertEqual(self.store.pending(), [])
        self.assertEqual(len(self.store.games()), 3)

    def test_identify_is_idempotent(self):
        app.run_identify(self.roms, [self.catalog], self.store)
        app.run_identify(self.roms, [self.catalog], self.store)
        self.assertEqual(len(self.store.games()), 3)


class Acquire(Fixture):
    def test_dry_run_plans_but_fetches_nothing(self):
        app.run_identify(self.roms, [self.catalog], self.store)
        plan = app.run_acquire(self.store, [self.source], live=False)
        self.assertEqual(len(plan), 3)
        self.assertEqual(sorted(p["title"] for p in plan), ["Elite", "Last Ninja, The", "Paradroid"])
        self.assertEqual([c for c in self.transport.calls if c[0].endswith(".png")], [])
        self.assertEqual(list(self.store.assets()), [])

    def test_live_fetches_stores_with_provenance_and_skips_what_it_has(self):
        app.run_identify(self.roms, [self.catalog], self.store)
        done = app.run_acquire(self.store, [self.source], live=True, today="2026-12-24")
        self.assertEqual(len(done), 3)
        assets = list(self.store.assets())
        self.assertEqual(len(assets), 3)  # one row per game
        self.assertEqual(len({a.sha256 for a in assets}), 1)  # every fixture PNG is the same bytes -> one object
        self.assertEqual(len(list((pathlib.Path(self.tmp.name) / "store" / "objects").rglob("*.png"))), 1)
        a = sorted(assets, key=lambda x: x.game_id)[0]
        self.assertEqual(a.licence, LicenceClass.FAIR_USE_GREY)
        self.assertEqual(a.source_name, "libretro-thumbnails")
        self.assertEqual(a.retrieved_at, "2026-12-24")
        self.assertEqual((a.width, a.height), (1, 1))
        again = app.run_acquire(self.store, [self.source], live=True, today="2026-12-24")
        self.assertEqual(again, [])

    def test_acquire_before_identify_has_nothing_to_do(self):
        self.assertEqual(app.run_acquire(self.store, [self.source], live=False), [])


if __name__ == "__main__":
    unittest.main()
