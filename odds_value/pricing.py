"""Pricing core: margin removal, leave-one-out consensus, expected value net of tax and fractional Kelly sizing."""
from __future__ import annotations

from functools import lru_cache
from statistics import median


def devig(odds: list[float]) -> list[float]:
    """Power-method de-vigging: p_i = (1 / odds_i) ** k, with k solved by bisection so that the probabilities sum to 1.

    Unlike proportional rescaling, it models the favourite-longshot bias: outsiders carry a larger share of the margin.
    """
    return list(_devig(tuple(odds)))


@lru_cache(maxsize=200_000)  # most quotes are unchanged between scans, so hits dominate
def _devig(odds: tuple[float, ...]) -> tuple[float, ...]:
    if any(o <= 1 for o in odds):
        raise ValueError("decimal odds must be greater than 1")
    implied = [1 / o for o in odds]
    low, high = 0.2, 5.0
    for _ in range(100):
        k = (low + high) / 2
        if k in (low, high):  # converged to floating-point precision
            break
        if sum(q**k for q in implied) > 1:
            low = k
        else:
            high = k
    probs = [q**low for q in implied]
    total = sum(probs)
    return tuple(p / total for p in probs)


def consensus(quotes: dict[str, list[float]], leave_out: str | None = None) -> list[float] | None:
    """Robust consensus: the renormalised per-outcome median of de-vigged prices.

    `leave_out` excludes the bookmaker under evaluation, which keeps the benchmark independent of the price it judges.
    """
    fair = [devig(odds) for book, odds in quotes.items() if book != leave_out]
    if not fair:
        return None
    mid = [median(column) for column in zip(*fair, strict=True)]
    total = sum(mid)
    return [p / total for p in mid]


def expected_value(prob: float, odds: float, tax: float = 0.0) -> float:
    """Expected return per unit staked, net of a turnover tax levied on the stake."""
    return prob * odds * (1 - tax) - 1


def suggest_stake(prob: float, odds: float, tax: float, *, bankroll: float, kelly_fraction: float, max_stake: float,
                  full_stake_odds: float = 3.0, confidence: float = 1.0) -> float:
    """Fractional Kelly criterion with an odds-dependent cap that limits variance on long shots.

    `confidence` aggregates independent evidence (number of confirming quotes, model score). The cap is applied last, which
    guarantees that no combination of multipliers exceeds `max_stake`.
    """
    net = odds * (1 - tax)
    edge = prob * net - 1
    if edge <= 0:
        return 0.0
    kelly = bankroll * kelly_fraction * edge / (net - 1)
    cap = max_stake * min(1.0, full_stake_odds / odds)
    return round(min(kelly * confidence, cap), 2)
