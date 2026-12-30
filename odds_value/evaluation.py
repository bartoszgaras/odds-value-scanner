"""Statistical validation toolkit: closing line value, cluster bootstrap, walk-forward splits and permutation control."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

import numpy as np


def closing_line_value(odds: float, closing_prob: float, tax: float = 0.0) -> float:
    """Return implied by the fair closing probability, net of tax.

    The closing price aggregates all information available before kick-off, which makes CLV a low-variance estimator of edge:
    it converges with far fewer observations than realised profit.
    """
    return odds * (1 - tax) * closing_prob - 1


def cluster_bootstrap(values: Sequence[float], clusters: Sequence, *, rounds: int = 2000, level: float = 0.90,
                      seed: int = 7) -> tuple[float, float, float]:
    """Mean with a percentile confidence interval, resampling whole clusters (fixtures) instead of single observations.

    Outcomes within a fixture are correlated. Resampling clusters preserves that dependence and yields valid intervals. The
    implementation works on per-cluster sums, so each round costs O(clusters) and the whole procedure is vectorised.
    """
    values = np.asarray(values, float)
    _, index = np.unique(np.asarray(clusters), return_inverse=True)
    sums, sizes = np.bincount(index, weights=values), np.bincount(index)
    picks = np.random.default_rng(seed).integers(0, len(sizes), (rounds, len(sizes)))
    means = sums[picks].sum(axis=1) / sizes[picks].sum(axis=1)
    low, high = np.quantile(means, [(1 - level) / 2, (1 + level) / 2])
    return float(values.mean()), float(low), float(high)


def walk_forward(starts: Sequence[float], folds: int, *, gap: float = 0.0) -> Iterator[tuple[np.ndarray, np.ndarray]]:
    """Expanding-window splits: training data ends at least `gap` before the test window opens, which rules out look-ahead."""
    starts = np.asarray(starts, float)
    edges = np.quantile(starts, np.linspace(0, 1, folds + 2))
    for k in range(1, folds + 1):
        last = k == folds
        test = (starts >= edges[k]) & ((starts <= edges[k + 1]) if last else (starts < edges[k + 1]))
        yield np.flatnonzero(starts < edges[k] - gap), np.flatnonzero(test)


@dataclass(frozen=True)
class Control:
    real: float
    shuffled_mean: float
    shuffled_max: float

    @property
    def passed(self) -> bool:
        return self.real > self.shuffled_max


def shuffled_target_control(train_and_score: Callable[[np.ndarray], float], target: Sequence, *, rounds: int = 10,
                            seed: int = 7) -> Control:
    """Permutation control: refit the full pipeline on shuffled targets to obtain an empirical null distribution of the score.

    A model passes when its real score exceeds every score reached without any information in the targets.
    """
    target = np.asarray(target)
    rng = np.random.default_rng(seed)
    fake = [train_and_score(rng.permutation(target)) for _ in range(rounds)]
    return Control(train_and_score(target), float(np.mean(fake)), float(np.max(fake)))
