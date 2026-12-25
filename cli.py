"""c64-boxart command line. Dry-run by default; the literal `live` argument performs network fetches or writes.

    python cli.py scan <roms>
    python cli.py identify <roms> [--store store] [--catalog data/catalog-c64.json] [--libretro-listing FILE] [--accept pending.json]
    python cli.py acquire [--store store] [--source libretro|commons]... [live]
    python cli.py pending [--store store]
    python cli.py check [--store store]
    python cli.py export ...        (lands after the Domain notebook's frontend pages are distilled into kb/docs/)
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import app
from adapters.catalog.snapshot import LibretroNamesCatalog, SnapshotCatalog
from adapters.sources import credentials
from adapters.sources.fetcher import Fetcher
from adapters.sources.libretro_thumbnails import LibretroThumbnails
from adapters.sources.wikidata_commons import CommonsImages
from adapters.store.sqlite_store import SqliteStore

ROOT = pathlib.Path(__file__).resolve().parent
DEFAULT_STORE = ROOT / "store"
DEFAULT_CATALOG = ROOT / "data" / "catalog-c64.json"


def _sources(names, fetcher, offline_listing):
    out = []
    for n in names:
        if n == "libretro":
            out.append(LibretroThumbnails(fetcher, offline_listing=offline_listing))
        elif n == "commons":
            out.append(CommonsImages(fetcher))
        else:
            sys.exit(f"unknown source {n!r} (screenscraper and thegamesdb land after kb/docs/ carries their API pages)")
    return out


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan"); s.add_argument("roms")
    i = sub.add_parser("identify"); i.add_argument("roms"); i.add_argument("--store", default=str(DEFAULT_STORE))
    i.add_argument("--catalog", default=str(DEFAULT_CATALOG)); i.add_argument("--libretro-listing")
    i.add_argument("--accept", help="JSON file {rom filename: catalog title} of human-accepted matches")
    a = sub.add_parser("acquire"); a.add_argument("--store", default=str(DEFAULT_STORE))
    a.add_argument("--source", action="append", default=[], choices=["libretro", "commons"])
    a.add_argument("--libretro-listing"); a.add_argument("mode", nargs="?", choices=["live"])
    pe = sub.add_parser("pending"); pe.add_argument("--store", default=str(DEFAULT_STORE))
    c = sub.add_parser("check"); c.add_argument("--store", default=str(DEFAULT_STORE))
    e = sub.add_parser("export"); e.add_argument("--target", required=True, choices=["plain", "retroarch", "launchbox", "emulationstation"])
    e.add_argument("--store", default=str(DEFAULT_STORE)); e.add_argument("--dest", required=True)
    e.add_argument("--pack", action="store_true", help="shareable pack: only redistributable licences (plain target only)")
    e.add_argument("--overwrite", action="store_true"); e.add_argument("mode", nargs="?", choices=["live"])
    e.add_argument("--playlist", help="retroarch: JSON .lpl whose labels name the thumbnails")
    e.add_argument("--playlist-name", help="retroarch: thumbnails subfolder (default: Commodore - 64)")
    e.add_argument("--platform-folder", help="launchbox: Images/<folder> (default: Commodore 64)")
    e.add_argument("--suffix", default="-01", help="launchbox: filename suffix (default -01)")
    e.add_argument("--platform-xml", help="launchbox: Data/Platforms/<Platform>.xml to take titles from")
    e.add_argument("--layout", default="legacy", choices=["legacy", "es-de"], help="emulationstation: gamelist.xml (legacy) or ES-DE media tree")
    args = p.parse_args(argv)

    if args.cmd == "scan":
        for row in app.run_scan(pathlib.Path(args.roms)):
            print(f"{row['scheme']:<8} {row['format']:<4} {row['title']}  ({row['year'] or '----'}) {row['publisher']}  {row['path']}")
        return 0
    if args.cmd == "identify":
        store = SqliteStore(pathlib.Path(args.store))
        catalogs = []
        if pathlib.Path(args.catalog).exists():
            catalogs.append(SnapshotCatalog(pathlib.Path(args.catalog)))
        else:
            print(f"note: no catalog snapshot at {args.catalog}; run tools/build_catalog.py for Wikidata titles", file=sys.stderr)
        if args.libretro_listing:
            catalogs.append(LibretroNamesCatalog(pathlib.Path(args.libretro_listing)))
        if not catalogs:
            print("FAIL no catalog to identify against", file=sys.stderr)
            return 1
        accepted = json.loads(pathlib.Path(args.accept).read_text(encoding="utf-8")) if args.accept else None
        try:
            summary = app.run_identify(pathlib.Path(args.roms), catalogs, store, accepted)
        finally:
            store.close()
        print(json.dumps(summary))
        return 0
    if args.cmd == "acquire":
        live = args.mode == "live"
        store = SqliteStore(pathlib.Path(args.store))
        creds = credentials.load()
        fetcher = Fetcher(credentials=creds)
        listing = pathlib.Path(args.libretro_listing) if args.libretro_listing else None
        try:
            rows = app.run_acquire(store, _sources(args.source or ["libretro"], fetcher, listing), live=live)
        finally:
            store.close()
        for r in rows:
            print(f"{'GOT ' if live else 'PLAN'} {r['title']:<40} {r['source']:<20} {r.get('licence', '')} {r['url']}")
        if not live:
            print(f"dry run: {len(rows)} fetch(es) planned; add `live` to perform them")
        return 0
    if args.cmd == "pending":
        store = SqliteStore(pathlib.Path(args.store))
        try:
            for row in store.pending():
                print(f"{row['reason']:<10} {row['rom']}  top: {row['top']}")
        finally:
            store.close()
        return 0
    if args.cmd == "check":
        from tools.check_corpus import main as check_main
        return check_main(["--store", args.store])
    if args.cmd == "export":
        from adapters.export import common as ex
        if args.pack and args.target != "plain":
            print("--pack is only for the plain tree: frontends are local use (invariant 6)", file=sys.stderr)
            return 2
        store = SqliteStore(pathlib.Path(args.store))
        try:
            if args.target == "plain":
                from adapters.export.plain_tree import PlainTreeExporter
                exporter = PlainTreeExporter(store)
            elif args.target == "retroarch":
                from adapters.export.retroarch import RetroArchExporter
                exporter = RetroArchExporter(store, playlist=pathlib.Path(args.playlist) if args.playlist else None,
                                             playlist_name=args.playlist_name)
            elif args.target == "launchbox":
                from adapters.export.launchbox import LaunchBoxExporter
                exporter = LaunchBoxExporter(store, platform_folder=args.platform_folder, suffix=args.suffix,
                                             platform_xml=pathlib.Path(args.platform_xml) if args.platform_xml else None)
            else:
                from adapters.export.emulationstation import EmulationStationExporter
                exporter = EmulationStationExporter(store, layout=args.layout)
            plan = exporter.plan(mode=ex.PACK if args.pack else ex.LOCAL)
            dest = pathlib.Path(args.dest)
            if args.mode != "live":
                print("\n".join(ex.describe(plan, dest)))
                print("dry run: add `live` to write")
                return 0
            written = exporter.write(plan, dest, overwrite=args.overwrite)
        finally:
            store.close()
        for p in written:
            print(f"WROTE {p}")
        print(f"{len(written)} file(s) written to {dest}; {len(plan.refused)} refused (see NOTICE.md)")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
