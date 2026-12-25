"""Bring-your-own credentials, read from ~/.config/c64-boxart/.env (never from the repo).

File format: KEY=VALUE lines, `#` comments. Keys are grouped by prefix: SCREENSCRAPER_* and
THEGAMESDB_*. Values are never logged; describe() names only which keys are present.
"""

from __future__ import annotations

import pathlib

DEFAULT_PATH = pathlib.Path.home() / ".config" / "c64-boxart" / ".env"
PREFIXES = {"SCREENSCRAPER_": "screenscraper", "THEGAMESDB_": "thegamesdb"}


class CredentialsMissing(RuntimeError):
    pass


def load(path: pathlib.Path = DEFAULT_PATH) -> dict[str, dict[str, str]]:
    out: dict[str, dict[str, str]] = {}
    if not pathlib.Path(path).exists():
        return out
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        for prefix, source in PREFIXES.items():
            if key.startswith(prefix) and value:
                out.setdefault(source, {})[key[len(prefix):].lower()] = value
    return out


def describe(creds: dict[str, dict[str, str]]) -> dict[str, list[str]]:
    return {source: sorted(keys) for source, keys in creds.items()}


def require(creds: dict, source: str, needed: tuple[str, ...]) -> dict[str, str]:
    have = creds.get(source, {})
    missing = [k for k in needed if k not in have]
    if missing:
        raise CredentialsMissing(
            f"source {source!r} needs credentials {', '.join(needed)}; missing {', '.join(missing)}. "
            f"Add {', '.join(f'{source.upper()}_{m.upper()}=...' for m in missing)} to ~/.config/c64-boxart/.env")
    return have
