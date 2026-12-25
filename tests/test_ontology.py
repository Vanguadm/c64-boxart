"""core/ontology.py: entities, relations, validators, JSON-LD round trip. Pure, no I/O."""

import unittest

from core import ontology as on
from core.taxonomy import (AssetKind, LicenceClass, NamingScheme, Platform, Region, RomFormat,
                           SourceTrust, ExportTarget)


def game():
    return on.Game(id="game:elite", title="Elite", platform=Platform.C64)


def release():
    return on.Release(id="rel:elite-eu-1985", game_id="game:elite", region=Region.EUROPE, year=1985,
                      publisher="Firebird", media=RomFormat.D64, scheme=NamingScheme.TOSEC,
                      scheme_name="Elite (1985)(Firebird)")


def source():
    return on.Source(name="libretro-thumbnails", hosts=("raw.githubusercontent.com", "github.com"),
                     trust=SourceTrust.COMMUNITY, licence_default=LicenceClass.FAIR_USE_GREY,
                     honours_robots=True, min_interval_s=1.0, needs_credentials=False)


def asset(**over):
    base = dict(sha256="a" * 64, kind=AssetKind.BOX_FRONT, game_id="game:elite",
                depicts_release_id="rel:elite-eu-1985", source_name="libretro-thumbnails",
                url="https://raw.githubusercontent.com/libretro-thumbnails/Commodore_-_64/master/Named_Boxarts/Elite.png",
                retrieved_at="2026-12-24", licence=LicenceClass.FAIR_USE_GREY, attribution="",
                width=512, height=512, mime="image/png")
    base.update(over)
    return on.Asset(**base)


class Entities(unittest.TestCase):
    def test_valid_asset_passes(self):
        on.validate(asset())

    def test_asset_without_source_is_invalid(self):
        with self.assertRaises(on.OntologyError):
            on.validate(asset(source_name=""))

    def test_asset_licence_must_be_a_licence_class(self):
        with self.assertRaises(on.OntologyError):
            on.validate(asset(licence="cc-by"))

    def test_asset_sha256_and_date_shapes(self):
        with self.assertRaises(on.OntologyError):
            on.validate(asset(sha256="abc"))
        with self.assertRaises(on.OntologyError):
            on.validate(asset(retrieved_at="24/12/2026"))

    def test_asset_url_must_be_https(self):
        with self.assertRaises(on.OntologyError):
            on.validate(asset(url="http://example.com/x.png"))

    def test_asset_may_depict_no_specific_release(self):
        on.validate(asset(depicts_release_id=None))

    def test_romfile_shape(self):
        rf = on.RomFile(path="Elite (1985)(Firebird).d64", sha1="b" * 40, size=174848,
                        format=RomFormat.D64, release_id="rel:elite-eu-1985")
        on.validate(rf)
        with self.assertRaises(on.OntologyError):
            on.validate(on.RomFile(path="x.d64", sha1="short", size=1, format=RomFormat.D64, release_id="r"))

    def test_layout_shape(self):
        lay = on.Layout(target=ExportTarget.RETROARCH, path_template="{playlist}/Named_Boxarts/{label}.png",
                        filename_rule="retroarch-label", formats=("image/png",))
        on.validate(lay)
        with self.assertRaises(on.OntologyError):
            on.validate(on.Layout(target=ExportTarget.RETROARCH, path_template="", filename_rule="x", formats=()))


class Relations(unittest.TestCase):
    def test_release_needs_its_game(self):
        cat = on.Catalog()
        with self.assertRaises(on.OntologyError):
            cat.add_release(release())
        cat.add_game(game())
        cat.add_release(release())
        self.assertEqual(cat.releases_of("game:elite")[0].id, "rel:elite-eu-1985")

    def test_romfile_needs_its_release_and_belongs_to_exactly_one(self):
        cat = on.Catalog()
        cat.add_game(game())
        rf = on.RomFile(path="Elite.d64", sha1="b" * 40, size=1, format=RomFormat.D64, release_id="rel:elite-eu-1985")
        with self.assertRaises(on.OntologyError):
            cat.add_rom(rf)
        cat.add_release(release())
        cat.add_rom(rf)
        with self.assertRaises(on.OntologyError):
            cat.add_rom(rf)  # same path twice
        self.assertEqual(cat.rom_by_path("Elite.d64").release_id, "rel:elite-eu-1985")

    def test_asset_needs_game_and_known_source(self):
        cat = on.Catalog()
        cat.add_game(game())
        cat.add_release(release())
        with self.assertRaises(on.OntologyError):
            cat.add_asset(asset())  # source not registered
        cat.add_source(source())
        cat.add_asset(asset())
        with self.assertRaises(on.OntologyError):
            cat.add_asset(asset(game_id="game:nope"))
        with self.assertRaises(on.OntologyError):
            cat.add_asset(asset(depicts_release_id="rel:nope"))
        self.assertEqual([a.sha256 for a in cat.assets_of("game:elite")], ["a" * 64])

    def test_duplicate_ids_are_refused(self):
        cat = on.Catalog()
        cat.add_game(game())
        with self.assertRaises(on.OntologyError):
            cat.add_game(game())


class JsonLd(unittest.TestCase):
    def test_round_trip_every_entity(self):
        cat = on.Catalog()
        cat.add_game(game()); cat.add_release(release()); cat.add_source(source()); cat.add_asset(asset())
        for obj in (game(), release(), source(), asset(),
                    on.RomFile(path="Elite.d64", sha1="b" * 40, size=1, format=RomFormat.D64, release_id="rel:elite-eu-1985"),
                    on.Layout(target=ExportTarget.PLAIN_TREE, path_template="{platform}/{kind}/{title}.{ext}",
                              filename_rule="plain", formats=("image/png", "image/jpeg"))):
            d = on.to_jsonld(obj)
            self.assertEqual(d["@type"], type(obj).__name__)
            self.assertEqual(on.from_jsonld(d), obj)

    def test_enums_serialise_as_their_values(self):
        d = on.to_jsonld(asset())
        self.assertEqual(d["kind"], "box-front")
        self.assertEqual(d["licence"], "fair-use-grey")

    def test_unknown_type_is_refused(self):
        with self.assertRaises(on.OntologyError):
            on.from_jsonld({"@type": "Widget"})


if __name__ == "__main__":
    unittest.main()


class RobotsExempt(unittest.TestCase):
    def test_source_robots_exempt_hosts_default_empty_and_round_trip(self):
        s = source()
        self.assertEqual(s.robots_exempt_hosts, ())
        s2 = on.Source(name="wikimedia", hosts=("wikimedia.org", "wikidata.org"), trust=SourceTrust.OFFICIAL,
                       licence_default=LicenceClass.UNKNOWN, honours_robots=True, min_interval_s=1.0,
                       needs_credentials=False, robots_exempt_hosts=("query.wikidata.org",))
        self.assertEqual(on.from_jsonld(on.to_jsonld(s2)), s2)
        self.assertEqual(on.to_jsonld(s2)["robots_exempt_hosts"], ["query.wikidata.org"])
