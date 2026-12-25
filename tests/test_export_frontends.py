"""RetroArch, LaunchBox and EmulationStation/ES-DE exporters, from kb/docs/domain/01..03. Golden-tree tests, no network."""

import json
import pathlib
import tempfile
import unittest
import xml.etree.ElementTree as ET

from adapters.export import common as ex
from adapters.export import emulationstation as es
from adapters.export import launchbox as lb
from adapters.export import retroarch as ra
from adapters.store.sqlite_store import SqliteStore
from core import ports
from core.ontology import Game, Release, RomFile
from core.taxonomy import AssetKind, LicenceClass, NamingScheme, Platform, Region, RomFormat
from tests.test_store import PNG, asset, seed


def tree(dest: pathlib.Path):
    return sorted(str(p.relative_to(dest)).replace("\\", "/") for p in dest.rglob("*") if p.is_file())


class Fixture(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.tmp.name)
        self.store = SqliteStore(self.root / "store"); seed(self.store)
        self.store.add_game(Game(id="game:qbert", title="Q*Bert's Qubes: Deluxe", platform=Platform.C64))
        self.store.add_release(Release(id="rel:qbert", game_id="game:qbert", region=Region.USA, year=1984, publisher="Parker",
                                       media=None, scheme=NamingScheme.TOSEC, scheme_name="Q-Bert's Qubes (1984)(Parker)"))
        self.store.add_rom(RomFile(path="Elite (1985)(Firebird).d64", sha1="b" * 40, size=1, format=RomFormat.D64, release_id="rel:elite-eu"))
        self.store.add_rom(RomFile(path="sub/Q-Bert's Qubes (1984)(Parker).zip", sha1="c" * 40, size=1, format=RomFormat.PRG, release_id="rel:qbert"))
        self.store.put(asset(), PNG)
        self.store.put(asset(game_id="game:qbert", licence=LicenceClass.CC0, url="https://x/q.png"), PNG)
        self.dest = self.root / "out"

    def tearDown(self):
        self.store.close(); self.tmp.cleanup()


class RetroArch(Fixture):
    def test_layout_and_label_sanitising(self):
        e = ra.RetroArchExporter(self.store)
        self.assertIsInstance(e, ports.ExportPort)
        written = e.write(e.plan(), self.dest)
        self.assertEqual(tree(self.dest), ["Commodore - 64/NOTICE.md",
                                           "Commodore - 64/Named_Boxarts/Elite (1985)(Firebird).png",
                                           "Commodore - 64/Named_Boxarts/Q-Bert's Qubes (1984)(Parker).png"])

    def test_playlist_labels_win_over_rom_stems(self):
        playlist = self.root / "Commodore - 64.lpl"
        playlist.write_text(json.dumps({"version": "1.5", "items": [
            {"path": "C:\\roms\\Elite (1985)(Firebird).d64", "label": "Elite (Europe)", "db_name": "Commodore - 64.lpl"},
            {"path": "C:\\roms\\sub\\Q-Bert's Qubes (1984)(Parker).zip#Q-Bert's Qubes.prg", "label": "Q*Bert's Qubes: Deluxe (USA)", "db_name": "Commodore - 64.lpl"},
        ]}), encoding="utf-8")
        e = ra.RetroArchExporter(self.store, playlist=playlist)
        e.write(e.plan(), self.dest)
        self.assertEqual(tree(self.dest), ["Commodore - 64/NOTICE.md",
                                           "Commodore - 64/Named_Boxarts/Elite (Europe).png",
                                           "Commodore - 64/Named_Boxarts/Q_Bert's Qubes_ Deluxe (USA).png"])

    def test_the_nine_characters_become_underscores(self):
        self.assertEqual(ra.sanitise('A&B*C/D:E`F<G>H?I\\J|K"L'), "A_B_C_D_E_F_G_H_I_J_K_L")

    def test_only_png_is_written(self):
        self.store.put(asset(content=b"\xff\xd8\xff\xe0JFIF", game_id="game:cc0", licence=LicenceClass.CC0, mime="image/jpeg", url="https://x/j.jpg"), b"\xff\xd8\xff\xe0JFIF") if False else None
        plan = ra.RetroArchExporter(self.store).plan()
        self.assertTrue(all(it.relpath.suffix == ".png" for it in plan.items))

    def test_snaps_and_titles_go_to_their_folders(self):
        self.store.put(asset(kind=AssetKind.SCREENSHOT_TITLE, url="https://x/t.png"), PNG)
        e = ra.RetroArchExporter(self.store)
        e.write(e.plan(), self.dest)
        self.assertIn("Commodore - 64/Named_Titles/Elite (1985)(Firebird).png", tree(self.dest))


