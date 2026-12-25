"""ScreenScraper.fr as a bring-your-own-credentials SourcePort.

Construction fails without devid, devpassword, user and password. The request shapes are written
after the Domain notebook's ScreenScraper pages are distilled into kb/docs/ (invariant: no API call
is coded from memory), so candidates()/fetch() currently raise NotImplementedError with that reason.
"""

from __future__ import annotations

from typing import Iterable

from adapters.sources import credentials as cr
from adapters.sources.fetcher import Fetcher
from core.ontology import Source
from core.ports import Candidate, Fetched
from core.taxonomy import LicenceClass, Platform, SourceTrust

SOURCE = Source(
    name="screenscraper",
    hosts=("screenscraper.fr",),
    trust=SourceTrust.BYO,
    licence_default=LicenceClass.CC_BY_NC_SA,  # data and media are CC BY-NC-SA 4.0 (kb/docs/domain/05)
    honours_robots=True,
    min_interval_s=1.1,
    needs_credentials=True,
    robots_exempt_hosts=("api.screenscraper.fr",),
)
NEEDED = ("devid", "devpassword", "user", "password")
SOFTNAME = "c64-boxart"  # sent as softname on every call; the API is for entirely free software (kb/docs/domain/05)
PENDING = "ScreenScraper requests are coded only after kb/docs/ carries its API pages (Domain notebook); not yet"


class ScreenScraper:
    source = SOURCE

    def __init__(self, fetcher: Fetcher, credentials: dict):
        self.creds = cr.require(credentials, "screenscraper", NEEDED)
        self.fetcher = fetcher

    def candidates(self, platform: Platform) -> Iterable[Candidate]:
        raise NotImplementedError(PENDING)

    def fetch(self, candidate: Candidate) -> Fetched:
        raise NotImplementedError(PENDING)
