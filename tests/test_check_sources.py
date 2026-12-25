"""Tests for tools/check_sources.py (the kb/SOURCES.md gate). Stdlib unittest, zero network."""

import pathlib
import tempfile
import unittest

from tools import check_sources as cs

GOOD = """# SOURCES

## Domain
### Frontends
- https://docs.libretro.com/guides/roms-playlists-thumbnails/ — ROMs, Playlists, and Thumbnails (RetroArch rules) [libretro]
- https://github.com/libretro-thumbnails/libretro-thumbnails — libretro-thumbnails (the set we read) [libretro]
### Licensing
- https://commons.wikimedia.org/wiki/Commons:Licensing — Commons:Licensing (per-file licence) [wikimedia]

## Catalog
- https://en.wikipedia.org/wiki/Commodore_64 — Commodore 64 (platform article) [wikipedia]

## Considered and excluded
- https://gb64.com/ — GameBase64 (personal, non-commercial, view-only)
"""


class Parse(unittest.TestCase):
    def test_two_notebooks_titles_and_stop_at_excluded(self):
        e = cs.parse_sources(GOOD)
        self.assertEqual([x.topic for x in e], ["Domain", "Domain", "Domain", "Catalog"])
        self.assertEqual(e[0].title, "ROMs, Playlists, and Thumbnails")
        self.assertEqual(e[3].line, 11)
        self.assertEqual(len(e), 4)

    def test_topics_are_exactly_domain_and_catalog(self):
        self.assertEqual(cs.TOPICS, ("Domain", "Catalog"))

    def test_malformed_bullet(self):
        with self.assertRaises(cs.SourcesError) as c:
            cs.parse_sources(GOOD.replace(" — Commodore 64 (platform article) [wikipedia]", " Commodore 64"))
        self.assertIn("line 11", str(c.exception))

    def test_empty_topic_and_duplicate(self):
        with self.assertRaises(cs.SourcesError):
            cs.parse_sources("## Domain\n\n## Catalog\n- https://en.wikipedia.org/wiki/X — X [wikipedia]\n")
        with self.assertRaises(cs.SourcesError):
            cs.parse_sources("## Domain\n- https://docs.libretro.com/a — a [libretro]\n- https://docs.libretro.com/a — b [libretro]\n")


class Gates(unittest.TestCase):
    def test_allowlist_accepts_the_tiers(self):
        cs.check_allowlist(cs.parse_sources(GOOD))

    def test_allowlist_refuses_excluded_sources_by_decision(self):
        # GameBase64 and Lemon64 are excluded by owner decision 2026-12-24; the gate must enforce it.
        for url in ("https://gb64.com/game.php?id=1", "https://www.gamebase64.com/game.php?id=1",
                    "https://www.lemon64.com/game/elite"):
            with self.assertRaises(cs.SourcesError, msg=url):
                cs.check_allowlist([cs.Entry(url, "t", 1, "Catalog")])

    def test_allowlist_refuses_unknown_host(self):
        with self.assertRaises(cs.SourcesError):
            cs.check_allowlist([cs.Entry("https://example.com/x", "t", 1, "Domain")])

    def test_blocked_is_final(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "blocked-urls.txt"
            p.write_text("# c\nhttps://en.wikipedia.org/wiki/Commodore_64  norton flag\n", encoding="utf-8")
            blocked = cs.load_blocked(p)
        self.assertEqual(blocked, {"https://en.wikipedia.org/wiki/Commodore_64": "norton flag"})
        with self.assertRaises(cs.SourcesError) as c:
            cs.check_blocked(cs.parse_sources(GOOD), blocked)
        self.assertIn("BLOCKED (norton flag)", str(c.exception))
        cs.check_blocked(cs.parse_sources(GOOD), {})
        self.assertEqual(cs.load_blocked(pathlib.Path("/nonexistent/blocked.txt")), {})

    def test_cap_is_fifty_per_notebook(self):
        many = [cs.Entry(f"https://en.wikipedia.org/wiki/G{i}", "t", i, "Catalog") for i in range(51)]
        with self.assertRaises(cs.SourcesError):
            cs.check_caps(many)
        cs.check_caps(many[:50])

    def test_title_ok_and_pdf(self):
        self.assertTrue(cs.title_ok("Commodore 64", "Commodore 64 - Wikipedia", "text/html"))
        self.assertFalse(cs.title_ok("Commodore 64", "Amiga - Wikipedia", "text/html"))
        self.assertTrue(cs.title_ok("anything", "", "application/pdf"))
        self.assertTrue(cs.title_ok("ROMs, Playlists, and Thumbnails", "ROMs, Playlists, and Thumbnails - Libretro Docs", "text/html"))

    def test_diff_notebook(self):
        e = cs.parse_sources(GOOD)
        listing = {"sources": [
            {"url": "https://docs.libretro.com/guides/roms-playlists-thumbnails/", "status": "ready", "title": "ROMs"},
            {"url": "https://github.com/libretro-thumbnails/libretro-thumbnails", "status": "ready", "title": "Checking your browser"},
            {"url": "https://example.org/extra", "status": "ready", "title": "x"},
        ]}
        only_src, only_nb, not_ready = cs.diff_notebook([x for x in e if x.topic == "Domain"], listing)
        self.assertEqual(only_src, {"https://commons.wikimedia.org/wiki/Commons:Licensing"})
        self.assertEqual(only_nb, {"https://example.org/extra"})
        self.assertEqual(not_ready, {"https://github.com/libretro-thumbnails/libretro-thumbnails"})

    def test_doc_text_urls_must_be_approved(self):
        approved = {x.url for x in cs.parse_sources(GOOD)}
        errors, warnings = cs.check_doc_text(
            "Claim one. https://en.wikipedia.org/wiki/Commodore_64\n\nClaim two. https://example.com/no\n\nUnsourced block.\n",
            approved)
        self.assertEqual(errors, ["https://example.com/no"])
        self.assertEqual(warnings, ["Unsourced block."])

    def test_quotes_verbatim(self):
        missing = cs.check_quotes('> The thumbnail filename should exactly match — https://docs.libretro.com/x\n',
                                  ["The thumbnail filename should exactly match the game's title"])
        self.assertEqual(missing, [])
        self.assertEqual(cs.check_quotes("> never said this\n", ["other text"]), ["never said this"])


class Paths(unittest.TestCase):
    def test_kb_paths(self):
        self.assertEqual(cs.SOURCES.name, "SOURCES.md")
        self.assertEqual(cs.SOURCES.parent.name, "kb")
        self.assertEqual(cs.RAW.parent.name, "kb")
        self.assertEqual(cs.DOCS.parent.name, "kb")


if __name__ == "__main__":
    unittest.main()
