"""libretro-thumbnails as a SourcePort: the community Named_Boxarts / Named_Snaps / Named_Titles sets, keyed to
No-Intro names.

Listing is two small GitHub git-trees requests (terms-governed, robots-exempt): the repository root tree, then the
tree of the one folder wanted. Neither the contents API (capped at 1000 entries) nor the recursive whole-repo tree
(truncated at 58,758 entries / 17 MB for the C64 repo on 2026-12-24) can list this set whole, and a truncated tree
is refused outright rather than used as a partial set. Bytes come from raw.githubusercontent.com (robots honoured).
The repos carry no licence file, so every asset is LicenceClass.FAIR_USE_GREY: local use only under the owner's
rule, never in a pack.
"""

from __future__ import annotations

import json
import pathlib
import urllib.parse
from typing import Iterable, Optional

from adapters.sources.fetcher import Fetcher
from core import naming
from core.ontology import Source
from core.ports import Candidate, Fetched
from core.taxonomy import AssetKind, LicenceClass, Platform, SourceTrust
from core.treelisting import ListingIncomplete, png_blobs, subtree_sha  # noqa: F401  (ListingIncomplete re-exported)

REPO = {Platform.C64: "libretro-thumbnails/Commodore_-_64"}
FOLDER = {AssetKind.BOX_FRONT: "Named_Boxarts", AssetKind.SCREENSHOT_GAMEPLAY: "Named_Snaps",
          AssetKind.SCREENSHOT_TITLE: "Named_Titles"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
ACCEPT = "application/vnd.github+json"

SOURCE = Source(
    name="libretro-thumbnails",
    hosts=("api.github.com", "raw.githubusercontent.com", "github.com"),
    trust=SourceTrust.COMMUNITY,
    licence_default=LicenceClass.FAIR_USE_GREY,
    honours_robots=True,
    min_interval_s=1.0,
    needs_credentials=False,
    robots_exempt_hosts=("api.github.com",),
)
ATTRIBUTION = ("libretro-thumbnails (community-maintained, github.com/libretro-thumbnails); "
               "the art itself is the work of each game's developers and publishers")


class NotAnImage(RuntimeError):
    pass


def root_tree_url(platform: Platform) -> str:
    return f"https://api.github.com/repos/{REPO[platform]}/git/trees/master"


def tree_url(platform: Platform, sha: str) -> str:
    return f"https://api.github.com/repos/{REPO[platform]}/git/trees/{sha}"


def raw_url(platform: Platform, path: str) -> str:
    return f"https://raw.githubusercontent.com/{REPO[platform]}/master/" + urllib.parse.quote(path, safe="/")


class LibretroThumbnails:
    source = SOURCE

    def __init__(self, fetcher: Fetcher, offline_listing: Optional[pathlib.Path] = None):
        self.fetcher = fetcher
        self.offline_listing = offline_listing  # a saved *subtree* JSON (one folder, bare filenames)
        self._root: dict[Platform, dict] = {}
        self._sub: dict[tuple[Platform, AssetKind], dict] = {}

    def root_tree(self, platform: Platform) -> dict:
        if platform not in self._root:
            self._root[platform] = self.fetcher.get_json(self.source, root_tree_url(platform), accept=ACCEPT)
        return self._root[platform]

    def subtree(self, platform: Platform, kind: AssetKind) -> dict:
        key = (platform, kind)
        if key not in self._sub:
            if self.offline_listing is not None:
                self._sub[key] = json.loads(pathlib.Path(self.offline_listing).read_text(encoding="utf-8"))
            else:
                sha = subtree_sha(self.root_tree(platform), FOLDER[kind])
                self._sub[key] = self.fetcher.get_json(self.source, tree_url(platform, sha), accept=ACCEPT)
        return self._sub[key]

    def candidates(self, platform: Platform, kind: AssetKind = AssetKind.BOX_FRONT) -> Iterable[Candidate]:
        for entry in png_blobs(self.subtree(platform, kind)):
            name = entry["path"]
            parsed = naming.parse(name[:-4] + ".crt")  # the thumbnail name is a No-Intro game name
            yield Candidate(source_name=self.source.name, title=parsed.title,
                            url=raw_url(platform, f"{FOLDER[kind]}/{name}"), kind=kind,
                            region=parsed.region if parsed.regions else None,
                            extra={"name": name, "sha": entry.get("sha", ""), "size": entry.get("size", 0)})

    def fetch(self, candidate: Candidate) -> Fetched:
        body, mime = self.fetcher.get(self.source, candidate.url, accept="image/png")
        if not body.startswith(PNG_SIGNATURE):
            raise NotAnImage(f"{candidate.url} did not return PNG bytes")
        return Fetched(url=candidate.url, content=body, mime="image/png",
                       licence=LicenceClass.FAIR_USE_GREY, attribution=ATTRIBUTION)
