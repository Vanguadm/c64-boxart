"""tools/build_catalog.py: writes data/catalog-c64.json from the Wikidata CatalogPort (injectable fetcher)."""

import json
import pathlib
import tempfile
import unittest

from tools import build_catalog as bc
from adapters.sources.fetcher import Fetcher
from tests.test_fetcher import FakeClock
from tests.test_wikidata_commons import transport


class Build(unittest.TestCase):
    def test_build_writes_entries_with_provenance(self):
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "catalog-c64.json"
            n = bc.build(out, Fetcher(transport=transport(), clock=FakeClock(), user_agent="t"), today="2026-12-24")
            data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(n, 3)
        self.assertEqual(data["source"], "wikidata")
        self.assertEqual(data["licence"], "CC0")
        self.assertEqual(data["retrieved_at"], "2026-12-24")
        self.assertEqual(data["entries"][0]["game"]["title"], "Elite")


if __name__ == "__main__":
    unittest.main()
