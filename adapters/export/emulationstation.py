"""EmulationStation. Implements kb/docs/domain/03-emulationstation-and-retrobat.md.

layout="legacy" (RetroPie, Batocera, RetroBat): the dest is the system's ROM folder.
    <dest>/images/<rom relpath without ext>-image.png     and an <image> per <game> in <dest>/gamelist.xml,
    paths written relative to the system folder as ./..., every other tag and game preserved, names ASCII.
layout="es-de": the dest is the ES-DE media directory (downloaded_media).
    <dest>/c64/covers/<rom relpath without ext>.<ext>      no gamelist; ES-DE matches the ROM filename.
"""

from __future__ import annotations

import pathlib
import xml.etree.ElementTree as ET

from adapters.export import common as ex
from core.match import ascii_fold
from core.ontology import Asset, Game, Layout
from core.taxonomy import MIME_EXT, AssetKind, ExportTarget, Platform

SYSTEM = {Platform.C64: "c64"}
ESDE_FOLDER = {AssetKind.BOX_FRONT: "covers", AssetKind.BOX_BACK: "backcovers", AssetKind.SCREENSHOT_GAMEPLAY: "screenshots",
               AssetKind.SCREENSHOT_TITLE: "titlescreens", AssetKind.MARQUEE: "marquees", AssetKind.FANART: "fanart",
               AssetKind.LOGO: "marquees"}
LEGACY_TAG = {AssetKind.BOX_FRONT: "image", AssetKind.SCREENSHOT_GAMEPLAY: "image", AssetKind.SCREENSHOT_TITLE: "image",
              AssetKind.MARQUEE: "marquee", AssetKind.LOGO: "marquee", AssetKind.FANART: "fanart"}
LAYOUTS = ("legacy", "es-de")
LAYOUT_LEGACY = Layout(target=ExportTarget.EMULATIONSTATION, path_template="images/{rom}-image.png",
                       filename_rule="rom-stem", formats=("image/png", "image/jpeg"), metadata_file="gamelist.xml")
LAYOUT_ESDE = Layout(target=ExportTarget.EMULATIONSTATION, path_template="{system}/{media type}/{rom}.{ext}",
                     filename_rule="rom-stem", formats=("image/png", "image/jpeg"), metadata_file="")


def _stem(relpath: str) -> str:
    return relpath.rsplit(".", 1)[0] if "." in relpath.rsplit("/", 1)[-1] else relpath


class EmulationStationExporter:
    def __init__(self, store, layout: str = "legacy", platform: Platform = Platform.C64):
        if layout not in LAYOUTS:
            raise ex.ExportError(f"unknown EmulationStation layout {layout!r}; expected one of {LAYOUTS}")
        self.store, self.kind_layout, self.system = store, layout, SYSTEM[platform]
        self.layout = LAYOUT_LEGACY if layout == "legacy" else LAYOUT_ESDE

    def _paths(self, asset: Asset, game: Game) -> list[pathlib.Path]:
        out = []
        for rom in self.store.roms_of(game.id):
            stem = _stem(rom.path)
            if self.kind_layout == "legacy":
                if asset.kind in LEGACY_TAG:
                    suffix = "-image" if LEGACY_TAG[asset.kind] == "image" else "-" + LEGACY_TAG[asset.kind]
                    out.append(pathlib.Path("images") / f"{stem}{suffix}.{MIME_EXT.get(asset.mime, 'bin')}")
            elif asset.kind in ESDE_FOLDER:
                out.append(pathlib.Path(self.system) / ESDE_FOLDER[asset.kind] / f"{stem}.{MIME_EXT.get(asset.mime, 'bin')}")
        return out

    def plan(self, mode: str = ex.LOCAL, assets=None) -> ex.Plan:
        return ex.plan(self.store, ExportTarget.EMULATIONSTATION, mode, self._paths, assets)

    def write(self, plan: ex.Plan, dest, overwrite: bool = False) -> list[pathlib.Path]:
        dest = pathlib.Path(dest)
        if self.kind_layout == "es-de":
            return ex.apply(plan, dest, self.store, overwrite=overwrite, notice_dir=self.system)
        written = ex.apply(plan, dest, self.store, overwrite=overwrite)
        written.append(self._merge_gamelist(plan, dest))
        return written

    # -- gamelist.xml merge: set <image> per <path>, keep everything else ---------------------------------
    def _merge_gamelist(self, plan: ex.Plan, dest: pathlib.Path) -> pathlib.Path:
        path = dest / "gamelist.xml"
        if path.exists():
            tree = ET.parse(path)
            root = tree.getroot()
            if root.tag != "gameList":
                raise ex.ExportError(f"{path} root is <{root.tag}>, expected <gameList>")
        else:
            root = ET.Element("gameList")
            tree = ET.ElementTree(root)
        by_path = {g.findtext("path"): g for g in root.findall("game")}
        wanted = {}  # rom path -> (game, {tag: image relpath})
        for it in plan.items:
            tag = LEGACY_TAG.get(it.asset.kind, "image")
            for rom in self.store.roms_of(it.game.id):
                if _stem(rom.path) in str(it.relpath).replace("\\", "/"):
                    wanted.setdefault(rom.path, (it.game, {}))[1][tag] = "./" + str(it.relpath).replace("\\", "/")
        for rom_path, (game, tags) in sorted(wanted.items()):
            key = "./" + rom_path
            node = by_path.get(key)
            if node is None:
                node = ET.SubElement(root, "game")
                ET.SubElement(node, "path").text = key
                ET.SubElement(node, "name").text = ascii_fold(game.title)
                by_path[key] = node
            for tag, value in tags.items():
                el = node.find(tag)
                if el is None:
                    el = ET.SubElement(node, tag)
                el.text = value
        ET.indent(root, space="  ")
        tree.write(path, encoding="utf-8", xml_declaration=True)
        return path
