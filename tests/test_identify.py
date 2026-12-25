"""core/identify.py: a parsed ROM name against catalog titles -> Identified | Pending. Pure."""

import unittest

from core import identify as idf
from core import naming
from core.taxonomy import NamingScheme


CATALOG = {  # title -> (game_id, release_id)
    "Elite": ("wd:Q1", "wd:Q1"),
    "Elite Plus": ("wd:Q2", "wd:Q2"),
    "The Last Ninja": ("wd:Q3", "wd:Q3"),
    "Last Ninja 2": ("wd:Q4", "wd:Q4"),
    "Paradroid": ("wd:Q5", "wd:Q5"),
}


class Identify(unittest.TestCase):
    def test_tosec_name_matches_its_catalog_title(self):
        r = idf.identify(naming.parse("Elite (1985)(Firebird).d64"), CATALOG)
        self.assertIsInstance(r, idf.Identified)
        self.assertEqual((r.game_id, r.release_id), ("wd:Q1", "wd:Q1"))
        self.assertEqual(r.title, "Elite")
        self.assertEqual(r.score, 1.0)

    def test_article_and_scheme_differences_do_not_matter(self):
        r = idf.identify(naming.parse("Last Ninja, The (Europe).crt"), CATALOG)
        self.assertIsInstance(r, idf.Identified)
        self.assertEqual(r.game_id, "wd:Q3")

    def test_no_match_is_pending_with_top_candidates_and_the_reason(self):
        r = idf.identify(naming.parse("Uridium (1986)(Hewson).d64"), CATALOG)
        self.assertIsInstance(r, idf.Pending)
        self.assertEqual(r.reason, "no-match")
        self.assertEqual(len(r.top), 3)

    def test_unknown_scheme_still_tries_the_bare_title_but_marks_the_scheme(self):
        r = idf.identify(naming.parse("paradroid.d64"), CATALOG)
        self.assertIsInstance(r, idf.Identified)
        self.assertEqual(r.game_id, "wd:Q5")
        self.assertEqual(r.scheme, NamingScheme.UNKNOWN)

    def test_tie_is_pending_ambiguous(self):
        cat = dict(CATALOG); cat["Last Ninja, The"] = ("wd:Q9", "wd:Q9")
        r = idf.identify(naming.parse("The Last Ninja (Europe).crt"), cat)
        self.assertIsInstance(r, idf.Pending)
        self.assertEqual(r.reason, "ambiguous")

    def test_accepted_overrides_win(self):
        r = idf.identify(naming.parse("Uridium (1986)(Hewson).d64"), CATALOG,
                         accepted={"Uridium (1986)(Hewson).d64": "Paradroid"})
        self.assertIsInstance(r, idf.Identified)
        self.assertEqual(r.game_id, "wd:Q5")
        self.assertEqual(r.how, "accepted")

    def test_accepted_override_naming_an_unknown_title_is_an_error(self):
        with self.assertRaises(idf.IdentifyError):
            idf.identify(naming.parse("x.d64"), CATALOG, accepted={"x.d64": "Not In Catalog"})


if __name__ == "__main__":
    unittest.main()
