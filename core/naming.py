"""TOSEC and No-Intro file names -> ParsedName. Pure, no I/O.

TOSEC  (tosecdev.org naming convention):  Title (Year)(Publisher)(Country)(Language)(Media)[flags].ext
       the year and publisher groups are adjacent, with one space before the first.
No-Intro:                                  Title (Region[, Region]) (Rev N) (En[,Fr]) (Proto).ext
       groups are separated by single spaces; the first group is a known region list.
Anything else is NamingScheme.UNKNOWN with the whole stem kept as the title and no year, so a
mangled name is never half-parsed into a wrong year or publisher.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from core.taxonomy import NamingScheme, Region, RomFormat, VocabularyError
from core.taxonomy import parse as tx_parse


class NamingError(ValueError):
    pass


@dataclass(frozen=True)
class ParsedName:
    original: str
    scheme: NamingScheme
    title: str
    display_title: str
    extension: str
    year: Optional[int] = None
    publisher: str = ""
    region: Region = Region.UNKNOWN
    regions: tuple[Region, ...] = ()
    language: str = ""
    revision: str = ""
    flags: tuple[str, ...] = ()


_TOSEC = re.compile(  # Title version (demo) (date)(publisher)(...)[...]  -- kb/docs/domain/06
    r"^(?P<title>[^()\[\]]+?)(?: (?P<version>v\d[\w.]*|Rev \d+))?(?: \((?P<demo>demo[^()]*)\))?"
    r" \((?P<year>\d{4}|\d{3}x|\d{2}xx|-)(?:-[\dx]{2}(?:-[\dx]{2})?)?\)\((?P<pub>[^()]*)\)"
    r"(?P<rest>(?:\([^()]*\)|\[[^\]]*\])*)$"
)
_GROUPS = re.compile(r"\(([^()]*)\)|\[([^\]]*)\]")

_TOSEC_COUNTRIES = {
    "US": Region.USA, "EU": Region.EUROPE, "DE": Region.GERMANY, "GB": Region.UK, "UK": Region.UK,
    "FR": Region.FRANCE, "IT": Region.ITALY, "ES": Region.SPAIN, "NL": Region.NETHERLANDS,
    "SE": Region.SWEDEN, "AU": Region.AUSTRALIA, "JP": Region.JAPAN,
}
_NOINTRO_REGIONS = {
    "USA": Region.USA, "Europe": Region.EUROPE, "World": Region.WORLD, "Japan": Region.JAPAN,
    "Germany": Region.GERMANY, "France": Region.FRANCE, "Italy": Region.ITALY, "Spain": Region.SPAIN,
    "Netherlands": Region.NETHERLANDS, "Sweden": Region.SWEDEN, "Australia": Region.AUSTRALIA,
    "UK": Region.UK, "United Kingdom": Region.UK,
}
_NOINTRO = re.compile(r"^(?P<bios>\[BIOS\] )?(?P<title>[^()\[\]]+?) \((?P<regions>[A-Za-z ,]+)\)(?P<rest>(?: \([^()]*\)| \[[^\]]*\])*)$")
_NOINTRO_REV = re.compile(r"^(Rev [0-9A-Za-z.]+|v\d[\d.]*)$")
_NOINTRO_LANGS = re.compile(r"^([A-Z][a-z](,[A-Z][a-z])*)$")
_ARTICLE = re.compile(r"^(?P<main>.+), (?P<article>The|A|An)$")


def _basename(path: str) -> str:
    return re.split(r"[\\/]", path)[-1]


def _split_ext(name: str) -> tuple[str, str]:
    stem, dot, ext = name.rpartition(".")
    if not dot:
        raise NamingError(f"no extension: {name!r}")
    try:
        tx_parse(RomFormat, ext)
    except VocabularyError as exc:
        raise NamingError(f"unsupported file type {ext!r} in {name!r}") from exc
    return stem, ext.lower()


def display_title(title: str) -> str:
    m = _ARTICLE.match(title)
    return f"{m.group('article')} {m.group('main')}" if m else title


def _tosec(stem: str) -> Optional[dict]:
    m = _TOSEC.match(stem)
    if not m:
        return None
    year_s = m.group("year")
    year = int(year_s[:4]) if year_s[:4].isdigit() else None
    pub = m.group("pub").strip()
    publisher = "" if pub == "-" else pub
    regions: list = []
    language, flags = "", []
    if m.group("demo"):
        flags.append(m.group("demo").strip())
    for paren, bracket in _GROUPS.findall(m.group("rest")):
        if bracket:
            flags.append(bracket.strip())
            continue
        g = paren.strip()
        if not regions and g and all(part in _TOSEC_COUNTRIES for part in g.split("-")):
            regions = [_TOSEC_COUNTRIES[part] for part in g.split("-")]
        elif re.fullmatch(r"[a-z]{2}(?:-[a-z]{2})*", g) and not language:
            language = g.split("-")[0]
        else:
            flags.append(g)
    return dict(scheme=NamingScheme.TOSEC, title=m.group("title").strip(), year=year, publisher=publisher,
                revision=(m.group("version") or "").strip(),
                region=regions[0] if regions else Region.UNKNOWN, regions=tuple(regions),
                language=language, flags=tuple(flags))


def _nointro(stem: str) -> Optional[dict]:
    m = _NOINTRO.match(stem)
    if not m:
        return None
    names = [r.strip() for r in m.group("regions").split(",")]
    if not all(n in _NOINTRO_REGIONS for n in names):
        return None
    regions = tuple(_NOINTRO_REGIONS[n] for n in names)
    region = Region.WORLD if len(regions) >= 3 else regions[0]
    revision, language, flags = "", "", (["BIOS"] if m.group("bios") else [])
    for paren, bracket in _GROUPS.findall(m.group("rest")):
        if bracket:
            flags.append(bracket.strip())
            continue
        g = paren.strip()
        if _NOINTRO_REV.match(g) and not revision:
            revision = g
        elif _NOINTRO_LANGS.match(g) and not language:
            language = g.split(",")[0].lower()
        else:
            flags.append(g)
    return dict(scheme=NamingScheme.NO_INTRO, title=m.group("title").strip(), region=region, regions=regions,
                revision=revision, language=language, flags=tuple(flags))


def parse_name(path: str) -> ParsedName:
    name = _basename(path)
    stem, ext = _split_ext(name)
    fields = _tosec(stem) or _nointro(stem)
    if fields is None:
        fields = dict(scheme=NamingScheme.UNKNOWN, title=stem.strip())
    title = fields["title"]
    return ParsedName(original=name, extension=ext, display_title=display_title(title), **fields)


parse = parse_name  # the module's public verb; `parse` is what the tests and callers use
