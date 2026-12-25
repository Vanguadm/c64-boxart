"""Gate: the asset store's sqlite db, MANIFEST.jsonl and objects/ must agree.

    python -m tools.check_corpus [--store PATH]      # default ./store

Exit 0 when consistent (prints the counts), 1 on any drift (one FAIL line per problem on stderr).
A missing store is a failure: an absent corpus is not a consistent one.
"""

from __future__ import annotations

import argparse
import pathlib
import sys

from adapters.store.sqlite_store import SqliteStore

ROOT = pathlib.Path(__file__).resolve().parent.parent


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--store", default=str(ROOT / "store"))
    a = p.parse_args(argv)
    root = pathlib.Path(a.store)
    if not (root / "store.sqlite").exists():
        print(f"FAIL no store at {root}", file=sys.stderr)
        return 1
    store = SqliteStore(root)
    try:
        problems = store.check()
        n_assets = len(list(store.assets()))
        n_games = len(store.games())
        n_pending = len(store.pending())
    finally:
        store.close()
    print(f"{n_assets} assets, {n_games} games, {n_pending} pending matches at {root}")
    for pr in problems:
        print(f"FAIL {pr}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
