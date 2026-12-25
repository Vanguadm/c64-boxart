"""adapters/sources/libretro_thumbnails.py against synthetic GitHub git-tree fixtures. No network.

Why trees, and why two requests: the GitHub *contents* API caps a directory at 1000 entries, and the
*recursive* tree of the whole repo is truncated too (58,758 entries / 17 MB on 2026-12-24). So the adapter
reads the small root tree, finds the Named_Boxarts subtree sha, and reads that one folder's tree."""

import json
import pathlib
import unittest

from adapters.sources import libretro_thumbnails as lt
from adapters.sources.fetcher import Fetcher
from core import ports
from core.taxonomy import AssetKind, LicenceClass, Platform, Region, SourceTrust
from tests.test_fetcher import FakeClock, FakeTransport, ROBOTS_ALLOW

FIX = pathlib.Path(__file__).parent / "fixtures"
ROOT_TREE = (FIX / "github_root_tree_c64.json").read_bytes()
SUBTREE = (FIX / "github_subtree_c64_boxarts.json").read_bytes()
PNG = (FIX / "one_pixel.png").read_bytes()
SNAPS = json.dumps({"sha": "7" * 40, "tree": [{"path": "Elite (Europe).png", "type": "blob", "sha": "a" * 40, "size": 1}],
                    "truncated": False}).encode()


def pages_for(subtree_bytes=SUBTREE):
    pages = {lt.root_tree_url(Platform.C64): (200, "application/json", ROOT_TREE),
             lt.tree_url(Platform.C64, "6" * 40): (200, "application/json", subtree_bytes),
             lt.tree_url(Platform.C64, "7" * 40): (200, "application/json", SNAPS),
             lt.tree_url(Platform.C64, "8" * 40): (200, "application/json", SNAPS),
             "https://raw.githubusercontent.com/robots.txt": ROBOTS_ALLOW}
    for folder, blob in (("Named_Boxarts", subtree_bytes), ("Named_Snaps", SNAPS), ("Named_Titles", SNAPS)):
        for e in json.loads(blob)["tree"]:
            pages[lt.raw_url(Platform.C64, f"{folder}/{e['path']}")] = (200, "image/png", PNG)
    return pages


def make(subtree_bytes=SUBTREE):
    t = FakeTransport(pages_for(subtree_bytes))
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

    def test_two_requests_root_then_subtree_and_png_blobs_only(self):
        a, t = make()
        cs = list(a.candidates(Platform.C64))
        api_calls = [c[0] for c in t.calls if "api.github.com" in c[0]]
        self.assertEqual(api_calls, [lt.root_tree_url(Platform.C64), lt.tree_url(Platform.C64, "6" * 40)])
        self.assertEqual([c.title for c in cs], ["Elite", "Last Ninja, The", "Paradroid", "International Karate"])
        self.assertEqual(cs[0].region, Region.EUROPE)
        self.assertEqual(cs[3].region, Region.USA)
        self.assertTrue(all(c.kind is AssetKind.BOX_FRONT for c in cs))
        self.assertEqual(cs[0].extra["name"], "Elite (Europe).png")
        self.assertEqual(cs[0].url, "https://raw.githubusercontent.com/libretro-thumbnails/Commodore_-_64/master/Named_Boxarts/Elite%20%28Europe%29.png")

    def test_root_tree_is_fetched_once_for_all_kinds(self):
        a, t = make()
        list(a.candidates(Platform.C64)); list(a.candidates(Platform.C64, kind=AssetKind.SCREENSHOT_TITLE))
        self.assertEqual([c[0] for c in t.calls].count(lt.root_tree_url(Platform.C64)), 1)

    def test_snaps_and_titles_are_separate_kinds(self):
        a, _ = make()
        snaps = list(a.candidates(Platform.C64, kind=AssetKind.SCREENSHOT_GAMEPLAY))
        self.assertEqual([c.title for c in snaps], ["Elite"])
        self.assertIs(snaps[0].kind, AssetKind.SCREENSHOT_GAMEPLAY)
        self.assertTrue(snaps[0].url.endswith("/Named_Snaps/Elite%20%28Europe%29.png"))

    def test_truncated_subtree_is_a_loud_error_not_a_partial_set(self):
        tree = json.loads(SUBTREE); tree["truncated"] = True
        a, _ = make(json.dumps(tree).encode())
        with self.assertRaises(lt.ListingIncomplete):
            list(a.candidates(Platform.C64))

    def test_missing_folder_in_root_tree_is_an_error(self):
        a, t = make()
        t.pages[lt.root_tree_url(Platform.C64)] = (200, "application/json", json.dumps({"tree": [], "truncated": False}).encode())
        with self.assertRaises(lt.ListingIncomplete):
            list(a.candidates(Platform.C64))

    def test_candidates_can_come_from_an_offline_subtree_file(self):
        a = lt.LibretroThumbnails(Fetcher(transport=FakeTransport({}), clock=FakeClock(), user_agent="t"),
                                  offline_listing=FIX / "github_subtree_c64_boxarts.json")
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
