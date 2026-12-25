"""Entities and relations for c64-boxart. Pure data: no I/O, no network.

    Game -has-> Release -has-> RomFile
    Release -depictedBy-> Asset -from-> Source
    Frontend -expects-> Layout

An Asset always belongs to a Game and may say which Release its picture shows
(`depicts_release_id`), so a Europe ROM can carry a USA box with the fact recorded, never hidden.
`Catalog` is the in-memory graph with referential integrity; `to_jsonld` / `from_jsonld` move
entities to and from plain dicts with an `@type`, which the sqlite store and the manifest use.
"""

from __future__ import annotations

import dataclasses
import enum
import re
from dataclasses import dataclass, field
from typing import Any, Optional

from core.taxonomy import (AssetKind, ExportTarget, LicenceClass, NamingScheme, Platform, Region,
                           RomFormat, SourceTrust)


class OntologyError(ValueError):
    pass


@dataclass(frozen=True)
class Game:
    id: str
    title: str
    platform: Platform


@dataclass(frozen=True)
class Release:
    id: str
    game_id: str
    region: Region
    year: Optional[int]
    publisher: str
    media: Optional[RomFormat]
    scheme: NamingScheme
    scheme_name: str


@dataclass(frozen=True)
class RomFile:
    path: str
    sha1: str
    size: int
    format: RomFormat
    release_id: str


@dataclass(frozen=True)
class Source:
    name: str
    hosts: tuple[str, ...]
    trust: SourceTrust
    licence_default: LicenceClass
    honours_robots: bool
    min_interval_s: float
    needs_credentials: bool
    # API endpoints whose use is governed by published terms rather than robots.txt (api.github.com,
    # query.wikidata.org, commons.wikimedia.org/w/api.php); robots.txt is still honoured for every other host.
    robots_exempt_hosts: tuple[str, ...] = ()


@dataclass(frozen=True)
class Asset:
    sha256: str
    kind: AssetKind
    game_id: str
    depicts_release_id: Optional[str]
    source_name: str
    url: str
    retrieved_at: str  # ISO date YYYY-MM-DD
    licence: LicenceClass
    attribution: str
    width: int
    height: int
    mime: str


@dataclass(frozen=True)
class Layout:
    target: ExportTarget
    path_template: str
    filename_rule: str
    formats: tuple[str, ...]
    metadata_file: str = ""  # e.g. "gamelist.xml"; empty when the frontend keys on filenames alone


ENTITY_TYPES = {cls.__name__: cls for cls in (Game, Release, RomFile, Source, Asset, Layout)}

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_SHA1 = re.compile(r"^[0-9a-f]{40}$")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _require(cond: bool, msg: str) -> None:
    if not cond:
        raise OntologyError(msg)


def validate(obj: Any) -> None:
    """Shape checks on one entity. Referential checks live in Catalog."""
    if isinstance(obj, Game):
        _require(bool(obj.id) and bool(obj.title), "Game needs id and title")
        _require(isinstance(obj.platform, Platform), "Game.platform must be a Platform")
    elif isinstance(obj, Release):
        _require(bool(obj.id) and bool(obj.game_id), "Release needs id and game_id")
        _require(isinstance(obj.region, Region), "Release.region must be a Region")
        _require(obj.year is None or 1977 <= obj.year <= 2100, f"Release.year out of range: {obj.year}")
        _require(obj.media is None or isinstance(obj.media, RomFormat), "Release.media must be a RomFormat")
        _require(isinstance(obj.scheme, NamingScheme), "Release.scheme must be a NamingScheme")
    elif isinstance(obj, RomFile):
        _require(bool(obj.path), "RomFile needs a path")
        _require(bool(_SHA1.match(obj.sha1)), f"RomFile.sha1 malformed: {obj.sha1!r}")
        _require(obj.size >= 0, "RomFile.size must be >= 0")
        _require(isinstance(obj.format, RomFormat), "RomFile.format must be a RomFormat")
        _require(bool(obj.release_id), "RomFile needs a release_id")
    elif isinstance(obj, Source):
        _require(bool(obj.name) and bool(obj.hosts), "Source needs name and hosts")
        _require(isinstance(obj.trust, SourceTrust), "Source.trust must be a SourceTrust")
        _require(isinstance(obj.licence_default, LicenceClass), "Source.licence_default must be a LicenceClass")
        _require(obj.min_interval_s >= 0, "Source.min_interval_s must be >= 0")
    elif isinstance(obj, Asset):
        _require(bool(_SHA256.match(obj.sha256)), f"Asset.sha256 malformed: {obj.sha256!r}")
        _require(isinstance(obj.kind, AssetKind), "Asset.kind must be an AssetKind")
        _require(bool(obj.game_id), "Asset needs a game_id")
        _require(bool(obj.source_name), "Asset needs a source (no provenance, no asset)")
        _require(obj.url.startswith("https://"), f"Asset.url must be https: {obj.url!r}")
        _require(bool(_ISO_DATE.match(obj.retrieved_at)), f"Asset.retrieved_at must be YYYY-MM-DD: {obj.retrieved_at!r}")
        _require(isinstance(obj.licence, LicenceClass), "Asset.licence must be a LicenceClass")
        _require(obj.width > 0 and obj.height > 0, "Asset needs positive dimensions")
        _require(obj.mime.startswith("image/"), f"Asset.mime must be an image type: {obj.mime!r}")
    elif isinstance(obj, Layout):
        _require(isinstance(obj.target, ExportTarget), "Layout.target must be an ExportTarget")
        _require(bool(obj.path_template) and bool(obj.filename_rule), "Layout needs path_template and filename_rule")
        _require(bool(obj.formats), "Layout needs at least one format")
    else:
        raise OntologyError(f"not an ontology entity: {type(obj).__name__}")


