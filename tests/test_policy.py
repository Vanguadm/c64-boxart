"""core/policy.py: the fetch and export gates. Owner's licence rule (2026-12-24): local use vs redistribution."""

import unittest

from core import policy as pol
from core.ontology import Asset, Source
from core.taxonomy import AssetKind, ExportTarget, LicenceClass, SourceTrust

REDISTRIBUTABLE = {LicenceClass.PUBLIC_DOMAIN, LicenceClass.CC0, LicenceClass.CC_BY, LicenceClass.CC_BY_SA}
LOCAL_ONLY = {LicenceClass.CC_BY_NC, LicenceClass.CC_BY_NC_SA, LicenceClass.FAIR_USE_GREY,
              LicenceClass.PERSONAL_NONCOMMERCIAL, LicenceClass.ALL_RIGHTS_RESERVED}


def asset(licence=LicenceClass.FAIR_USE_GREY, kind=AssetKind.BOX_FRONT):
    return Asset(sha256="a" * 64, kind=kind, game_id="game:elite", depicts_release_id=None,
                 source_name="libretro-thumbnails", url="https://raw.githubusercontent.com/x/Elite.png",
                 retrieved_at="2026-12-24", licence=licence, attribution="", width=1, height=1, mime="image/png")


def source(**over):
    base = dict(name="libretro-thumbnails", hosts=("raw.githubusercontent.com", "github.com"),
                trust=SourceTrust.COMMUNITY, licence_default=LicenceClass.FAIR_USE_GREY,
                honours_robots=True, min_interval_s=1.0, needs_credentials=False)
    base.update(over)
    return Source(**base)


class Export(unittest.TestCase):
    def test_unknown_is_refused_everywhere(self):
        for target in ExportTarget:
            for mode in (pol.LOCAL, pol.PACK):
                d = pol.may_export(asset(LicenceClass.UNKNOWN), target, mode)
                self.assertFalse(d.allowed, (target, mode))
                self.assertIn("unknown", d.reason)

    def test_local_export_allows_every_named_licence_with_a_notice(self):
        for lc in REDISTRIBUTABLE | LOCAL_ONLY:
            d = pol.may_export(asset(lc), ExportTarget.RETROARCH, pol.LOCAL)
            self.assertTrue(d.allowed, lc)
            self.assertTrue(d.notice, lc)  # every local export writes NOTICE.md

    def test_pack_allows_only_redistributable(self):
        for lc in REDISTRIBUTABLE:
            self.assertTrue(pol.may_export(asset(lc), ExportTarget.PLAIN_TREE, pol.PACK).allowed, lc)
        for lc in LOCAL_ONLY:
            d = pol.may_export(asset(lc), ExportTarget.PLAIN_TREE, pol.PACK)
            self.assertFalse(d.allowed, lc)
            self.assertIn("redistributable", d.reason)

    def test_pack_is_only_a_plain_tree_thing(self):
        for target in (ExportTarget.RETROARCH, ExportTarget.LAUNCHBOX, ExportTarget.EMULATIONSTATION):
            d = pol.may_export(asset(LicenceClass.CC0), target, pol.PACK)
            self.assertFalse(d.allowed, target)

    def test_asset_kind_without_a_slot_is_refused(self):
        d = pol.may_export(asset(LicenceClass.CC0, AssetKind.BOX_BACK), ExportTarget.RETROARCH, pol.LOCAL)
        self.assertFalse(d.allowed)
        self.assertIn("slot", d.reason)

    def test_attribution_required_classes_flag_attribution(self):
        self.assertTrue(pol.may_export(asset(LicenceClass.CC_BY), ExportTarget.PLAIN_TREE, pol.PACK).attribution)
        self.assertFalse(pol.may_export(asset(LicenceClass.CC0), ExportTarget.PLAIN_TREE, pol.PACK).attribution)

    def test_unknown_mode_is_an_error(self):
        with self.assertRaises(pol.PolicyError):
            pol.may_export(asset(), ExportTarget.PLAIN_TREE, "share")


class Fetch(unittest.TestCase):
    def test_allowed_when_host_robots_interval_and_credentials_are_fine(self):
        d = pol.may_fetch(source(), "https://raw.githubusercontent.com/x/y.png", robots_allows=True,
                          credentials_present=False, seconds_since_last=5.0)
        self.assertTrue(d.allowed)

    def test_host_outside_the_source_allowlist(self):
        d = pol.may_fetch(source(), "https://evil.example/y.png", True, False, 5.0)
        self.assertFalse(d.allowed)
        self.assertIn("host", d.reason)

    def test_subdomain_of_an_allowed_host_is_allowed(self):
        d = pol.may_fetch(source(hosts=("wikimedia.org",)), "https://upload.wikimedia.org/a.png", True, False, 5.0)
        self.assertTrue(d.allowed)

    def test_plain_http_is_refused(self):
        d = pol.may_fetch(source(), "http://raw.githubusercontent.com/x/y.png", True, False, 5.0)
        self.assertFalse(d.allowed)

    def test_robots_disallow_wins_when_the_source_honours_robots(self):
        d = pol.may_fetch(source(), "https://raw.githubusercontent.com/x/y.png", robots_allows=False,
                          credentials_present=False, seconds_since_last=5.0)
        self.assertFalse(d.allowed)
        self.assertIn("robots", d.reason)

    def test_rate_limit_window(self):
        d = pol.may_fetch(source(min_interval_s=2.0), "https://github.com/x", True, False, seconds_since_last=0.5)
        self.assertFalse(d.allowed)
        self.assertIn("rate", d.reason)
        self.assertAlmostEqual(d.wait_s, 1.5, places=3)
        self.assertTrue(pol.may_fetch(source(min_interval_s=2.0), "https://github.com/x", True, False, None).allowed)

    def test_byo_source_without_credentials_is_refused(self):
        s = source(name="screenscraper", hosts=("screenscraper.fr",), trust=SourceTrust.BYO, needs_credentials=True)
        d = pol.may_fetch(s, "https://api.screenscraper.fr/x", True, credentials_present=False, seconds_since_last=None)
        self.assertFalse(d.allowed)
        self.assertIn("credentials", d.reason)
        self.assertTrue(pol.may_fetch(s, "https://api.screenscraper.fr/x", True, True, None).allowed)

    def test_denied_hosts_are_refused_even_if_a_source_lists_them(self):
        s = source(name="rogue", hosts=("gb64.com",))
        d = pol.may_fetch(s, "https://gb64.com/game.php?id=1", True, False, None)
        self.assertFalse(d.allowed)
        self.assertIn("excluded", d.reason)


if __name__ == "__main__":
    unittest.main()
