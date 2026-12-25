"""identify: a parsed ROM name against catalog titles. Pure.

Result is Identified (a clear match at or above core.match.THRESHOLD, or an accepted human override)
or Pending (no-match / ambiguous, with the top candidates so a human can decide in
pending-matches). Hash identification is designed in ahead of this step: a caller that has a
sha1 -> release_id answer never reaches identify().
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from core import match
from core.naming import ParsedName
from core.taxonomy import NamingScheme

TitleIndex = Mapping[str, tuple[str, str]]  # title -> (game_id, release_id)


class IdentifyError(ValueError):
    pass


@dataclass(frozen=True)
class Identified:
    rom: str
    title: str
    game_id: str
    release_id: str
    score: float
    scheme: NamingScheme
    how: str = "matched"  # "matched" | "accepted"


@dataclass(frozen=True)
class Pending:
    rom: str
    reason: str  # "no-match" | "ambiguous"
    scheme: NamingScheme
    top: list[tuple[str, float]] = field(default_factory=list)


def identify(parsed: ParsedName, catalog: TitleIndex,
             accepted: Optional[Mapping[str, str]] = None) -> Identified | Pending:
    if accepted and parsed.original in accepted:
        title = accepted[parsed.original]
        if title not in catalog:
            raise IdentifyError(f"accepted title {title!r} for {parsed.original!r} is not in the catalog")
        game_id, release_id = catalog[title]
        return Identified(parsed.original, title, game_id, release_id, 1.0, parsed.scheme, how="accepted")
    r = match.best(parsed.display_title or parsed.title, catalog.keys())
    if r.kind == match.MATCH and r.candidate is not None:
        game_id, release_id = catalog[r.candidate]
        return Identified(parsed.original, r.candidate, game_id, release_id, r.score, parsed.scheme)
    reason = "ambiguous" if r.kind == match.AMBIGUOUS else "no-match"
    return Pending(parsed.original, reason, parsed.scheme, r.top)
