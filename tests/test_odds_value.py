import unittest
from datetime import datetime, timedelta

import numpy as np

from odds_value.evaluation import closing_line_value, cluster_bootstrap, shuffled_target_control, walk_forward
from odds_value.matching import Event, match_events, normalise
from odds_value.pricing import consensus, devig, expected_value, suggest_stake

NOON = datetime(2026, 1, 1, 12)


class Pricing(unittest.TestCase):
    def test_probabilities_sum_to_one_and_keep_order(self):
        probs = devig([1.80, 3.60, 4.50])
        self.assertAlmostEqual(sum(probs), 1, places=9)
        self.assertEqual(sorted(probs, reverse=True), probs)

    def test_outsiders_carry_more_of_the_margin_than_with_plain_rescaling(self):
        odds = [1.20, 5.0]  # adds up to 103.3%, so there is a margin to remove
        rescaled = (1 / odds[1]) / sum(1 / o for o in odds)
        self.assertLess(devig(odds)[1], rescaled)

    def test_fair_odds_without_margin_stay_the_same(self):
        for got, want in zip(devig([2.0, 4.0, 4.0]), [0.5, 0.25, 0.25], strict=True):
            self.assertAlmostEqual(got, want, places=6)

    def test_impossible_odds_are_rejected(self):
        with self.assertRaises(ValueError):
            devig([1.0, 3.0])

    def test_judged_bookmaker_is_left_out(self):
        quotes = {"a": [2.0, 2.0], "b": [2.0, 2.0], "wrong": [5.0, 1.2]}
        self.assertAlmostEqual(consensus(quotes, leave_out="wrong")[0], 0.5)
        self.assertIsNone(consensus({"only": [2.0, 2.0]}, leave_out="only"))

    def test_tax_turns_a_small_edge_into_a_loss(self):
        self.assertGreater(expected_value(0.52, 2.0), 0)
        self.assertLess(expected_value(0.52, 2.0, tax=0.12), 0)

    def test_stake_limits(self):
        kw = dict(tax=0.0, bankroll=1000, kelly_fraction=0.5, max_stake=10)
        self.assertEqual(suggest_stake(0.4, 2.0, **kw), 0)
        self.assertEqual(suggest_stake(0.9, 2.0, confidence=5, **kw), 10)
        self.assertEqual(suggest_stake(0.9, 5.0, full_stake_odds=2.0, **kw), 4)


class Matching(unittest.TestCase):
    def test_accents_and_club_prefixes(self):
        self.assertEqual(normalise("ŁKS Łódź"), "lks lodz")
        self.assertEqual(normalise("FC København"), "kobenhavn")
        self.assertEqual(normalise("AC"), "ac")

    def test_swapped_teams_are_flagged(self):
        pairs = match_events([Event("Legia Warszawa", "Lech Poznań", NOON)], [Event("Lech Poznan", "Legia Warszawa", NOON)])
        self.assertTrue(pairs[0].mirrored)

    def test_one_similar_team_is_not_enough(self):
        self.assertEqual(match_events([Event("Arsenal", "Chelsea", NOON)], [Event("Arsenal", "Everton", NOON)]), [])

    def test_different_kick_off_is_a_different_match(self):
        a = Event("Arsenal", "Chelsea", NOON)
        self.assertEqual(match_events([a], [Event("Arsenal", "Chelsea", NOON + timedelta(days=1))]), [])

    def test_every_event_is_used_once(self):
        a = Event("Arsenal", "Chelsea", NOON)
        self.assertEqual(len(match_events([a, a], [a])), 1)


class Evaluation(unittest.TestCase):
    def test_clv(self):
        self.assertAlmostEqual(closing_line_value(2.2, 0.5), 0.10)
        self.assertAlmostEqual(closing_line_value(2.2, 0.5, tax=0.1), -0.01)

    def test_bets_on_one_match_widen_the_interval(self):
        rng = np.random.default_rng(0)
        per_match = np.repeat(rng.normal(0, 1, 100), 5)
        _, lo, hi = cluster_bootstrap(per_match, np.repeat(np.arange(100), 5))
        _, lo_naive, hi_naive = cluster_bootstrap(per_match, np.arange(500))
        self.assertGreater(hi - lo, 1.5 * (hi_naive - lo_naive))

    def test_training_never_sees_the_future(self):
        starts = np.random.default_rng(0).permutation(200).astype(float)
        folds = list(walk_forward(starts, folds=4, gap=3))
        self.assertEqual(len(folds), 4)
        for train, test in folds:
            self.assertLess(starts[train].max(), starts[test].min() - 3 + 1e-9)
        tested = np.concatenate([test for _, test in folds])
        self.assertEqual(len(tested), len(set(tested)))

    def test_control_separates_signal_from_noise(self):
        rng = np.random.default_rng(0)
        x = rng.normal(size=400)
        score = lambda y: abs(np.corrcoef(x, y)[0, 1])  # noqa: E731
        self.assertTrue(shuffled_target_control(score, x + rng.normal(size=400)).passed)
        self.assertFalse(shuffled_target_control(score, np.sin(np.arange(400) * 7.0), rounds=30).passed)


if __name__ == "__main__":
    unittest.main()
