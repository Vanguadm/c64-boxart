"""core/ports.py: the Protocols every adapter implements. Conformance is checked structurally."""

import unittest

from core import ports


class Ports(unittest.TestCase):
    def test_the_six_ports_exist_and_are_runtime_checkable(self):
        for name in ("SourcePort", "CatalogPort", "HashLookupPort", "StorePort", "ExportPort", "ImagePort"):
            p = getattr(ports, name)
            self.assertTrue(getattr(p, "_is_runtime_protocol", False), name)

    def test_a_minimal_source_conforms(self):
        class Fake:
            source = None
            def candidates(self, platform): return []
            def fetch(self, candidate): return b""
        self.assertIsInstance(Fake(), ports.SourcePort)

    def test_a_missing_method_fails_conformance(self):
        class Half:
            source = None
            def candidates(self, platform): return []
        self.assertNotIsInstance(Half(), ports.SourcePort)

    def test_candidate_and_fetched_shapes(self):
        c = ports.Candidate(source_name="s", title="Elite", url="https://x/y.png", kind=None, region=None, extra={})
        self.assertEqual(c.title, "Elite")
        f = ports.Fetched(url="https://x/y.png", content=b"\x89PNG", mime="image/png", licence=None, attribution="")
        self.assertEqual(f.mime, "image/png")


if __name__ == "__main__":
    unittest.main()


class CatalogEntries(unittest.TestCase):
    def test_catalog_entry_pairs_game_and_release(self):
        from core.ontology import Game, Release
        from core.taxonomy import NamingScheme, Platform, Region
        g = Game(id="game:elite", title="Elite", platform=Platform.C64)
        r = Release(id="rel:elite", game_id="game:elite", region=Region.UNKNOWN, year=1985, publisher="Firebird",
                    media=None, scheme=NamingScheme.UNKNOWN, scheme_name="Elite")
        e = ports.CatalogEntry(game=g, release=r)
        self.assertEqual(e.release.game_id, e.game.id)

        class Fake:
            def entries(self, platform): return [e]
        self.assertIsInstance(Fake(), ports.CatalogPort)
