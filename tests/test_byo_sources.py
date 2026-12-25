"""ScreenScraper and TheGamesDB adapters: bring-your-own-credentials. They refuse to exist without them."""

import pathlib
import tempfile
import unittest

from adapters.sources import credentials as cr
from adapters.sources import screenscraper as ss
from adapters.sources import thegamesdb as tg
from adapters.sources.fetcher import Fetcher
from core import ports
from core.taxonomy import SourceTrust
from tests.test_fetcher import FakeClock, FakeTransport


class Credentials(unittest.TestCase):
    def test_env_file_is_parsed_per_source_without_ever_logging_values(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "creds.env"
            p.write_text("# c64-boxart\nSCREENSCRAPER_DEVID=d3v-secret\nSCREENSCRAPER_DEVPASSWORD=pw\nSCREENSCRAPER_USER=u\n"
                         "SCREENSCRAPER_PASSWORD=p\nTHEGAMESDB_APIKEY=key\nUNRELATED=x\n", encoding="utf-8")
            creds = cr.load(p)
        self.assertEqual(set(creds), {"screenscraper", "thegamesdb"})
        self.assertEqual(creds["thegamesdb"], {"apikey": "key"})
        self.assertEqual(set(creds["screenscraper"]), {"devid", "devpassword", "user", "password"})
        self.assertNotIn("d3v-secret", repr(cr.describe(creds)))  # describe() names keys, never values

    def test_missing_file_means_no_credentials(self):
        self.assertEqual(cr.load(pathlib.Path("/nonexistent/creds.env")), {})

    def test_default_path_is_outside_the_repo(self):
        self.assertTrue(str(cr.DEFAULT_PATH).replace("\\", "/").endswith("/.config/c64-boxart/.env"))


class ScreenScraper(unittest.TestCase):
    def test_refuses_to_construct_without_credentials(self):
        with self.assertRaises(cr.CredentialsMissing) as c:
            ss.ScreenScraper(Fetcher(transport=FakeTransport({}), clock=FakeClock(), user_agent="t"), credentials={})
        self.assertIn("screenscraper", str(c.exception))
        self.assertIn("~/.config/c64-boxart/.env", str(c.exception))

    def test_constructs_with_credentials_and_declares_byo(self):
        creds = {"screenscraper": {"devid": "d", "devpassword": "p", "user": "u", "password": "x"}}
        a = ss.ScreenScraper(Fetcher(transport=FakeTransport({}), clock=FakeClock(), user_agent="t", credentials=creds), credentials=creds)
        self.assertIsInstance(a, ports.SourcePort)
        self.assertIs(a.source.trust, SourceTrust.BYO)
        self.assertTrue(a.source.needs_credentials)
        self.assertIn("screenscraper.fr", a.source.hosts)

    def test_partial_credentials_are_missing_credentials(self):
        with self.assertRaises(cr.CredentialsMissing):
            ss.ScreenScraper(Fetcher(transport=FakeTransport({}), clock=FakeClock(), user_agent="t"),
                             credentials={"screenscraper": {"devid": "d"}})


class TheGamesDB(unittest.TestCase):
    def test_refuses_without_apikey(self):
        with self.assertRaises(cr.CredentialsMissing):
            tg.TheGamesDB(Fetcher(transport=FakeTransport({}), clock=FakeClock(), user_agent="t"), credentials={})

    def test_constructs_with_apikey(self):
        creds = {"thegamesdb": {"apikey": "k"}}
        a = tg.TheGamesDB(Fetcher(transport=FakeTransport({}), clock=FakeClock(), user_agent="t", credentials=creds), credentials=creds)
        self.assertIsInstance(a, ports.SourcePort)
        self.assertIs(a.source.trust, SourceTrust.BYO)
        self.assertIn("thegamesdb.net", a.source.hosts)


if __name__ == "__main__":
    unittest.main()


class ScreenScraperTerms(unittest.TestCase):
    """kb/docs/domain/05: data and media are CC BY-NC-SA 4.0; the API is for entirely free software; softname is sent."""

    def test_licence_default_and_softname(self):
        from core.taxonomy import LicenceClass
        self.assertIs(ss.SOURCE.licence_default, LicenceClass.CC_BY_NC_SA)
        self.assertEqual(ss.SOFTNAME, "c64-boxart")
        self.assertIn("api.screenscraper.fr", ss.SOURCE.robots_exempt_hosts)
