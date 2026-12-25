"""Application services behind the CLI. Wire ports in; no argument parsing, no defaults, no network of its own.

    run_scan(roms)                                   -> rows describing each ROM file
    run_identify(roms, catalogs, store, accepted)    -> Game/Release/RomFile rows in the store + pending matches
    run_acquire(store, sources, live, today, image)  -> plan (dry run) or stored assets (live)
"""

from __future__ import annotations

import datetime
import hashlib
import pathlib
from typing import Iterable, Mapping, Optional

from adapters.catalog.snapshot import titles_index
from adapters.image import get_image_port
from adapters.roms import scanner
from core import identify as idf
from core import match, naming
from core.ontology import Asset, RomFile
from core.ports import CatalogPort, SourcePort
from core.taxonomy import AssetKind, LicenceClass, Platform


def run_scan(roms: pathlib.Path) -> list[dict]:
    rows = []
    for r in scanner.scan(roms):
        parsed = naming.parse(r.inner_name or r.path.name)
        rows.append({"path": r.relpath, "format": r.format.value, "inner_format": r.inner_format.value if r.inner_format else None,
                     "sha1": r.sha1, "size": r.size, "scheme": parsed.scheme.value, "title": parsed.title,
                     "year": parsed.year, "publisher": parsed.publisher, "region": parsed.region.value})
    return rows


def _load_catalog(catalogs: Iterable[CatalogPort], platform: Platform):
    entries, index = [], {}
    for cat in catalogs:
        for e in cat.entries(platform):
            if e.game.title not in index:  # first catalog wins a title; later ones fill gaps
                index[e.game.title] = (e.game.id, e.release.id)
                entries.append(e)
    return entries, index


def run_identify(roms: pathlib.Path, catalogs: Iterable[CatalogPort], store, accepted: Optional[Mapping[str, str]] = None,
                 platform: Platform = Platform.C64) -> dict:
    entries, index = _load_catalog(catalogs, platform)
    by_id = {e.game.id: e for e in entries}
    summary = {"roms": 0, "identified": 0, "pending": 0}
    for r in scanner.scan(roms):
        summary["roms"] += 1
        parsed = naming.parse(r.inner_name or r.path.name)
        parsed = naming.ParsedName(**{**parsed.__dict__, "original": r.path.name})  # pending/accepted key on the file on disk
        result = idf.identify(parsed, index, accepted)
        if isinstance(result, idf.Pending):
            store.put_pending(result.rom, result.top, result.reason)
            summary["pending"] += 1
            continue
        e = by_id[result.game_id]
        store.add_game(e.game)
        store.add_release(e.release)
        store.add_rom(RomFile(path=r.relpath, sha1=r.inner_sha1 or r.sha1, size=r.size, format=r.inner_format or r.format,
                              release_id=e.release.id))
        summary["identified"] += 1
    return summary


def run_acquire(store, sources: Iterable[SourcePort], live: bool, today: Optional[str] = None, image=None,
                platform: Platform = Platform.C64, kind: AssetKind = AssetKind.BOX_FRONT) -> list[dict]:
    today = today or datetime.date.today().isoformat()
    image = image or get_image_port()
    wanted = [g for g in store.games() if not any(a.kind is kind for a in store.assets_of(g.id))]
    out = []
    if not wanted:
        return out
    for source in sources:
        store.add_source(source.source)
        candidates = list(source.candidates(platform))
        by_title = {}
        for c in candidates:
            by_title.setdefault(c.title, c)
        still = []
        for g in wanted:
            r = match.best(g.title, by_title.keys())
            if r.kind != match.MATCH or r.candidate is None:
                still.append(g)
                continue
            c = by_title[r.candidate]
            row = {"title": g.title, "game_id": g.id, "source": source.source.name, "url": c.url, "score": r.score}
            if live:
                fetched = source.fetch(c)
                info = image.inspect(fetched.content)
                asset = Asset(sha256=hashlib.sha256(fetched.content).hexdigest(), kind=c.kind or kind, game_id=g.id,
                              depicts_release_id=None, source_name=source.source.name, url=fetched.url, retrieved_at=today,
                              licence=fetched.licence or source.source.licence_default, attribution=fetched.attribution,
                              width=info.width, height=info.height, mime=info.mime)
                store.put(asset, fetched.content)
                row["sha256"] = asset.sha256
                row["licence"] = asset.licence.value
            out.append(row)
        wanted = still
        if not wanted:
            break
    return out
