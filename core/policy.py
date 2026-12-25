"""The two gates: may_fetch (before any network call) and may_export (before any file leaves the store).

Owner's licence rule (2026-12-24): `unknown` never exports. Every other named licence may be exported
into the user's OWN frontends (`LOCAL`), and every local export writes a NOTICE listing each asset's
source and licence. Only redistributable classes may enter a shareable pack (`PACK`), which is
always a plain tree. Decisions are structured so a refusal is printed, never swallowed.
"""

from __future__ import annotations

import urllib.parse
from dataclasses import dataclass
from typing import Optional

from core.ontology import Asset, Source
from core.taxonomy import EXPORT_TARGETS_FOR, LICENCES, ExportTarget, LicenceClass

LOCAL, PACK = "local", "pack"
MODES = (LOCAL, PACK)

# Excluded by owner decision 2026-12-24. Mirrors tools/check_sources.DENIED_HOSTS; a Source that lists
# one of these is refused at fetch time regardless of its own allowlist.
DENIED_HOSTS = frozenset({"gb64.com", "gamebase64.com", "lemon64.com"})


class PolicyError(ValueError):
    pass


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str = ""
    notice: bool = False       # export must write NOTICE.md
    attribution: bool = False  # licence requires attribution text per asset
    wait_s: float = 0.0        # fetch: seconds to wait before retrying


def may_export(asset: Asset, target: ExportTarget, mode: str) -> Decision:
    if mode not in MODES:
        raise PolicyError(f"unknown export mode {mode!r}; expected one of {MODES}")
    terms = LICENCES[asset.licence]
    if asset.licence is LicenceClass.UNKNOWN:
        return Decision(False, "licence unknown: nothing with an unknown licence is exported")
    if target not in EXPORT_TARGETS_FOR[asset.kind]:
        return Decision(False, f"{target.value} has no slot for asset kind {asset.kind.value}")
    if mode == PACK:
        if target is not ExportTarget.PLAIN_TREE:
            return Decision(False, "a pack is always a plain tree; frontends are local use")
        if not terms.redistributable:
            return Decision(False, f"{asset.licence.value} is not redistributable: local use only")
        return Decision(True, "pack", notice=True, attribution=terms.attribution_required)
    return Decision(True, "local", notice=True, attribution=terms.attribution_required)


def _host(url: str) -> str:
    h = urllib.parse.urlsplit(url).hostname or ""
    return h[4:] if h.startswith("www.") else h


def _matches(host: str, hosts) -> bool:
    return any(host == a or host.endswith("." + a) for a in hosts)


def may_fetch(source: Source, url: str, robots_allows: bool, credentials_present: bool,
              seconds_since_last: Optional[float]) -> Decision:
    if not url.startswith("https://"):
        return Decision(False, f"only https is fetched: {url!r}")
    host = _host(url)
    if _matches(host, DENIED_HOSTS):
        return Decision(False, f"host {host} is excluded by owner decision (2026-12-24)")
    if not _matches(host, source.hosts):
        return Decision(False, f"host {host} is not in the allowlist of source {source.name!r}")
    if source.needs_credentials and not credentials_present:
        return Decision(False, f"source {source.name!r} needs credentials and none are present")
    if source.honours_robots and not robots_allows:
        return Decision(False, f"robots.txt disallows {url}")
    if seconds_since_last is not None and seconds_since_last < source.min_interval_s:
        wait = round(source.min_interval_s - seconds_since_last, 6)
        return Decision(False, f"rate limit: {source.name!r} wants {source.min_interval_s}s between requests", wait_s=wait)
    return Decision(True, "ok")
