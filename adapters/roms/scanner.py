"""Walk a ROM folder: every file whose extension is a RomFormat, hashed; zips opened to find the ROM inside."""

from __future__ import annotations

import hashlib
import pathlib
import zipfile
from dataclasses import dataclass
from typing import Optional

from core.taxonomy import RomFormat, VocabularyError, parse

ROM_EXTENSIONS = {f.value for f in RomFormat}


class ScanError(RuntimeError):
    pass


@dataclass(frozen=True)
class ScannedRom:
    path: pathlib.Path
    relpath: str
    sha1: str
    size: int
    format: RomFormat
    inner_name: Optional[str] = None
    inner_format: Optional[RomFormat] = None
    inner_sha1: Optional[str] = None


def _sha1(b: bytes) -> str:
    return hashlib.sha1(b).hexdigest()


def _inner_rom(z: zipfile.ZipFile):
    for info in sorted(z.infolist(), key=lambda i: i.filename.lower()):
        ext = info.filename.rsplit(".", 1)[-1].lower() if "." in info.filename else ""
        if ext in ROM_EXTENSIONS and ext != "zip":
            return info
    return None


def scan(root: pathlib.Path, report: bool = False):
    root = pathlib.Path(root)
    if not root.is_dir():
        raise ScanError(f"not a folder: {root}")
    roms, skipped = [], []
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        ext = p.suffix.lower().lstrip(".")
        if ext not in ROM_EXTENSIONS:
            continue
        data = p.read_bytes()
        fmt = parse(RomFormat, ext)
        rel = str(p.relative_to(root)).replace("\\", "/")
        if fmt is RomFormat.ZIP:
            try:
                with zipfile.ZipFile(p) as z:
                    info = _inner_rom(z)
                    if info is None:
                        skipped.append((p, "zip holds no ROM file"))
                        continue
                    inner = z.read(info)
                    roms.append(ScannedRom(p, rel, _sha1(data), len(data), fmt, info.filename,
                                           parse(RomFormat, info.filename.rsplit(".", 1)[-1]), _sha1(inner)))
            except (zipfile.BadZipFile, VocabularyError) as exc:
                skipped.append((p, f"unreadable zip: {exc}"))
            continue
        roms.append(ScannedRom(p, rel, _sha1(data), len(data), fmt))
    roms.sort(key=lambda r: r.relpath)
    return (roms, skipped) if report else roms
