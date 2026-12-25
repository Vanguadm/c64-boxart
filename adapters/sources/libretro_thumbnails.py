"""libretro-thumbnails as a SourcePort: the community Named_Boxarts / Named_Snaps / Named_Titles sets, keyed to
No-Intro names.

Listing comes from the GitHub git-trees API (terms-governed, robots-exempt) because the contents API caps a
directory at 1000 entries and the C64 set is larger (a recorded contents listing stopped at "Gh..."). A tree
the API marks `truncated` is refused outright rather than used as a partial set. Bytes come from
raw.githubusercontent.com (robots honoured). The repos carry no licence file, so every asset is
LicenceClass.FAIR_USE_GREY: local use only under the owner's rule, never in a pack.
"""

from __future__ import annotations

import json
import pathlib
import urllib.parse
from typing import Iterable, Optional

from adapters.sources.fetcher import Fetcher
from core import naming
from core.treelisting import ListingIncomplete, png_blobs  # noqa: F401  (re-exported)
from core.ontology import Source
from core.ports import Candidate, Fetched
from core.taxonomy import AssetKind, LicenceClass, Platform, SourceTrust

REPO = {Platform.C64: "libretro-thumbnails/Commodore_-_64"}
TREE_URL = {p: f"https://api.github.com/repos/{r}/git/trees/master?recursive=1" for p, r in REPO.items()}
FOLDER = {AssetKind.BOX_FRONT: "Named_Boxarts", AssetKind.SCREENSHOT_GAMEPLAY: "Named_Snaps",
          AssetKind.SCREENSHOT_TITLE: "Named_Titles"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"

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




def raw_url(platform: Platform, path: str) -> str:
    return f"https://raw.githubusercontent.com/{REPO[platform]}/master/" + urllib.parse.quote(path, safe="/")




class LibretroThumbnails:
    source = SOURCE

    def __init__(self, fetcher: Fetcher, offline_listing: Optional[pathlib.Path] = None):
        self.fetcher = fetcher
        self.offline_listing = offline_listing
        self._tree: dict[Platform, dict] = {}

    def tree(self, platform: Platform) -> dict:
        if platform not in self._tree:
            if self.offline_listing is not None:
                self._tree[platform] = json.loads(pathlib.Path(self.offline_listing).read_text(encoding="utf-8"))
            else:
                self._tree[platform] = self.fetcher.get_json(self.source, TREE_URL[platform],
                                                             accept="application/vnd.github+json")
        return self._tree[platform]

    def candidates(self, platform: Platform, kind: AssetKind = AssetKind.BOX_FRONT) -> Iterable[Candidate]:
        for entry in png_blobs(self.tree(platform), FOLDER[kind]):
            name = entry["path"].rsplit("/", 1)[-1]
            parsed = naming.parse(name[:-4] + ".crt")  # the thumbnail name is a No-Intro game name
            yield Candidate(source_name=self.source.name, title=parsed.title, url=raw_url(platform, entry["path"]),
                            kind=kind, region=parsed.region if parsed.regions else None,
                            extra={"name": name, "sha": entry.get("sha", ""), "size": entry.get("size", 0)})

    def fetch(self, candidate: Candidate) -> Fetched:
        body, mime = self.fetcher.get(self.source, candidate.url, accept="image/png")
        if not body.startswith(PNG_SIGNATURE):
            raise NotAnImage(f"{candidate.url} did not return PNG bytes")
        return Fetched(url=candidate.url, content=body, mime="image/png",
                       licence=LicenceClass.FAIR_USE_GREY, attribution=ATTRIBUTION)
