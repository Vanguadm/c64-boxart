"""libretro-thumbnails as a SourcePort: the community Named_Boxarts set, keyed to No-Intro names.

Listing comes from the GitHub contents API (terms-governed, robots-exempt); bytes come from
raw.githubusercontent.com (robots honoured). The repos carry no licence file, so every asset is
LicenceClass.FAIR_USE_GREY: local use only under the owner's rule, never in a pack.
"""

from __future__ import annotations

import json
import pathlib
from typing import Iterable, Optional

from adapters.sources.fetcher import Fetcher
from core import naming
from core.ontology import Source
from core.ports import Candidate, Fetched
from core.taxonomy import AssetKind, LicenceClass, Platform, SourceTrust

REPO = {Platform.C64: "libretro-thumbnails/Commodore_-_64"}
LISTING_URL = {p: f"https://api.github.com/repos/{r}/contents/Named_Boxarts" for p, r in REPO.items()}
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


class LibretroThumbnails:
    source = SOURCE

    def __init__(self, fetcher: Fetcher, offline_listing: Optional[pathlib.Path] = None):
        self.fetcher = fetcher
        self.offline_listing = offline_listing

    def _listing(self, platform: Platform) -> list[dict]:
        if self.offline_listing is not None:
            return json.loads(pathlib.Path(self.offline_listing).read_text(encoding="utf-8"))
        return self.fetcher.get_json(self.source, LISTING_URL[platform], accept="application/vnd.github+json")

    def candidates(self, platform: Platform) -> Iterable[Candidate]:
        for entry in self._listing(platform):
            name = entry.get("name", "")
            if entry.get("type") != "file" or not name.lower().endswith(".png"):
                continue
            parsed = naming.parse(name[:-4] + ".crt")  # the thumbnail name is a No-Intro game name
            yield Candidate(source_name=self.source.name, title=parsed.title, url=entry["download_url"],
                            kind=AssetKind.BOX_FRONT, region=parsed.region if parsed.regions else None,
                            extra={"name": name, "sha": entry.get("sha", ""), "size": entry.get("size", 0)})

    def fetch(self, candidate: Candidate) -> Fetched:
        body, mime = self.fetcher.get(self.source, candidate.url, accept="image/png")
        if not body.startswith(PNG_SIGNATURE):
            raise NotAnImage(f"{candidate.url} did not return PNG bytes")
        return Fetched(url=candidate.url, content=body, mime="image/png",
                       licence=LicenceClass.FAIR_USE_GREY, attribution=ATTRIBUTION)
