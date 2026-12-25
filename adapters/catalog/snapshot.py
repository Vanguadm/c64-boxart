"""Catalog snapshots as CatalogPorts.

SnapshotCatalog reads data/catalog-c64.json, written by tools/build_catalog.py from Wikidata (CC0) so
`identify --offline` has titles to match against. LibretroNamesCatalog turns a saved libretro-thumbnails
Named_Boxarts subtree (GitHub git-trees JSON, bare filenames) into entries too, so every No-Intro name is matchable.
"""

from __future__ import annotations

import json
import pathlib
from typing import Iterable

from core import naming
from core.ontology import Game, Release, from_jsonld, to_jsonld
from core.ports import CatalogEntry
from core.taxonomy import Platform, Region
from core.treelisting import png_blobs



class SnapshotError(RuntimeError):
    pass


def write(path: pathlib.Path, entries: Iterable[CatalogEntry], source: str, retrieved_at: str, licence: str) -> None:
    rows = [{"game": to_jsonld(e.game), "release": to_jsonld(e.release)} for e in entries]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"source": source, "retrieved_at": retrieved_at, "licence": licence, "entries": rows},
                               ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def titles_index(entries: Iterable[CatalogEntry]) -> dict[str, tuple[str, str]]:
    return {e.game.title: (e.game.id, e.release.id) for e in entries}


class SnapshotCatalog:
    def __init__(self, path: pathlib.Path):
        self.path = pathlib.Path(path)

    def entries(self, platform: Platform) -> Iterable[CatalogEntry]:
        if not self.path.exists():
            raise SnapshotError(f"no catalog snapshot at {self.path}; run tools/build_catalog.py to create it")
        data = json.loads(self.path.read_text(encoding="utf-8"))
        for row in data["entries"]:
            game = from_jsonld(row["game"])
            if game.platform is platform:
                yield CatalogEntry(game=game, release=from_jsonld(row["release"]))


class LibretroNamesCatalog:
    """The libretro-thumbnails tree (git-trees JSON) as a catalog of No-Intro names."""

    def __init__(self, listing: pathlib.Path):
        self.listing = pathlib.Path(listing)

    def entries(self, platform: Platform) -> Iterable[CatalogEntry]:
        tree = json.loads(self.listing.read_text(encoding="utf-8"))
        for entry in png_blobs(tree):  # a saved Named_Boxarts subtree: bare filenames
            name = entry["path"]
            parsed = naming.parse(name[:-4] + ".crt")
            gid = "lr:" + name[:-4]
            game = Game(id=gid, title=parsed.title, platform=platform)
            yield CatalogEntry(game=game, release=Release(
                id=gid, game_id=gid, region=parsed.region if parsed.regions else Region.UNKNOWN, year=None,
                publisher="", media=None, scheme=parsed.scheme, scheme_name=name[:-4]))
