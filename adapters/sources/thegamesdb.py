"""TheGamesDB as a bring-your-own-credentials SourcePort. Construction fails without an API key.
Request shapes follow once kb/docs/ carries the API reference (Domain notebook)."""

from __future__ import annotations

from typing import Iterable

from adapters.sources import credentials as cr
from adapters.sources.fetcher import Fetcher
from core.ontology import Source
from core.ports import Candidate, Fetched
from core.taxonomy import LicenceClass, Platform, SourceTrust

SOURCE = Source(
    name="thegamesdb",
    hosts=("thegamesdb.net",),
    trust=SourceTrust.BYO,
    licence_default=LicenceClass.PERSONAL_NONCOMMERCIAL,
    honours_robots=True,
    min_interval_s=1.0,
    needs_credentials=True,
    robots_exempt_hosts=("api.thegamesdb.net",),
)
NEEDED = ("apikey",)
PENDING = "TheGamesDB requests are coded only after kb/docs/ carries its API reference (Domain notebook); not yet"


class TheGamesDB:
    source = SOURCE

    def __init__(self, fetcher: Fetcher, credentials: dict):
        self.creds = cr.require(credentials, "thegamesdb", NEEDED)
        self.fetcher = fetcher

    def candidates(self, platform: Platform) -> Iterable[Candidate]:
        raise NotImplementedError(PENDING)

    def fetch(self, candidate: Candidate) -> Fetched:
        raise NotImplementedError(PENDING)
