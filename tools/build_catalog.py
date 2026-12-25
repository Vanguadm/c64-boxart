"""Build data/catalog-c64.json from Wikidata (CC0) so `identify` can run offline.

    C:/Users/james/AI/Python312/python.exe -m tools.build_catalog [--out data/catalog-c64.json]

One SPARQL GET through the policy-gated Fetcher (polite User-Agent, terms-governed endpoint).
"""

from __future__ import annotations

import argparse
import datetime
import pathlib
import sys
from typing import Optional

from adapters.catalog import snapshot
from adapters.sources.fetcher import Fetcher
from adapters.sources.wikidata_commons import WikidataCatalog
from core.taxonomy import Platform

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "data" / "catalog-c64.json"


def build(out: pathlib.Path, fetcher: Fetcher, today: Optional[str] = None) -> int:
    entries = list(WikidataCatalog(fetcher).entries(Platform.C64))
    snapshot.write(out, entries, source="wikidata", retrieved_at=today or datetime.date.today().isoformat(), licence="CC0")
    return len(entries)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--out", default=str(DEFAULT_OUT))
    a = p.parse_args(argv)
    n = build(pathlib.Path(a.out), Fetcher())
    print(f"wrote {n} entries to {a.out}")
    return 0 if n else 1


if __name__ == "__main__":
    sys.exit(main())
