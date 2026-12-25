"""core/naming.py: TOSEC and No-Intro file names -> ParsedName. Unknown shapes are UnknownScheme, never a guess."""

import unittest

from core import naming as nm
from core.taxonomy import NamingScheme, Region


class Tosec(unittest.TestCase):
    def test_minimal_title_year_publisher(self):
        p = nm.parse("Elite (1985)(Firebird).d64")
        self.assertEqual(p.scheme, NamingScheme.TOSEC)
        self.assertEqual(p.title, "Elite")
        self.assertEqual(p.year, 1985)
        self.assertEqual(p.publisher, "Firebird")
        self.assertEqual(p.region, Region.UNKNOWN)
        self.assertEqual(p.extension, "d64")

    def test_unknown_year_and_publisher_markers(self):
        p = nm.parse("Some Game (19xx)(-).t64")
        self.assertEqual(p.scheme, NamingScheme.TOSEC)
        self.assertIsNone(p.year)
        self.assertEqual(p.publisher, "")

    def test_region_language_and_flags(self):
        p = nm.parse("Elite (1985)(Firebird)(US)[cr Fairlight][t +3].d64")
        self.assertEqual(p.region, Region.USA)
        self.assertEqual(p.flags, ("cr Fairlight", "t +3"))
        p2 = nm.parse("Giana Sisters, The Great (1987)(Rainbow Arts)(DE)(de)[a].d64")
        self.assertEqual(p2.region, Region.GERMANY)
        self.assertEqual(p2.language, "de")
        self.assertEqual(p2.title, "Giana Sisters, The Great")

    def test_media_and_disk_markers_are_kept_as_flags_not_title(self):
        p = nm.parse("Maniac Mansion (1987)(Lucasfilm Games)(Disk 1 of 2)[cr].d64")
        self.assertEqual(p.title, "Maniac Mansion")
        self.assertIn("Disk 1 of 2", p.flags)

    def test_zip_container_extension(self):
        p = nm.parse("Elite (1985)(Firebird).zip")
        self.assertEqual(p.extension, "zip")


class NoIntro(unittest.TestCase):
    def test_title_region(self):
        p = nm.parse("Elite (Europe).crt")
        self.assertEqual(p.scheme, NamingScheme.NO_INTRO)
        self.assertEqual(p.title, "Elite")
        self.assertEqual(p.region, Region.EUROPE)
        self.assertIsNone(p.year)

    def test_region_revision_and_language(self):
        p = nm.parse("International Karate (USA) (Rev 1) (En).crt")
        self.assertEqual(p.region, Region.USA)
        self.assertEqual(p.revision, "Rev 1")
        self.assertEqual(p.language, "en")

    def test_multi_region_takes_world_when_three_or_more(self):
        p = nm.parse("Pac-Man (USA, Europe).crt")
        self.assertEqual(p.region, Region.USA)
        self.assertEqual(p.regions, (Region.USA, Region.EUROPE))
        p2 = nm.parse("Pac-Man (USA, Europe, Japan).crt")
        self.assertEqual(p2.region, Region.WORLD)

    def test_the_article_is_normalised_in_sort_title_only(self):
        p = nm.parse("Last Ninja, The (Europe).d64")
        self.assertEqual(p.title, "Last Ninja, The")
        self.assertEqual(p.display_title, "The Last Ninja")


class Unknown(unittest.TestCase):
    def test_bare_name_is_unknown_scheme_with_title_kept(self):
        p = nm.parse("elite.d64")
        self.assertEqual(p.scheme, NamingScheme.UNKNOWN)
        self.assertEqual(p.title, "elite")
        self.assertEqual(p.extension, "d64")

    def test_mangled_names_are_unknown_not_guessed(self):
        for name in ("Elite [1985] Firebird.d64", "Elite (Firebird)(1985).d64", "Elite(1985)(Firebird).d64"):
            p = nm.parse(name)
            self.assertEqual(p.scheme, NamingScheme.UNKNOWN, name)
            self.assertIsNone(p.year, name)

    def test_unsupported_extension_is_an_error(self):
        with self.assertRaises(nm.NamingError):
            nm.parse("Elite (1985)(Firebird).exe")

    def test_path_is_reduced_to_its_basename(self):
        p = nm.parse(r"C:\roms\c64\Elite (1985)(Firebird).d64")
        self.assertEqual(p.title, "Elite")
        self.assertEqual(p.scheme, NamingScheme.TOSEC)


if __name__ == "__main__":
    unittest.main()


class TosecFromTheConvention(unittest.TestCase):
    """kb/docs/domain/06: 'Title version (demo) (date)(publisher)(system)(video)(country)(language)(copyright)(devstatus)(media type)(media label)[flags][more info]'."""

    def test_date_shapes_199x_and_full_dates(self):
        self.assertIsNone(nm.parse("Game (199x)(-).d64").year)
        self.assertEqual(nm.parse("Game (1985-03-12)(Pub).d64").year, 1985)
        self.assertEqual(nm.parse("Game (19xx-03)(Pub).d64").year, None)

    def test_version_token_before_the_date_is_not_part_of_the_title(self):
        p = nm.parse("Elite v1.1 (1985)(Firebird).d64")
        self.assertEqual((p.title, p.revision), ("Elite", "v1.1"))
        p2 = nm.parse("Elite Rev 2 (1985)(Firebird).d64")
        self.assertEqual((p2.title, p2.revision), ("Elite", "Rev 2"))

    def test_demo_group_before_the_date(self):
        p = nm.parse("Elite (demo) (1985)(Firebird).d64")
        self.assertEqual(p.title, "Elite")
        self.assertIn("demo", p.flags)

    def test_multi_country_and_multi_language_flags(self):
        p = nm.parse("Game (1988)(Pub)(DE-FR)(de-fr).d64")
        self.assertEqual(p.region, Region.GERMANY)
        self.assertEqual(p.regions, (Region.GERMANY, Region.FRANCE))
        self.assertEqual(p.language, "de")
        p2 = nm.parse("Game (1988)(Pub)(M3).d64")
        self.assertIn("M3", p2.flags)

    def test_unknown_publisher_hyphen_and_multiple_publishers(self):
        self.assertEqual(nm.parse("Game (1988)(-).d64").publisher, "")
        self.assertEqual(nm.parse("Game (1988)(Hewson - Firebird).d64").publisher, "Hewson - Firebird")

    def test_media_type_and_more_info_flags(self):
        p = nm.parse("Game (1988)(Pub)(Tape 2 of 2 Side B)[cr Remember][aka Spiel].t64")
        self.assertIn("Tape 2 of 2 Side B", p.flags)
        self.assertIn("aka Spiel", p.flags)


class NoIntroFromTheConvention(unittest.TestCase):
    """kb/docs/domain/06: '[BIOS flag] Title (Region) (Languages) (Version) (Devstatus) (Additional) (Special) (License) [Status]'."""

    def test_languages_devstatus_licence_and_status(self):
        p = nm.parse("Game (Europe) (En,Fr,De) (Rev 1) (Beta) (Unl) [b].crt")
        self.assertEqual(p.language, "en")
        self.assertEqual(p.revision, "Rev 1")
        for f in ("Beta", "Unl", "b"):
            self.assertIn(f, p.flags)

    def test_bios_flag_prefix(self):
        p = nm.parse("[BIOS] Commodore 64 Kernal (World).crt")
        self.assertEqual(p.title, "Commodore 64 Kernal")
        self.assertIn("BIOS", p.flags)
        self.assertEqual(p.region, Region.WORLD)
