"""LaunchBox / Big Box images. Implements kb/docs/domain/02-launchbox.md.

    <dest>/Images/<Platform>/<Image Type>/<Title><suffix>.<ext>

Documented: images live under Images, organised by platform then image type, and LaunchBox finds them through
expected folders, media types and game titles; `Box - Front` is the help page's own example folder. Derived
(not stated by the sources, so configurable): the platform folder defaults to `Commodore 64`, the filename is
the title made filesystem-safe plus `-01`, and the title comes from a LaunchBox platform XML when given
(`<Game><ApplicationPath>` -> `<Title>`), else from the catalog.
"""

from __future__ import annotations

import pathlib
import xml.etree.ElementTree as ET
from typing import Optional

from adapters.export import common as ex
from core.ontology import Asset, Game, Layout
from core.taxonomy import MIME_EXT, AssetKind, ExportTarget, Platform

PLATFORM_FOLDER = {Platform.C64: "Commodore 64"}
# "Box - Front" is documented; the other folder names are LaunchBox's conventional image types [derived].
IMAGE_TYPE = {
    AssetKind.BOX_FRONT: "Box - Front", AssetKind.BOX_BACK: "Box - Back", AssetKind.BOX_SPINE: "Box - Spine",
    AssetKind.BOX_FULL: "Box - Full", AssetKind.CART_LABEL: "Cart - Front", AssetKind.TAPE_INLAY: "Cart - Front",
    AssetKind.DISK_LABEL: "Disc", AssetKind.SCREENSHOT_GAMEPLAY: "Screenshot - Gameplay",
    AssetKind.SCREENSHOT_TITLE: "Screenshot - Game Title", AssetKind.LOGO: "Clear Logo",
    AssetKind.MARQUEE: "Arcade - Marquee", AssetKind.FANART: "Fanart - Background",
}
LAYOUT = Layout(target=ExportTarget.LAUNCHBOX, path_template="Images/{Platform}/{Image Type}/{Title}{suffix}.{ext}",
                filename_rule="launchbox-title", formats=("image/png", "image/jpeg"), metadata_file="")


def read_platform_titles(path: pathlib.Path) -> dict[str, str]:
    """ROM basename -> Title from a LaunchBox platform XML (Data/Platforms/<Platform>.xml)."""
    root = ET.parse(pathlib.Path(path)).getroot()
    out = {}
    for game in root.findall("Game"):
        app, title = game.findtext("ApplicationPath") or "", game.findtext("Title") or ""
        base = app.replace("\\", "/").rsplit("/", 1)[-1]
        if base and title:
            out[base] = title
    return out


class LaunchBoxExporter:
    layout = LAYOUT

    def __init__(self, store, platform_folder: Optional[str] = None, suffix: str = "-01",
                 platform_xml: Optional[pathlib.Path] = None, platform: Platform = Platform.C64):
        self.store = store
        self.platform_folder = platform_folder or PLATFORM_FOLDER[platform]
        self.suffix = suffix
        self.titles = read_platform_titles(platform_xml) if platform_xml else {}

    def _title(self, game: Game) -> str:
        for rom in self.store.roms_of(game.id):
            t = self.titles.get(rom.path.rsplit("/", 1)[-1])
            if t:
                return t
        return game.title

    def _path(self, asset: Asset, game: Game) -> pathlib.Path:
        return (pathlib.Path("Images") / self.platform_folder / IMAGE_TYPE[asset.kind]
                / f"{ex.safe_filename(self._title(game))}{self.suffix}.{MIME_EXT.get(asset.mime, 'bin')}")

    def plan(self, mode: str = ex.LOCAL, assets=None) -> ex.Plan:
        return ex.plan(self.store, ExportTarget.LAUNCHBOX, mode, self._path, assets)

    def write(self, plan: ex.Plan, dest, overwrite: bool = False) -> list[pathlib.Path]:
        return ex.apply(plan, pathlib.Path(dest), self.store, overwrite=overwrite,
                        notice_dir=str(pathlib.Path("Images") / self.platform_folder))
