"""RetroArch thumbnails. Implements kb/docs/domain/01-retroarch-and-libretro-thumbnails.md.

    <dest>/<Playlist Name>/Named_Boxarts|Named_Snaps|Named_Titles/<Game Name>.png

The Game Name is the playlist label when a JSON playlist (.lpl) is given, matched to our ROMs by the content
file's basename (archive paths are `archive.zip#file.ext`); without a playlist the ROM file stem is used, which
RetroArch 1.17+ accepts as its first flexible match. The characters & * / : ` < > ? \\ | " become `_`. PNG only.
The playlist folder defaults to the libretro database name for the platform, `Commodore - 64`.
"""

from __future__ import annotations

import json
import pathlib
from typing import Optional

from adapters.export import common as ex
from core.ontology import Asset, Game, Layout
from core.taxonomy import AssetKind, ExportTarget, Platform

PLAYLIST_NAME = {Platform.C64: "Commodore - 64"}
FOLDER = {AssetKind.BOX_FRONT: "Named_Boxarts", AssetKind.SCREENSHOT_GAMEPLAY: "Named_Snaps",
          AssetKind.SCREENSHOT_TITLE: "Named_Titles"}
INVALID = '&*/:`<>?\\|"'
LAYOUT = Layout(target=ExportTarget.RETROARCH, path_template="{playlist}/{Named_Type}/{label}.png",
                filename_rule="retroarch-label", formats=("image/png",), metadata_file="")


def sanitise(label: str) -> str:
    return "".join("_" if c in INVALID else c for c in label)


def read_playlist_labels(path: pathlib.Path) -> dict[str, str]:
    """ROM basename -> label from a JSON playlist. `archive.zip#file.ext` keys on the archive's basename."""
    data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    out = {}
    for item in data.get("items", []):
        content = str(item.get("path", "")).split("#", 1)[0]
        base = content.replace("\\", "/").rsplit("/", 1)[-1]
        if base and item.get("label"):
            out[base] = item["label"]
    return out


class RetroArchExporter:
    layout = LAYOUT

    def __init__(self, store, playlist: Optional[pathlib.Path] = None, playlist_name: Optional[str] = None,
                 platform: Platform = Platform.C64):
        self.store = store
        self.playlist_name = playlist_name or PLAYLIST_NAME[platform]
        self.labels = read_playlist_labels(playlist) if playlist else {}

    def _paths(self, asset: Asset, game: Game) -> list[pathlib.Path]:
        if asset.mime != "image/png" or asset.kind not in FOLDER:
            return []
        out = []
        for rom in self.store.roms_of(game.id):
            base = rom.path.rsplit("/", 1)[-1]
            label = self.labels.get(base) or base.rsplit(".", 1)[0]
            out.append(pathlib.Path(self.playlist_name) / FOLDER[asset.kind] / f"{sanitise(label)}.png")
        return out

    def plan(self, mode: str = ex.LOCAL, assets=None) -> ex.Plan:
        p = ex.plan(self.store, ExportTarget.RETROARCH, mode, self._paths, assets)
        return p

    def write(self, plan: ex.Plan, dest, overwrite: bool = False) -> list[pathlib.Path]:
        return ex.apply(plan, pathlib.Path(dest), self.store, overwrite=overwrite, notice_dir=self.playlist_name)
