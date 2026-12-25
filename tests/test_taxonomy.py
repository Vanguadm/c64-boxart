"""core/taxonomy.py: closed vocabularies. An unknown value is an error, never coerced."""

import unittest

from core import taxonomy as tx


class ClosedVocabularies(unittest.TestCase):
    def test_platform_has_c64_only_for_now(self):
        self.assertEqual(tx.Platform.C64.value, "c64")
        self.assertEqual({p.value for p in tx.Platform}, {"c64"})

    def test_rom_formats_are_the_vice_file_types(self):
        self.assertEqual({f.value for f in tx.RomFormat},
                         {"d64", "g64", "d71", "d81", "t64", "tap", "crt", "prg", "p00", "zip"})

    def test_asset_kinds(self):
        self.assertEqual({k.value for k in tx.AssetKind}, {
            "box-front", "box-back", "box-spine", "box-full", "cart-label", "tape-inlay", "disk-label",
            "screenshot-title", "screenshot-gameplay", "logo", "marquee", "fanart"})

    def test_naming_schemes(self):
        self.assertEqual({s.value for s in tx.NamingScheme}, {"tosec", "no-intro", "unknown"})

    def test_source_trust(self):
        self.assertEqual({t.value for t in tx.SourceTrust}, {"official", "community", "byo"})

    def test_regions_include_unknown(self):
        self.assertIn("unknown", {r.value for r in tx.Region})
        for r in ("europe", "usa", "world", "japan"):
            self.assertIn(r, {x.value for x in tx.Region})


class Validation(unittest.TestCase):
    def test_parse_accepts_known_values_case_insensitively(self):
        self.assertIs(tx.parse(tx.AssetKind, "Box-Front"), tx.AssetKind.BOX_FRONT)
        self.assertIs(tx.parse(tx.RomFormat, ".D64"), tx.RomFormat.D64)

    def test_parse_rejects_unknown_values_loudly(self):
        with self.assertRaises(tx.VocabularyError) as c:
            tx.parse(tx.AssetKind, "box-art")
        self.assertIn("box-art", str(c.exception))
        self.assertIn("AssetKind", str(c.exception))
        with self.assertRaises(tx.VocabularyError):
            tx.parse(tx.LicenceClass, "free")

    def test_language_is_iso_639_1(self):
        self.assertEqual(tx.parse_language("EN"), "en")
        self.assertEqual(tx.parse_language("de"), "de")
        for bad in ("eng", "e", "english", ""):
            with self.assertRaises(tx.VocabularyError, msg=bad):
                tx.parse_language(bad)


class Licences(unittest.TestCase):
    def test_every_licence_class_says_whether_it_is_redistributable(self):
        for lc in tx.LicenceClass:
            self.assertIsInstance(tx.LICENCES[lc].redistributable, bool, lc)
            self.assertIsInstance(tx.LICENCES[lc].attribution_required, bool, lc)

    def test_redistributable_set(self):
        redistributable = {lc.value for lc in tx.LicenceClass if tx.LICENCES[lc].redistributable}
        self.assertEqual(redistributable, {"public-domain", "cc0", "cc-by", "cc-by-sa"})

    def test_attribution_set(self):
        attrib = {lc.value for lc in tx.LicenceClass if tx.LICENCES[lc].attribution_required}
        self.assertEqual(attrib, {"cc-by", "cc-by-sa", "cc-by-nc", "cc-by-nc-sa"})

    def test_unknown_and_personal_are_never_redistributable(self):
        for v in ("unknown", "personal-noncommercial", "all-rights-reserved", "fair-use-grey",
                  "cc-by-nc", "cc-by-nc-sa"):
            self.assertFalse(tx.LICENCES[tx.parse(tx.LicenceClass, v)].redistributable, v)


class Layouts(unittest.TestCase):
    def test_every_asset_kind_has_at_least_one_export_target(self):
        for kind in tx.AssetKind:
            self.assertTrue(tx.EXPORT_TARGETS_FOR[kind], f"{kind.value} maps to no export target")

    def test_export_targets_are_closed(self):
        self.assertEqual({t.value for t in tx.ExportTarget},
                         {"retroarch", "launchbox", "emulationstation", "plain-tree"})
        self.assertEqual(tx.EXPORT_TARGETS_FOR[tx.AssetKind.BOX_FRONT], frozenset(tx.ExportTarget))


if __name__ == "__main__":
    unittest.main()
