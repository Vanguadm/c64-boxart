"""adapters/catalog/snapshot.py: the vendored CC0 catalog file as a CatalogPort, plus the libretro name list."""

import json
import pathlib
import tempfile
import unittest

from adapters.catalog import snapshot as sn
from core import ports
from core.ontology import to_jsonld
from core.taxonomy import Platform

FIX = pathlib.Path(__file__).parent / "fixtures"


class Snapshot(unittest.TestCase):
    def test_round_trips_catalog_entries_through_a_json_file(self):
        from adapters.sources import wikidata_commons as wc
        from adapters.sources.fetcher import Fetcher
        from tests.test_fetcher import FakeClock
        from tests.test_wikidata_commons import transport
        entries = list(wc.WikidataCatalog(Fetcher(transport=transport(), clock=FakeClock(), user_agent="t")).entries(Platform.C64))
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "catalog-c64.json"
            sn.write(path, entries, source="wikidata", retrieved_at="2026-12-24", licence="CC0")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["source"], "wikidata")
            self.assertEqual(data["licence"], "CC0")
            self.assertEqual(len(data["entries"]), 3)
            cat = sn.SnapshotCatalog(path)
            self.assertIsInstance(cat, ports.CatalogPort)
            again = list(cat.entries(Platform.C64))
        self.assertEqual(again, entries)

    def test_titles_index_maps_title_to_ids(self):
        from adapters.sources import wikidata_commons as wc
        from adapters.sources.fetcher import Fetcher
        from tests.test_fetcher import FakeClock
        from tests.test_wikidata_commons import transport
        entries = list(wc.WikidataCatalog(Fetcher(transport=transport(), clock=FakeClock(), user_agent="t")).entries(Platform.C64))
        idx = sn.titles_index(entries)
        self.assertEqual(idx["Elite"], ("wd:Q1000001", "wd:Q1000001"))

    def test_missing_snapshot_is_a_clear_error_naming_the_build_tool(self):
        with self.assertRaises(sn.SnapshotError) as c:
            list(sn.SnapshotCatalog(pathlib.Path("/nonexistent/catalog-c64.json")).entries(Platform.C64))
        self.assertIn("build_catalog", str(c.exception))

    def test_libretro_names_become_catalog_entries_too(self):
        cat = sn.LibretroNamesCatalog(FIX / "github_contents_c64_named_boxarts.json")
        entries = list(cat.entries(Platform.C64))
        self.assertEqual([e.game.title for e in entries], ["Elite", "Last Ninja, The", "Paradroid", "International Karate"])
        self.assertTrue(all(e.game.id.startswith("lr:") for e in entries))
        self.assertEqual(entries[0].release.scheme.value, "no-intro")
        self.assertEqual(entries[0].release.region.value, "europe")


if __name__ == "__main__":
    unittest.main()
