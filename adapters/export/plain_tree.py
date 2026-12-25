"""Plain tree: <platform>/<asset-kind>/<Title>.<ext> + NOTICE.md. Our own layout, so it needs no frontend docs.
`mode=PACK` keeps only redistributable licences (the only export meant to leave the user's machine)."""

from __future__ import annotations

import pathlib

from adapters.export import common as ex
from core.ontology import Asset, Game, Layout
from core.taxonomy import MIME_EXT, ExportTarget

LAYOUT = Layout(target=ExportTarget.PLAIN_TREE, path_template="{platform}/{kind}/{title}.{ext}",
                filename_rule="safe-title", formats=("image/png", "image/jpeg"), metadata_file="NOTICE.md")


def layout(asset: Asset, game: Game) -> pathlib.Path:
    return pathlib.Path(game.platform.value) / asset.kind.value / f"{ex.safe_filename(game.title)}.{MIME_EXT.get(asset.mime, "bin")}"


class PlainTreeExporter:
    layout = LAYOUT

    def __init__(self, store):
        self.store = store

    def plan(self, mode: str = ex.LOCAL, assets=None) -> ex.Plan:
        return ex.plan(self.store, ExportTarget.PLAIN_TREE, mode, layout, assets)

    def write(self, plan: ex.Plan, dest, overwrite: bool = False) -> list[pathlib.Path]:
        return ex.apply(plan, pathlib.Path(dest), self.store, overwrite=overwrite)
