"""End-to-end demo on a synthetic market: value detection, closing line validation and a permutation-tested model.

    python demo.py

All data is simulated. Margins, tax and thresholds are illustrative and differ from the production configuration.
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

from odds_value.evaluation import closing_line_value, cluster_bootstrap, shuffled_target_control, walk_forward
from odds_value.pricing import consensus, expected_value, suggest_stake

MATCHES, BOOKS, TAX, MIN_EV = 3000, 7, 0.05, 0.02
rng = np.random.default_rng(1)


def quote(prob: np.ndarray, noise: float, margin: float) -> list[float]:
    """A bookmaker's odds: its own opinion about the probabilities plus a margin."""
    logits = np.log(prob) + rng.normal(0, noise, len(prob))
    opinion = np.exp(logits) / np.exp(logits).sum()
    return [max(1.01, 1 / (p * (1 + margin))) for p in opinion]


def simulate() -> list[dict]:
    bets = []
    for match in range(MATCHES):
        old = rng.dirichlet([6, 4, 5])                    # prior shared by the whole market
        news = np.exp(np.log(old) + rng.normal(0, 0.16, 3))
        true = news / news.sum()                          # probabilities after the news
        quotes = {}
        for b in range(BOOKS):
            slow = rng.random() < 0.25                    # this bookmaker has not repriced yet
            quotes[f"book{b}"] = quote(old if slow else true, 0.05, 0.05)
        closing = consensus({f"c{b}": quote(true, 0.02, 0.05) for b in range(BOOKS)})
        for book, odds in quotes.items():
            fair = consensus(quotes, leave_out=book)
            others = np.array([[1 / o for o in q] for name, q in quotes.items() if name != book])
            for side in range(3):
                ev = expected_value(fair[side], odds[side], TAX)
                if ev >= MIN_EV:
                    bets.append({"match": match, "ev": ev, "odds": odds[side], "spread": others[:, side].std(),
                                 "prob": fair[side], "clv": closing_line_value(odds[side], closing[side], TAX)})
    return bets


def main() -> None:
    bets = simulate()
    clv = np.array([b["clv"] for b in bets])
    matches = np.array([b["match"] for b in bets])
    stakes = [suggest_stake(b["prob"], b["odds"], TAX, bankroll=1000, kelly_fraction=0.1, max_stake=10) for b in bets]
    print(f"signals            {len(bets):,} value bets on {len(set(matches)):,} of {MATCHES:,} fixtures, average stake {np.mean(stakes):.2f}")
    print(f"expected value     {np.mean([b['ev'] for b in bets]):+.1%} at detection")
    mean, low, high = cluster_bootstrap(clv, matches)
    print(f"closing line value {mean:+.1%} (90% CI {low:+.1%} to {high:+.1%}, bootstrap by fixture)")

    features = np.array([[b["ev"], b["odds"], b["spread"]] for b in bets])
    target = (clv > 0).astype(int)
    train, test = list(walk_forward(matches, folds=1))[0]

    def train_and_score(answers: np.ndarray) -> float:
        model = HistGradientBoostingClassifier(max_iter=60, learning_rate=0.05, max_leaf_nodes=7, random_state=0)
        model.fit(features[train], answers)
        return roc_auc_score(target[test], model.predict_proba(features[test])[:, 1])

    control = shuffled_target_control(train_and_score, target[train])
    print(f"model              AUC {control.real:.3f} on later fixtures")
    print(f"permutation test   {'passed' if control.passed else 'FAILED'}, shuffled targets reach {control.shuffled_mean:.3f} on average, "
          f"{control.shuffled_max:.3f} at best")


if __name__ == "__main__":
    main()
