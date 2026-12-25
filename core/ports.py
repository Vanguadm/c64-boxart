"""The ports (typing.Protocol) that adapters implement. Pure: no I/O here.

    SourcePort      a place images come from       (adapters/sources/*)
    CatalogPort     a place Game/Release facts come from (Wikidata snapshot, libretro name list); yields CatalogEntry
    HashLookupPort  sha1 -> Release id             (no adapter in v1; TOSEC DAT is phase 2)
    StorePort       keeps bytes + provenance        (adapters/store/*)
    ExportPort      renders the store into a frontend layout (adapters/export/*)
    ImagePort       converts/inspects image bytes   (adapters/image/*; the only place PIL may appear)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable, Optional, Protocol, runtime_checkable

from core.ontology import Asset, Game, Release, Source
from core.taxonomy import AssetKind, LicenceClass, Platform, Region


@dataclass(frozen=True)
class Candidate:
    """One image a source offers, before it is fetched."""
    source_name: str
    title: str
    url: str
    kind: Optional[AssetKind]
    region: Optional[Region]
    extra: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Fetched:
    """The bytes of one candidate plus what the source said about them."""
    url: str
    content: bytes
    mime: str
    licence: Optional[LicenceClass]
    attribution: str


@dataclass(frozen=True)
class ImageInfo:
    width: int
    height: int
    mime: str


@runtime_checkable
class SourcePort(Protocol):
    source: Source

    def candidates(self, platform: Platform) -> Iterable[Candidate]: ...
    def fetch(self, candidate: Candidate) -> Fetched: ...


@runtime_checkable
class CatalogPort(Protocol):
    def entries(self, platform: Platform) -> Iterable[CatalogEntry]: ...


@runtime_checkable
class HashLookupPort(Protocol):
    def release_for_sha1(self, sha1: str) -> Optional[str]: ...


@runtime_checkable
class StorePort(Protocol):
    def put(self, asset: Asset, content: bytes) -> None: ...
    def get(self, sha256: str) -> bytes: ...
    def assets(self) -> Iterable[Asset]: ...


@runtime_checkable
class ExportPort(Protocol):
    def plan(self, assets: Iterable[Asset], dest: str) -> list: ...
    def write(self, plan: list, dest: str) -> list: ...


@runtime_checkable
class ImagePort(Protocol):
    def inspect(self, content: bytes) -> ImageInfo: ...
    def to_png(self, content: bytes) -> bytes: ...


@dataclass(frozen=True)
class CatalogEntry:
    """One row of a catalog: the Game and one of its Releases, as a CatalogPort yields them."""
    game: Game
    release: Release
