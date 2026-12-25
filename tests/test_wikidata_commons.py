"""adapters/sources/wikidata_commons.py: Wikidata as CatalogPort, Commons as SourcePort. Synthetic fixtures, no network."""

import pathlib
import unittest

from adapters.sources import wikidata_commons as wc
from adapters.sources.fetcher import Fetcher
from core import ports
from core.taxonomy import AssetKind, LicenceClass, NamingScheme, Platform, Region
from tests.test_fetcher import FakeClock, FakeTransport, ROBOTS_ALLOW

FIX = pathlib.Path(__file__).parent / "fixtures"
PNG = (FIX / "one_pixel.png").read_bytes()


def transport():
    return FakeTransport({
        wc.sparql_url(wc.CATALOG_QUERY[Platform.C64]): (200, "application/sparql-results+json", (FIX / "wikidata_c64_catalog.json").read_bytes()),
        wc.sparql_url(wc.IMAGE_QUERY[Platform.C64]): (200, "application/sparql-results+json", (FIX / "wikidata_c64_with_image.json").read_bytes()),
        wc.imageinfo_url("File:Elite C64 cover.jpg"): (200, "application/json", (FIX / "commons_imageinfo_elite.json").read_bytes()),
        wc.imageinfo_url("File:Paradroid cover.png"): (200, "application/json", (FIX / "commons_imageinfo_paradroid.json").read_bytes()),
        "https://upload.wikimedia.org/wikipedia/commons/a/ab/Elite_C64_cover.jpg": (200, "image/jpeg", b"\xff\xd8\xff\xe0JFIF"),
        "https://upload.wikimedia.org/wikipedia/commons/b/bc/Paradroid_cover.png": (200, "image/png", PNG),
        "https://upload.wikimedia.org/robots.txt": ROBOTS_ALLOW,
    })


def fetcher(t):
    return Fetcher(transport=t, clock=FakeClock(), user_agent="t")


class Catalog(unittest.TestCase):
    def test_conforms_and_yields_game_release_pairs(self):
        cat = wc.WikidataCatalog(fetcher(transport()))
        self.assertIsInstance(cat, ports.CatalogPort)
        entries = list(cat.entries(Platform.C64))
        self.assertEqual([e.game.title for e in entries], ["Elite", "Paradroid", "The Last Ninja"])
        e = entries[0]
        self.assertEqual(e.game.id, "wd:Q1000001")
        self.assertEqual(e.release.game_id, "wd:Q1000001")
        self.assertEqual(e.release.year, 1985)
        self.assertEqual(e.release.publisher, "Firebird Software")
        self.assertEqual(e.release.region, Region.UNKNOWN)
        self.assertEqual(e.release.scheme, NamingScheme.UNKNOWN)

    def test_unlabelled_items_are_skipped_not_invented(self):
        entries = list(wc.WikidataCatalog(fetcher(transport())).entries(Platform.C64))
        self.assertNotIn("Q1000004", [e.game.title for e in entries])

    def test_missing_optional_fields_are_none_or_empty(self):
        e = list(wc.WikidataCatalog(fetcher(transport())).entries(Platform.C64))[2]
        self.assertIsNone(e.release.year)
        self.assertEqual(e.release.publisher, "")

    def test_sparql_url_is_a_get_with_the_query_encoded(self):
        u = wc.sparql_url("SELECT 1")
        self.assertTrue(u.startswith("https://query.wikidata.org/sparql?"))
        self.assertIn("query=SELECT", u)


class Images(unittest.TestCase):
    def test_conforms_and_lists_candidates_with_commons_titles(self):
        src = wc.CommonsImages(fetcher(transport()))
        self.assertIsInstance(src, ports.SourcePort)
        cs = list(src.candidates(Platform.C64))
        self.assertEqual([c.title for c in cs], ["Elite", "Paradroid"])
        self.assertEqual(cs[0].extra["commons_title"], "File:Elite C64 cover.jpg")
        self.assertEqual(cs[0].extra["wikidata"], "Q1000001")
        self.assertIs(cs[0].kind, AssetKind.BOX_FRONT)
        self.assertTrue(cs[0].url.startswith("https://commons.wikimedia.org/wiki/File:"))

    def test_fetch_maps_the_commons_licence_and_attribution(self):
        src = wc.CommonsImages(fetcher(transport()))
        elite = list(src.candidates(Platform.C64))[0]
        f = src.fetch(elite)
        self.assertEqual(f.licence, LicenceClass.CC_BY_SA)
        self.assertEqual(f.mime, "image/jpeg")
        self.assertIn("Firebird Software", f.attribution)
        self.assertIn("CC BY-SA 4.0", f.attribution)
        self.assertEqual(f.url, "https://upload.wikimedia.org/wikipedia/commons/a/ab/Elite_C64_cover.jpg")

    def test_unmapped_licence_string_is_unknown_never_guessed(self):
        src = wc.CommonsImages(fetcher(transport()))
        paradroid = list(src.candidates(Platform.C64))[1]
        self.assertEqual(src.fetch(paradroid).licence, LicenceClass.UNKNOWN)

    def test_licence_mapping_table(self):
        self.assertIs(wc.licence_from_short_name("CC0"), LicenceClass.CC0)
        self.assertIs(wc.licence_from_short_name("CC BY 4.0"), LicenceClass.CC_BY)
        self.assertIs(wc.licence_from_short_name("CC BY-SA 3.0"), LicenceClass.CC_BY_SA)
        self.assertIs(wc.licence_from_short_name("CC BY-NC-SA 2.0"), LicenceClass.CC_BY_NC_SA)
        self.assertIs(wc.licence_from_short_name("Public domain"), LicenceClass.PUBLIC_DOMAIN)
        self.assertIs(wc.licence_from_short_name(""), LicenceClass.UNKNOWN)
        self.assertIs(wc.licence_from_short_name("Fair use"), LicenceClass.UNKNOWN)

    def test_source_declares_wikimedia_hosts_and_api_exemptions(self):
        s = wc.CommonsImages(fetcher(transport())).source
        self.assertIn("upload.wikimedia.org", s.hosts)
        self.assertIn("query.wikidata.org", s.robots_exempt_hosts)
        self.assertIn("commons.wikimedia.org", s.robots_exempt_hosts)
        self.assertIs(s.licence_default, LicenceClass.UNKNOWN)


if __name__ == "__main__":
    unittest.main()


class Years(unittest.TestCase):
    def test_publication_year_before_the_c64_is_not_recorded_as_a_release_year(self):
        # Wikidata P577 is the game's first publication across platforms; a 1971 date cannot be a C64 release.
        b = {"item": {"type": "uri", "value": "http://www.wikidata.org/entity/Q77"},
             "itemLabel": {"xml:lang": "en", "type": "literal", "value": "Old Game"},
             "date": {"type": "literal", "value": "1971-01-01T00:00:00Z"}}
        e = wc._entry(b)
        self.assertIsNone(e.release.year)
        b["date"]["value"] = "1985-06-01T00:00:00Z"
        self.assertEqual(wc._entry(b).release.year, 1985)


class Etiquette(unittest.TestCase):
    """kb/docs/domain/04: non-interactive Action API calls carry maxlag; JSON; GET."""

    def test_imageinfo_url_carries_maxlag_and_json(self):
        u = wc.imageinfo_url("File:X.png")
        self.assertIn("maxlag=5", u)
        self.assertIn("format=json", u)
        self.assertTrue(u.startswith("https://commons.wikimedia.org/w/api.php?"))
