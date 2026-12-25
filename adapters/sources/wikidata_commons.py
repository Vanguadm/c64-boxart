"""Wikidata (CC0 facts) as a CatalogPort and Wikimedia Commons (per-file licence) as a SourcePort.

The SPARQL endpoint and the MediaWiki API are terms-governed (robots-exempt); file bytes from
upload.wikimedia.org honour robots.txt. The licence of each file is read from its imageinfo
extmetadata and mapped by licence_from_short_name; anything not in the table is UNKNOWN, which the
export policy refuses, so a strange licence string can never leak an image.
"""

from __future__ import annotations

import re
import urllib.parse
from typing import Iterable

from adapters.sources.fetcher import Fetcher
from core.ontology import Game, Release, Source
from core.ports import Candidate, CatalogEntry, Fetched
from core.taxonomy import AssetKind, LicenceClass, NamingScheme, Platform, Region, SourceTrust

SPARQL = "https://query.wikidata.org/sparql"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ITEM = {Platform.C64: "Q99775"}
C64_FIRST_YEAR = 1982
CATALOG_QUERY = {p: (
    "SELECT ?item ?itemLabel ?pubLabel ?date WHERE { ?item wdt:P31 wd:Q7889 ; wdt:P400 wd:%s . "
    "OPTIONAL { ?item wdt:P123 ?pub } OPTIONAL { ?item wdt:P577 ?date } "
    "SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\" . } }" % q) for p, q in ITEM.items()}
IMAGE_QUERY = {p: (
    "SELECT ?item ?itemLabel ?image ?pubLabel ?date WHERE { ?item wdt:P31 wd:Q7889 ; wdt:P400 wd:%s ; "
    "wdt:P18 ?image . OPTIONAL { ?item wdt:P123 ?pub } OPTIONAL { ?item wdt:P577 ?date } "
    "SERVICE wikibase:label { bd:serviceParam wikibase:language \"en\" . } }" % q) for p, q in ITEM.items()}

SOURCE = Source(
    name="wikimedia",
    hosts=("query.wikidata.org", "www.wikidata.org", "commons.wikimedia.org", "upload.wikimedia.org"),
    trust=SourceTrust.OFFICIAL,
    licence_default=LicenceClass.UNKNOWN,  # decided per file from extmetadata
    honours_robots=True,
    min_interval_s=1.0,
    needs_credentials=False,
    robots_exempt_hosts=("query.wikidata.org", "commons.wikimedia.org"),
)


def sparql_url(query: str) -> str:
    return SPARQL + "?" + urllib.parse.urlencode({"query": query, "format": "json"})


def imageinfo_url(title: str) -> str:
    return COMMONS_API + "?" + urllib.parse.urlencode({
        "action": "query", "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime|sha1",
        "titles": title, "format": "json", "maxlag": "5"})  # maxlag: non-interactive (API:Etiquette)


_LICENCE_TABLE = (
    (re.compile(r"^cc0\b", re.I), LicenceClass.CC0),
    (re.compile(r"^public domain\b", re.I), LicenceClass.PUBLIC_DOMAIN),
    (re.compile(r"^cc by-nc-sa\b", re.I), LicenceClass.CC_BY_NC_SA),
    (re.compile(r"^cc by-nc\b", re.I), LicenceClass.CC_BY_NC),
    (re.compile(r"^cc by-sa\b", re.I), LicenceClass.CC_BY_SA),
    (re.compile(r"^cc by\b", re.I), LicenceClass.CC_BY),
)


def licence_from_short_name(short: str) -> LicenceClass:
    s = (short or "").strip()
    for pattern, lc in _LICENCE_TABLE:
        if pattern.match(s):
            return lc
    return LicenceClass.UNKNOWN


def _qid(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def _year(binding: dict):
    v = binding.get("date", {}).get("value", "")
    if not re.match(r"^\d{4}", v):
        return None
    year = int(v[:4])
    return year if C64_FIRST_YEAR <= year <= 2100 else None  # earlier = another platform's first release, not a C64 fact


def _label(binding: dict):
    lab = binding.get("itemLabel", {})
    value = lab.get("value", "")
    qid = _qid(binding["item"]["value"])
    if not value or value == qid or "xml:lang" not in lab:
        return None  # unlabelled item: skip rather than invent a title
    return value


def _entry(binding: dict):
    title = _label(binding)
    if title is None:
        return None
    qid = _qid(binding["item"]["value"])
    game = Game(id=f"wd:{qid}", title=title, platform=Platform.C64)
    release = Release(id=f"wd:{qid}", game_id=game.id, region=Region.UNKNOWN, year=_year(binding),
                      publisher=binding.get("pubLabel", {}).get("value", ""), media=None,
                      scheme=NamingScheme.UNKNOWN, scheme_name=title)
    return CatalogEntry(game=game, release=release)


class WikidataCatalog:
    source = SOURCE

    def __init__(self, fetcher: Fetcher):
        self.fetcher = fetcher

    def entries(self, platform: Platform) -> Iterable[CatalogEntry]:
        data = self.fetcher.get_json(self.source, sparql_url(CATALOG_QUERY[platform]),
                                     accept="application/sparql-results+json")
        for b in data["results"]["bindings"]:
            e = _entry(b)
            if e is not None:
                yield e


def _commons_title(filepath_uri: str) -> str:
    name = urllib.parse.unquote(filepath_uri.rsplit("/", 1)[-1])
    return "File:" + name.replace("_", " ")


class CommonsImages:
    source = SOURCE

    def __init__(self, fetcher: Fetcher):
        self.fetcher = fetcher

    def candidates(self, platform: Platform) -> Iterable[Candidate]:
        data = self.fetcher.get_json(self.source, sparql_url(IMAGE_QUERY[platform]),
                                     accept="application/sparql-results+json")
        for b in data["results"]["bindings"]:
            e = _entry(b)
            if e is None or "image" not in b:
                continue
            title = _commons_title(b["image"]["value"])
            yield Candidate(source_name=self.source.name, title=e.game.title,
                            url="https://commons.wikimedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe=":"),
                            kind=AssetKind.BOX_FRONT, region=None,
                            extra={"commons_title": title, "wikidata": _qid(b["item"]["value"]),
                                   "publisher": e.release.publisher, "year": e.release.year})

    def fetch(self, candidate: Candidate) -> Fetched:
        info = self.fetcher.get_json(self.source, imageinfo_url(candidate.extra["commons_title"]))
        pages = info.get("query", {}).get("pages", {})
        page = next(iter(pages.values()), {})
        ii = (page.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        short = meta.get("LicenseShortName", {}).get("value", "")
        artist = re.sub(r"<[^>]+>", "", meta.get("Artist", {}).get("value", "")).strip()
        credit = re.sub(r"<[^>]+>", "", meta.get("Credit", {}).get("value", "")).strip()
        url = ii.get("url", "")
        body, mime = self.fetcher.get(self.source, url, accept="image/*")
        attribution = "; ".join(p for p in (
            f"{candidate.extra['commons_title']} via Wikimedia Commons ({ii.get('descriptionurl', '')})",
            f"author: {artist}" if artist else "", f"credit: {credit}" if credit else "",
            f"licence: {short}" if short else "licence: not stated") if p)
        return Fetched(url=url, content=body, mime=ii.get("mime") or mime,
                       licence=licence_from_short_name(short), attribution=attribution)
