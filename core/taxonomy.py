"""Closed vocabularies for c64-boxart. Pure data: no I/O, no network.

Every vocabulary is an Enum. `parse()` is the only way in from a string, and an unknown value
raises VocabularyError with the vocabulary's name and the offending value. Nothing is coerced.
Each LicenceClass carries two booleans (redistributable, attribution_required) that
core/policy.py reads; the mapping lives here so the vocabulary and its meaning move together.
"""

from __future__ import annotations

import enum
import re
from dataclasses import dataclass
from typing import Type, TypeVar


class VocabularyError(ValueError):
    pass


class Platform(enum.Enum):
    C64 = "c64"


class RomFormat(enum.Enum):
    """File types VICE x64 loads; .zip is a container the scanner looks inside."""
    D64 = "d64"
    G64 = "g64"
    D71 = "d71"
    D81 = "d81"
    T64 = "t64"
    TAP = "tap"
    CRT = "crt"
    PRG = "prg"
    P00 = "p00"
    ZIP = "zip"


class AssetKind(enum.Enum):
    BOX_FRONT = "box-front"
    BOX_BACK = "box-back"
    BOX_SPINE = "box-spine"
    BOX_FULL = "box-full"
    CART_LABEL = "cart-label"
    TAPE_INLAY = "tape-inlay"
    DISK_LABEL = "disk-label"
    SCREENSHOT_TITLE = "screenshot-title"
    SCREENSHOT_GAMEPLAY = "screenshot-gameplay"
    LOGO = "logo"
    MARQUEE = "marquee"
    FANART = "fanart"


class Region(enum.Enum):
    EUROPE = "europe"
    USA = "usa"
    WORLD = "world"
    JAPAN = "japan"
    UK = "uk"
    GERMANY = "germany"
    FRANCE = "france"
    ITALY = "italy"
    SPAIN = "spain"
    NETHERLANDS = "netherlands"
    SWEDEN = "sweden"
    AUSTRALIA = "australia"
    UNKNOWN = "unknown"


class LicenceClass(enum.Enum):
    PUBLIC_DOMAIN = "public-domain"
    CC0 = "cc0"
    CC_BY = "cc-by"
    CC_BY_SA = "cc-by-sa"
    CC_BY_NC = "cc-by-nc"
    CC_BY_NC_SA = "cc-by-nc-sa"
    FAIR_USE_GREY = "fair-use-grey"
    PERSONAL_NONCOMMERCIAL = "personal-noncommercial"
    ALL_RIGHTS_RESERVED = "all-rights-reserved"
    UNKNOWN = "unknown"


class SourceTrust(enum.Enum):
    OFFICIAL = "official"
    COMMUNITY = "community"
    BYO = "byo"  # bring-your-own-credentials


class NamingScheme(enum.Enum):
    TOSEC = "tosec"
    NO_INTRO = "no-intro"
    UNKNOWN = "unknown"


class ExportTarget(enum.Enum):
    RETROARCH = "retroarch"
    LAUNCHBOX = "launchbox"
    EMULATIONSTATION = "emulationstation"
    PLAIN_TREE = "plain-tree"


@dataclass(frozen=True)
class LicenceTerms:
    redistributable: bool
    attribution_required: bool


LICENCES: dict[LicenceClass, LicenceTerms] = {
    LicenceClass.PUBLIC_DOMAIN: LicenceTerms(True, False),
    LicenceClass.CC0: LicenceTerms(True, False),
    LicenceClass.CC_BY: LicenceTerms(True, True),
    LicenceClass.CC_BY_SA: LicenceTerms(True, True),
    LicenceClass.CC_BY_NC: LicenceTerms(False, True),
    LicenceClass.CC_BY_NC_SA: LicenceTerms(False, True),
    LicenceClass.FAIR_USE_GREY: LicenceTerms(False, False),
    LicenceClass.PERSONAL_NONCOMMERCIAL: LicenceTerms(False, False),
    LicenceClass.ALL_RIGHTS_RESERVED: LicenceTerms(False, False),
    LicenceClass.UNKNOWN: LicenceTerms(False, False),
}

_ALL = frozenset(ExportTarget)
_PLAIN = frozenset({ExportTarget.PLAIN_TREE})
_PLAIN_AND_LB = frozenset({ExportTarget.PLAIN_TREE, ExportTarget.LAUNCHBOX})
_PLAIN_LB_ES = frozenset({ExportTarget.PLAIN_TREE, ExportTarget.LAUNCHBOX, ExportTarget.EMULATIONSTATION})

# Which export targets have a slot for each asset kind. RetroArch has exactly three slots
# (boxart, snap, title); LaunchBox and EmulationStation have more; the plain tree takes everything.
EXPORT_TARGETS_FOR: dict[AssetKind, frozenset[ExportTarget]] = {
    AssetKind.BOX_FRONT: _ALL,
    AssetKind.BOX_BACK: _PLAIN_AND_LB,
    AssetKind.BOX_SPINE: _PLAIN_AND_LB,
    AssetKind.BOX_FULL: _PLAIN_AND_LB,
    AssetKind.CART_LABEL: _PLAIN_AND_LB,
    AssetKind.TAPE_INLAY: _PLAIN_AND_LB,
    AssetKind.DISK_LABEL: _PLAIN_AND_LB,
    AssetKind.SCREENSHOT_TITLE: _ALL,
    AssetKind.SCREENSHOT_GAMEPLAY: _ALL,
    AssetKind.LOGO: _PLAIN_LB_ES,
    AssetKind.MARQUEE: _PLAIN_LB_ES,
    AssetKind.FANART: _PLAIN_LB_ES,
}

E = TypeVar("E", bound=enum.Enum)


def parse(vocabulary: Type[E], value: str) -> E:
    """Look a string up in a vocabulary. Case-insensitive; a leading dot is tolerated for
    file extensions. Anything else raises VocabularyError naming the vocabulary and the value."""
    key = str(value).strip().lower().lstrip(".")
    for member in vocabulary:
        if member.value == key:
            return member
    raise VocabularyError(f"{vocabulary.__name__}: unknown value {value!r}")


_ISO_639_1 = re.compile(r"^[a-z]{2}$")


def parse_language(value: str) -> str:
    """ISO 639-1 two-letter code, lower-cased. Anything else raises VocabularyError."""
    key = str(value).strip().lower()
    if not _ISO_639_1.match(key):
        raise VocabularyError(f"Language: not an ISO 639-1 code: {value!r}")
    return key


# File extension for each image mime type the store and exporters handle. One table, used by both.
MIME_EXT: dict[str, str] = {"image/png": "png", "image/jpeg": "jpg", "image/gif": "gif", "image/webp": "webp"}
