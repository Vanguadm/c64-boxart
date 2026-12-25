"""core/match.py: title normalisation and deterministic scoring. Below threshold is NO_MATCH, never the best guess."""

import unittest

from core import match as mt


class Normalise(unittest.TestCase):
    def test_case_punctuation_and_whitespace(self):
        self.assertEqual(mt.normalise("  Elite!  "), "elite")
        self.assertEqual(mt.normalise("Giana Sisters, The Great"), "great giana sisters")

    def test_leading_and_trailing_articles(self):
        self.assertEqual(mt.normalise("The Last Ninja"), "last ninja")
        self.assertEqual(mt.normalise("Last Ninja, The"), "last ninja")
        self.assertEqual(mt.normalise("A Question of Sport"), "question of sport")

    def test_ampersand_and_roman_numerals(self):
        self.assertEqual(mt.normalise("Bard's Tale II: The Destiny Knight"), "bards tale 2 destiny knight")
        self.assertEqual(mt.normalise("Pirates! Gold & Glory"), "pirates gold and glory")
        self.assertEqual(mt.normalise("Last Ninja III"), "last ninja 3")

    def test_diacritics(self):
        self.assertEqual(mt.normalise("Pokémon Café"), "pokemon cafe")

    def test_disk_side_and_version_noise_removed(self):
        self.assertEqual(mt.normalise("Maniac Mansion (Disk 1 of 2)"), "maniac mansion")
        self.assertEqual(mt.normalise("Elite v1.1"), "elite")


class Score(unittest.TestCase):
    def test_identical_after_normalisation_is_1(self):
        self.assertEqual(mt.score("Last Ninja, The", "The Last Ninja"), 1.0)

    def test_order_independent_and_symmetric(self):
        a, b = "Bard's Tale II: The Destiny Knight", "The Bard's Tale 2 - Destiny Knight"
        self.assertEqual(mt.score(a, b), mt.score(b, a))
        self.assertGreater(mt.score(a, b), 0.9)

    def test_sequel_numbers_matter(self):
        self.assertLess(mt.score("Last Ninja 2", "Last Ninja 3"), mt.THRESHOLD)
        self.assertLess(mt.score("Elite", "Elite Plus"), 1.0)

    def test_unrelated_titles_score_low(self):
        self.assertLess(mt.score("Elite", "Paradroid"), 0.2)


class Best(unittest.TestCase):
    CANDIDATES = ["Elite", "Elite Plus", "Paradroid", "Last Ninja, The", "Last Ninja 2", "Last Ninja 3"]

    def test_best_returns_the_winner_with_its_score(self):
        r = mt.best("The Last Ninja", self.CANDIDATES)
        self.assertEqual(r.kind, mt.MATCH)
        self.assertEqual(r.candidate, "Last Ninja, The")
        self.assertEqual(r.score, 1.0)

    def test_below_threshold_is_no_match_and_still_reports_top_candidates(self):
        r = mt.best("Uridium", self.CANDIDATES)
        self.assertEqual(r.kind, mt.NO_MATCH)
        self.assertIsNone(r.candidate)
        self.assertEqual(len(r.top), 3)
        self.assertTrue(all(isinstance(t[1], float) for t in r.top))

    def test_tie_is_ambiguous_not_a_coin_flip(self):
        r = mt.best("Last Ninja", ["Last Ninja, The", "The Last Ninja"])  # two catalog entries, same title
        self.assertEqual(r.kind, mt.AMBIGUOUS)
        self.assertIsNone(r.candidate)
        self.assertEqual({t[0] for t in r.top[:2]}, {"Last Ninja, The", "The Last Ninja"})

    def test_empty_candidates_is_no_match(self):
        r = mt.best("Elite", [])
        self.assertEqual(r.kind, mt.NO_MATCH)
        self.assertEqual(r.top, [])

    def test_threshold_is_explicit_and_strict(self):
        self.assertGreaterEqual(mt.THRESHOLD, 0.85)
        self.assertLessEqual(mt.THRESHOLD, 0.95)


if __name__ == "__main__":
    unittest.main()
