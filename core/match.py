"""Title normalisation and deterministic matching. Pure, no I/O.

`normalise` folds case, diacritics, punctuation, leading or trailing articles, `&` -> `and`,
Roman numerals -> digits, and strips disk / side / version noise. `score` is the Dice
coefficient over the token multiset plus character bigrams, so word order does not matter but a
changed sequel number does. `best` returns MATCH only at or above THRESHOLD with a clear winner;
a tie is AMBIGUOUS and anything below is NO_MATCH. Both carry the top candidates so a human can
decide in pending-matches.json.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Iterable, Optional

THRESHOLD = 0.9
MATCH, NO_MATCH, AMBIGUOUS = "match", "no-match", "ambiguous"

_ARTICLES = ("the", "a", "an")
_ROMAN = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10"}
_NOISE = re.compile(
    r"\((?:disk|disc|side|tape|part)\s+[^)]*\)|\bv\d+(?:\.\d+)*\b|\bdisk\s+\d+(?:\s+of\s+\d+)?\b|\bside\s+[ab]\b",
    re.I)
_TRAILING_ARTICLE = re.compile(r"^(?P<main>.+),\s*(?P<article>the|a|an)(?P<rest>\s+[^,]+)?$", re.I)
_NON_WORD = re.compile(r"[^a-z0-9 ]+")


def _strip_diacritics(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def normalise(title: str) -> str:
    s = _strip_diacritics(title).lower().strip()
    s = _NOISE.sub(" ", s)
    m = _TRAILING_ARTICLE.match(s.strip())
    if m:
        s = f"{m.group('article')}{m.group('rest') or ''} {m.group('main')}"
    s = s.replace("&", " and ")
    s = s.replace("'", "")
    s = _NON_WORD.sub(" ", s)
    words = [_ROMAN.get(w, w) for w in s.split()]
    while words and words[0] in _ARTICLES:
        words = words[1:]
    words = [w for w in words if w not in _ARTICLES]
    return " ".join(words)


def _features(norm: str) -> list[str]:
    tokens = norm.split()
    feats = list(tokens)
    for t in tokens:
        padded = f" {t} "
        feats.extend(padded[i:i + 2] for i in range(len(padded) - 1))
    return feats


def score(a: str, b: str) -> float:
    na, nb = normalise(a), normalise(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    fa, fb = _features(na), _features(nb)
    counts: dict[str, int] = {}
    for f in fa:
        counts[f] = counts.get(f, 0) + 1
    overlap = 0
    for f in fb:
        if counts.get(f, 0) > 0:
            counts[f] -= 1
            overlap += 1
    return round(2 * overlap / (len(fa) + len(fb)), 4)


@dataclass(frozen=True)
class Result:
    kind: str
    candidate: Optional[str]
    score: float
    top: list[tuple[str, float]] = field(default_factory=list)


def best(query: str, candidates: Iterable[str], threshold: float = THRESHOLD) -> Result:
    ranked = sorted(((c, score(query, c)) for c in candidates), key=lambda t: (-t[1], t[0]))
    top = ranked[:3]
    if not ranked:
        return Result(NO_MATCH, None, 0.0, [])
    first = ranked[0]
    if first[1] < threshold:
        return Result(NO_MATCH, None, first[1], top)
    if len(ranked) > 1 and ranked[1][1] == first[1]:
        return Result(AMBIGUOUS, None, first[1], top)
    return Result(MATCH, first[0], first[1], top)


def ascii_fold(s: str) -> str:
    """Diacritics stripped and anything non-ASCII replaced by '?', for frontends that render ASCII only."""
    return _strip_diacritics(s).encode("ascii", "replace").decode("ascii")
