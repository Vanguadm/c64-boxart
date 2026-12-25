"""adapters/sources/fetcher.py: the one place HTTP happens. Policy-gated, robots-aware, rate-limited, injectable."""

import unittest

from adapters.sources import fetcher as fx
from core.ontology import Source
from core.taxonomy import LicenceClass, SourceTrust


def source(**over):
    base = dict(name="libretro-thumbnails", hosts=("api.github.com", "raw.githubusercontent.com"),
                trust=SourceTrust.COMMUNITY, licence_default=LicenceClass.FAIR_USE_GREY, honours_robots=True,
                min_interval_s=1.0, needs_credentials=False, robots_exempt_hosts=("api.github.com",))
    base.update(over)
    return Source(**base)


class FakeTransport:
    """Stands in for urllib: url -> (status, mime, body). Records every request."""
    def __init__(self, pages: dict):
        self.pages, self.calls = pages, []

    def get(self, url, headers):
        self.calls.append((url, headers))
        if url not in self.pages:
            return 404, "text/plain", b"not found"
        status, mime, body = self.pages[url]
        return status, mime, body


class FakeClock:
    def __init__(self): self.t, self.slept = 1000.0, []
    def now(self): return self.t
    def sleep(self, s): self.slept.append(s); self.t += s


ROBOTS_ALLOW = (200, "text/plain", b"User-agent: *\nAllow: /\n")
ROBOTS_DENY_RAW = (200, "text/plain", b"User-agent: *\nDisallow: /\n")


class Gate(unittest.TestCase):
    def setUp(self):
        self.t = FakeTransport({
            "https://raw.githubusercontent.com/robots.txt": ROBOTS_ALLOW,
            "https://raw.githubusercontent.com/x/Elite.png": (200, "image/png", b"\x89PNG"),
            "https://api.github.com/repos/x/contents/y": (200, "application/json", b"[]"),
        })
        self.clock = FakeClock()
        self.f = fx.Fetcher(transport=self.t, clock=self.clock, user_agent="c64-boxart-test/0")

    def test_fetch_returns_bytes_and_mime_and_sends_the_user_agent(self):
        body, mime = self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        self.assertEqual((body, mime), (b"\x89PNG", "image/png"))
        self.assertEqual(self.t.calls[-1][1]["User-Agent"], "c64-boxart-test/0")

    def test_robots_is_read_once_per_host_and_honoured(self):
        self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        robots_calls = [c for c in self.t.calls if c[0].endswith("/robots.txt")]
        self.assertEqual(len(robots_calls), 1)

    def test_robots_disallow_refuses_with_reason(self):
        self.t.pages["https://raw.githubusercontent.com/robots.txt"] = ROBOTS_DENY_RAW
        with self.assertRaises(fx.FetchRefused) as c:
            self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        self.assertIn("robots", str(c.exception))

    def test_robots_exempt_api_host_skips_robots(self):
        self.f.get(source(), "https://api.github.com/repos/x/contents/y")
        self.assertFalse(any(c[0] == "https://api.github.com/robots.txt" for c in self.t.calls))

    def test_missing_robots_file_means_allowed(self):
        del self.t.pages["https://raw.githubusercontent.com/robots.txt"]
        body, _ = self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        self.assertEqual(body, b"\x89PNG")

    def test_rate_limit_sleeps_the_remaining_interval_per_source(self):
        self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        self.clock.t += 0.25
        self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        self.assertEqual(len(self.clock.slept), 1)
        self.assertAlmostEqual(self.clock.slept[0], 0.75, places=3)

    def test_host_outside_source_allowlist_is_refused_before_any_request(self):
        with self.assertRaises(fx.FetchRefused) as c:
            self.f.get(source(), "https://evil.example/Elite.png")
        self.assertIn("host", str(c.exception))
        self.assertEqual(self.t.calls, [])

    def test_denied_host_is_refused_even_when_listed(self):
        with self.assertRaises(fx.FetchRefused) as c:
            self.f.get(source(hosts=("gb64.com",)), "https://gb64.com/game.php?id=1")
        self.assertIn("excluded", str(c.exception))

    def test_byo_source_without_credentials_is_refused(self):
        s = source(name="screenscraper", hosts=("screenscraper.fr",), trust=SourceTrust.BYO, needs_credentials=True)
        with self.assertRaises(fx.FetchRefused) as c:
            self.f.get(s, "https://api.screenscraper.fr/x")
        self.assertIn("credentials", str(c.exception))
        f2 = fx.Fetcher(transport=self.t, clock=self.clock, user_agent="t", credentials={"screenscraper": {"k": "v"}})
        self.t.pages["https://api.screenscraper.fr/x"] = (200, "application/json", b"{}")
        self.t.pages["https://api.screenscraper.fr/robots.txt"] = ROBOTS_ALLOW
        self.assertEqual(f2.get(s, "https://api.screenscraper.fr/x")[0], b"{}")

    def test_http_error_is_a_fetch_error_with_status(self):
        with self.assertRaises(fx.FetchError) as c:
            self.f.get(source(), "https://raw.githubusercontent.com/x/missing.png")
        self.assertEqual(c.exception.status, 404)

    def test_get_json_parses(self):
        self.assertEqual(self.f.get_json(source(), "https://api.github.com/repos/x/contents/y"), [])


if __name__ == "__main__":
    unittest.main()


class UserAgentPolicy(unittest.TestCase):
    """kb/docs/domain/04: Wikimedia requires an informative User-Agent with contact info, never a generic one, and
    asks automated agents to include "bot"."""

    def test_default_user_agent_is_descriptive_with_contact_and_bot(self):
        ua = fx.DEFAULT_USER_AGENT
        self.assertTrue(ua.lower().startswith("c64-boxart"))
        self.assertIn("bot", ua.lower())
        self.assertIn("https://", ua)  # contact
        for generic in ("python-urllib", "python-requests", "curl", "lwp"):
            self.assertFalse(ua.lower().startswith(generic), ua)


class RobotsAvailability(unittest.TestCase):
    """kb/docs/domain/08 (RFC 9309): robots.txt unavailable (4xx) means any resource may be accessed; unreachable
    (5xx or network error) means complete disallow."""

    def setUp(self):
        self.t = FakeTransport({"https://raw.githubusercontent.com/x/Elite.png": (200, "image/png", b"\x89PNG")})
        self.f = fx.Fetcher(transport=self.t, clock=FakeClock(), user_agent="t")

    def test_404_robots_means_allowed(self):
        self.t.pages["https://raw.githubusercontent.com/robots.txt"] = (404, "text/plain", b"")
        self.assertEqual(self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")[0], b"\x89PNG")

    def test_5xx_robots_means_complete_disallow(self):
        self.t.pages["https://raw.githubusercontent.com/robots.txt"] = (503, "text/plain", b"")
        with self.assertRaises(fx.FetchRefused) as c:
            self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
        self.assertIn("robots", str(c.exception))

    def test_network_error_on_robots_means_complete_disallow(self):
        self.t.pages["https://raw.githubusercontent.com/robots.txt"] = (0, "", b"timed out")
        with self.assertRaises(fx.FetchRefused):
            self.f.get(source(), "https://raw.githubusercontent.com/x/Elite.png")
