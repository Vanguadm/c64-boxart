"""The one place HTTP happens. Every request passes core.policy.may_fetch first.

Fetcher(transport, clock, user_agent, credentials): transport and clock are injectable so tests never
touch the network. robots.txt is read once per host (urllib.robotparser) unless the host is in the
source's robots_exempt_hosts; the per-source minimum interval is enforced by sleeping the remainder.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from typing import Optional

from core import policy
from core.ontology import Source

# Wikimedia User-Agent policy (kb/docs/domain/04): <client>/<version> (<contact>) <library>/<version>, include "bot",
# never a bare generic agent such as python-urllib or curl.
DEFAULT_USER_AGENT = "c64-boxart-bot/0.1 (+https://github.com/Vanguadm/c64-boxart; box-art tool) python-urllib/3.12"


class FetchRefused(RuntimeError):
    """Policy said no. The message carries the structured reason."""


class FetchError(RuntimeError):
    def __init__(self, url: str, status: int, detail: str = ""):
        super().__init__(f"HTTP {status} for {url} {detail}".rstrip())
        self.url, self.status = url, status


class UrllibTransport:
    """Real HTTP via urllib with the Windows-store CA bundle (tools.tls)."""

    def __init__(self, timeout: int = 60):
        from tools import tls
        self.ctx, self.timeout = tls.ssl_context(), timeout

    def get(self, url: str, headers: dict) -> tuple[int, str, bytes]:
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout, context=self.ctx) as r:
                return r.status, r.headers.get_content_type(), r.read()
        except urllib.error.HTTPError as exc:
            return exc.code, "", b""
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return 0, "", str(exc).encode("utf-8", "replace")


class SystemClock:
    def now(self) -> float:
        return time.monotonic()

    def sleep(self, s: float) -> None:
        time.sleep(s)


class Fetcher:
    def __init__(self, transport=None, clock=None, user_agent: str = DEFAULT_USER_AGENT,
                 credentials: Optional[dict] = None):
        self.transport = transport or UrllibTransport()
        self.clock = clock or SystemClock()
        self.user_agent = user_agent
        self.credentials = credentials or {}
        self._robots: dict[str, Optional[urllib.robotparser.RobotFileParser]] = {}
        self._last: dict[str, float] = {}

    # -- robots -------------------------------------------------------------------------------
    def _robots_allows(self, source: Source, url: str) -> bool:
        parts = urllib.parse.urlsplit(url)
        host = parts.hostname or ""
        if any(host == h or host.endswith("." + h) for h in source.robots_exempt_hosts):
            return True
        if host not in self._robots:
            status, _, body = self.transport.get(f"{parts.scheme}://{parts.netloc}/robots.txt",
                                                 {"User-Agent": self.user_agent})
            if status == 200:  # RFC 9309: follow the parseable rules
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(body.decode("utf-8", "replace").splitlines())
                self._robots[host] = rp
            elif 400 <= status <= 499:  # unavailable: the crawler MAY access any resource
                self._robots[host] = None
            else:  # 5xx or network error: undefined robots.txt means complete disallow (RFC 9309)
                rp = urllib.robotparser.RobotFileParser()
                rp.parse(["User-agent: *", "Disallow: /"])
                self._robots[host] = rp
        rp = self._robots[host]
        return True if rp is None else rp.can_fetch(self.user_agent, url)

    # -- the gate ------------------------------------------------------------------------------
    def _gate(self, source: Source, url: str) -> None:
        since = None
        if source.name in self._last:
            since = self.clock.now() - self._last[source.name]
        # host, scheme, denial and credentials are decided before robots.txt is even read
        pre = policy.may_fetch(source, url, robots_allows=True,
                               credentials_present=source.name in self.credentials, seconds_since_last=None)
        if not pre.allowed:
            raise FetchRefused(pre.reason)
        robots_ok = self._robots_allows(source, url) if source.honours_robots else True
        d = policy.may_fetch(source, url, robots_allows=robots_ok,
                             credentials_present=source.name in self.credentials, seconds_since_last=since)
        if not d.allowed and d.wait_s > 0:
            self.clock.sleep(d.wait_s)
            d = policy.may_fetch(source, url, robots_allows=robots_ok,
                                 credentials_present=source.name in self.credentials, seconds_since_last=None)
        if not d.allowed:
            raise FetchRefused(d.reason)

    def get(self, source: Source, url: str, accept: str = "*/*") -> tuple[bytes, str]:
        self._gate(source, url)
        status, mime, body = self.transport.get(url, {"User-Agent": self.user_agent, "Accept": accept})
        self._last[source.name] = self.clock.now()
        if status != 200:
            raise FetchError(url, status, body[:120].decode("utf-8", "replace") if status == 0 else "")
        return body, mime

    def get_json(self, source: Source, url: str, accept: str = "application/json"):
        body, _ = self.get(source, url, accept)
        return json.loads(body.decode("utf-8"))