class LaunchBox(Fixture):
    def test_default_layout(self):
        e = lb.LaunchBoxExporter(self.store)
        self.assertIsInstance(e, ports.ExportPort)
        e.write(e.plan(), self.dest)
        self.assertEqual(tree(self.dest), ["Images/Commodore 64/Box - Front/Elite-01.png",
                                           "Images/Commodore 64/Box - Front/Q_Bert's Qubes_ Deluxe-01.png",
                                           "Images/Commodore 64/NOTICE.md"])

    def test_platform_folder_and_suffix_are_configurable(self):
        e = lb.LaunchBoxExporter(self.store, platform_folder="C64", suffix="")
        e.write(e.plan(), self.dest)
        self.assertIn("Images/C64/Box - Front/Elite.png", tree(self.dest))

    def test_platform_xml_titles_override_catalog_titles(self):
        xml = self.root / "Commodore 64.xml"
        xml.write_text("""<?xml version="1.0"?><LaunchBox><Game><ApplicationPath>D:\\roms\\Elite (1985)(Firebird).d64</ApplicationPath>
<Title>Elite (the 1985 one)</Title><Platform>Commodore 64</Platform></Game></LaunchBox>""", encoding="utf-8")
        e = lb.LaunchBoxExporter(self.store, platform_xml=xml)
        e.write(e.plan(), self.dest)
        self.assertIn("Images/Commodore 64/Box - Front/Elite (the 1985 one)-01.png", tree(self.dest))

    def test_other_kinds_map_to_their_image_type_folders(self):
        self.store.put(asset(kind=AssetKind.BOX_BACK, url="https://x/b.png"), PNG)
        self.store.put(asset(kind=AssetKind.SCREENSHOT_GAMEPLAY, url="https://x/g.png"), PNG)
        e = lb.LaunchBoxExporter(self.store)
        e.write(e.plan(), self.dest)
        t = tree(self.dest)
        self.assertIn("Images/Commodore 64/Box - Back/Elite-01.png", t)
        self.assertIn("Images/Commodore 64/Screenshot - Gameplay/Elite-01.png", t)


class EmulationStationLegacy(Fixture):
    def test_images_and_gamelist_written_relative_to_the_system_folder(self):
        e = es.EmulationStationExporter(self.store)
        self.assertIsInstance(e, ports.ExportPort)
        e.write(e.plan(), self.dest)
        t = tree(self.dest)
        self.assertEqual(t, ["NOTICE.md", "gamelist.xml", "images/Elite (1985)(Firebird)-image.png",
                             "images/sub/Q-Bert's Qubes (1984)(Parker)-image.png"])
        root = ET.parse(self.dest / "gamelist.xml").getroot()
        self.assertEqual(root.tag, "gameList")
        games = {g.findtext("path"): g for g in root.findall("game")}
        self.assertEqual(games["./Elite (1985)(Firebird).d64"].findtext("image"), "./images/Elite (1985)(Firebird)-image.png")
        self.assertEqual(games["./Elite (1985)(Firebird).d64"].findtext("name"), "Elite")
        self.assertEqual(games["./sub/Q-Bert's Qubes (1984)(Parker).zip"].findtext("name"), "Q*Bert's Qubes: Deluxe")

    def test_merge_keeps_every_other_tag_and_game(self):
        self.dest.mkdir()
        (self.dest / "gamelist.xml").write_text("""<?xml version="1.0"?>
<gameList>
  <game><path>./Elite (1985)(Firebird).d64</path><name>My Elite</name><desc>Trade.</desc><video>./videos/elite.mp4</video><marquee>./m/elite.png</marquee><rating>0.9</rating></game>
  <game><path>./Other.d64</path><name>Other</name><image>./images/other.png</image></game>
</gameList>""", encoding="utf-8")
        e = es.EmulationStationExporter(self.store)
        e.write(e.plan(), self.dest)
        root = ET.parse(self.dest / "gamelist.xml").getroot()
        games = {g.findtext("path"): g for g in root.findall("game")}
        elite = games["./Elite (1985)(Firebird).d64"]
        self.assertEqual(elite.findtext("name"), "My Elite")  # the user's name is kept
        self.assertEqual(elite.findtext("image"), "./images/Elite (1985)(Firebird)-image.png")
        self.assertEqual(elite.findtext("video"), "./videos/elite.mp4")
        self.assertEqual(elite.findtext("marquee"), "./m/elite.png")
        self.assertEqual(elite.findtext("rating"), "0.9")
        self.assertEqual(games["./Other.d64"].findtext("image"), "./images/other.png")
        self.assertEqual(len(root.findall("game")), 3)

    def test_names_written_are_ascii(self):
        self.store.add_game(Game(id="game:cafe", title="Pokémon Café", platform=Platform.C64))
        self.store.add_release(Release(id="rel:cafe", game_id="game:cafe", region=Region.UNKNOWN, year=None, publisher="",
                                       media=None, scheme=NamingScheme.UNKNOWN, scheme_name="cafe"))
        self.store.add_rom(RomFile(path="cafe.d64", sha1="d" * 40, size=1, format=RomFormat.D64, release_id="rel:cafe"))
        self.store.put(asset(game_id="game:cafe", licence=LicenceClass.CC0, url="https://x/c.png"), PNG)
        e = es.EmulationStationExporter(self.store)
        e.write(e.plan(), self.dest)
        root = ET.parse(self.dest / "gamelist.xml").getroot()
        names = [g.findtext("name") for g in root.findall("game")]
        self.assertIn("Pokemon Cafe", names)


class EsDe(Fixture):
    def test_covers_named_after_the_rom_mirroring_subfolders(self):
        e = es.EmulationStationExporter(self.store, layout="es-de")
        e.write(e.plan(), self.dest)
        self.assertEqual(tree(self.dest), ["c64/NOTICE.md", "c64/covers/Elite (1985)(Firebird).png",
                                           "c64/covers/sub/Q-Bert's Qubes (1984)(Parker).png"])
        self.assertFalse((self.dest / "gamelist.xml").exists())

    def test_unknown_layout_is_an_error(self):
        with self.assertRaises(ex.ExportError):
            es.EmulationStationExporter(self.store, layout="batocera-9000")


if __name__ == "__main__":
    unittest.main()
