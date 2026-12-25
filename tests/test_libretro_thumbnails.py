"""adapters/sources/libretro_thumbnails.py against a synthetic GitHub git-tree fixture. No network.

The GitHub *contents* API caps a directory listing at 1000 entries and the real C64 Named_Boxarts set is
larger (a recorded listing stopped at 'Gh...'), so the adapter reads the repository tree instead."""

import json
import pathlib
import unittest

from adapters.sources import libretro_thumbnails as lt
from adapters.sources.fetcher import Fetcher
from core import ports
from core.taxonomy import AssetKind, LicenceClass, Platform, Region, SourceTrust
from tests.test_fetcher import FakeClock, FakeTransport, ROBOTS_ALLOW

FIX = pathlib.Path(__file__).parent / "fixtures"
TREE = (FIX / "github_tree_c64.json").read_bytes()
PNG = (FIX / "one_pixel.png").read_bytes()


def pages_for(tree_bytes=TREE):
    pages = {lt.TREE_URL[Platform.C64]: (200, "application/json", tree_bytes),
             "https://raw.githubusercontent.com/robots.txt": ROBOTS_ALLOW}
    for e in json.loads(tree_bytes)["tree"]:
        if e["type"] == "blob":
            pages[lt.raw_url(Platform.C64, e["path"])] = (200, "image/png" if e["path"].endswith(".png") else "text/plain", PNG)
    return pages


def make(tree_bytes=TREE):
    t = FakeTransport(pages_for(tree_bytes))
    return lt.LibretroThumbnails(Fetcher(transport=t, clock=FakeClock(), user_agent="t")), t


class Adapter(unittest.TestCase):
    def test_conforms_to_source_port_and_declares_itself(self):
        a, _ = make()
        self.assertIsInstance(a, ports.SourcePort)
        self.assertEqual(a.source.name, "libretro-thumbnails")
        self.assertEqual(a.source.trust, SourceTrust.COMMUNITY)
        self.assertEqual(a.source.licence_default, LicenceClass.FAIR_USE_GREY)
        self.assertIn("api.github.com", a.source.robots_exempt_hosts)
        self.assertFalse(a.source.needs_credentials)

    def test_candidates_are_the_boxart_blobs_with_no_intro_titles_parsed(self):
        a, _ = make()
        cs = list(a.candidates(Platform.C64))
        self.assertEqual([c.title for c in cs], ["Elite", "Last Ninja, The", "Paradroid", "International Karate"])
        self.assertEqual(cs[0].region, Region.EUROPE)
        self.assertEqual(cs[3].region, Region.USA)  # first of (USA, Europe)
        self.assertTrue(all(c.kind is AssetKind.BOX_FRONT for c in cs))
        self.assertEqual(cs[0].extra["name"], "Elite (Europe).png")
        self.assertEqual(cs[0].url, "https://raw.githubusercontent.com/libretro-thumbnails/Commodore_-_64/master/Named_Boxarts/Elite%20%28Europe%29.png")

    def test_snaps_and_titles_are_separate_kinds_when_asked(self):
        a, _ = make()
        snaps = list(a.candidates(Platform.C64, kind=AssetKind.SCREENSHOT_GAMEPLAY))
        titles = list(a.candidates(Platform.C64, kind=AssetKind.SCREENSHOT_TITLE))
        self.assertEqual([c.title for c in snaps], ["Elite"])
        self.assertEqual([c.title for c in titles], ["Elite"])
        self.assertIs(snaps[0].kind, AssetKind.SCREENSHOT_GAMEPLAY)

    def test_truncated_tree_is_a_loud_error_not_a_partial_set(self):
        tree = json.loads(TREE); tree["truncated"] = True
        a, _ = make(json.dumps(tree).encode())
        with self.assertRaises(lt.ListingIncomplete):
            list(a.candidates(Platform.C64))

    def test_candidates_can_come_from_an_offline_tree_file(self):
        a = lt.LibretroThumbnails(Fetcher(transport=FakeTransport({}), clock=FakeClock(), user_agent="t"),
                                  offline_listing=FIX / "github_tree_c64.json")
        self.assertEqual(len(list(a.candidates(Platform.C64))), 4)

    def test_fetch_returns_png_with_fair_use_grey_and_attribution(self):
        a, t = make()
        c = list(a.candidates(Platform.C64))[0]
        f = a.fetch(c)
        self.assertEqual(f.content, PNG)
        self.assertEqual(f.mime, "image/png")
        self.assertEqual(f.licence, LicenceClass.FAIR_USE_GREY)
        self.assertIn("libretro-thumbnails", f.attribution)
        self.assertEqual(f.url, c.url)

    def test_non_png_bytes_are_refused(self):
        a, t = make()
        c = list(a.candidates(Platform.C64))[0]
        t.pages[c.url] = (200, "image/png", b"GIF89a....")
        with self.assertRaises(lt.NotAnImage):
            a.fetch(c)


if __name__ == "__main__":
    unittest.main()