@dataclass
class Catalog:
    """In-memory graph with referential integrity. Every add validates shape first."""
    games: dict[str, Game] = field(default_factory=dict)
    releases: dict[str, Release] = field(default_factory=dict)
    roms: dict[str, RomFile] = field(default_factory=dict)
    sources: dict[str, Source] = field(default_factory=dict)
    assets: dict[tuple[str, str, str], Asset] = field(default_factory=dict)

    def add_game(self, g: Game) -> None:
        validate(g)
        _require(g.id not in self.games, f"duplicate Game id {g.id!r}")
        self.games[g.id] = g

    def add_release(self, r: Release) -> None:
        validate(r)
        _require(r.game_id in self.games, f"Release {r.id!r} refers to unknown Game {r.game_id!r}")
        _require(r.id not in self.releases, f"duplicate Release id {r.id!r}")
        self.releases[r.id] = r

    def add_rom(self, rf: RomFile) -> None:
        validate(rf)
        _require(rf.release_id in self.releases, f"RomFile {rf.path!r} refers to unknown Release {rf.release_id!r}")
        _require(rf.path not in self.roms, f"RomFile {rf.path!r} already belongs to Release {self.roms[rf.path].release_id!r}" if rf.path in self.roms else "")
        self.roms[rf.path] = rf

    def add_source(self, s: Source) -> None:
        validate(s)
        _require(s.name not in self.sources, f"duplicate Source {s.name!r}")
        self.sources[s.name] = s

    def add_asset(self, a: Asset) -> None:
        validate(a)
        _require(a.game_id in self.games, f"Asset {a.sha256[:12]} refers to unknown Game {a.game_id!r}")
        _require(a.source_name in self.sources, f"Asset {a.sha256[:12]} refers to unknown Source {a.source_name!r}")
        if a.depicts_release_id is not None:
            _require(a.depicts_release_id in self.releases,
                     f"Asset {a.sha256[:12]} depicts unknown Release {a.depicts_release_id!r}")
        key = (a.sha256, a.game_id, a.kind.value)
        _require(key not in self.assets, f"duplicate Asset {a.sha256[:12]} for {a.game_id} ({a.kind.value})")
        self.assets[key] = a

    def releases_of(self, game_id: str) -> list[Release]:
        return [r for r in self.releases.values() if r.game_id == game_id]

    def rom_by_path(self, path: str) -> RomFile:
        return self.roms[path]

    def assets_of(self, game_id: str) -> list[Asset]:
        return [a for a in self.assets.values() if a.game_id == game_id]


def to_jsonld(obj: Any) -> dict:
    validate(obj)
    out: dict[str, Any] = {"@type": type(obj).__name__}
    for f in dataclasses.fields(obj):
        v = getattr(obj, f.name)
        if isinstance(v, enum.Enum):
            v = v.value
        elif isinstance(v, tuple):
            v = list(v)
        out[f.name] = v
    return out


_ENUM_FIELDS = {
    "platform": Platform, "region": Region, "media": RomFormat, "scheme": NamingScheme,
    "format": RomFormat, "trust": SourceTrust, "licence_default": LicenceClass, "kind": AssetKind,
    "licence": LicenceClass, "target": ExportTarget,
}
_TUPLE_FIELDS = {"hosts", "formats", "robots_exempt_hosts"}


def from_jsonld(d: dict) -> Any:
    cls = ENTITY_TYPES.get(str(d.get("@type")))
    if cls is None:
        raise OntologyError(f"unknown @type {d.get('@type')!r}")
    kwargs: dict[str, Any] = {}
    for f in dataclasses.fields(cls):
        if f.name not in d:
            if f.default is not dataclasses.MISSING:
                continue
            raise OntologyError(f"{cls.__name__} is missing field {f.name!r}")
        v = d[f.name]
        if f.name in _ENUM_FIELDS and v is not None:
            v = _ENUM_FIELDS[f.name](v)
        elif f.name in _TUPLE_FIELDS:
            v = tuple(v)
        kwargs[f.name] = v
    obj = cls(**kwargs)
    validate(obj)
    return obj
