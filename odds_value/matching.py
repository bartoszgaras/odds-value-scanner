"""Cross-source entity resolution: links the same fixture across feeds with different naming conventions and team order."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta

from rapidfuzz import fuzz

NOISE = {"fc", "cf", "sc", "ac", "afc", "fk", "sk", "ks", "sv", "cd", "club", "de", "the"}
LETTERS = str.maketrans("łøđ", "lod")  # letters without a canonical Unicode decomposition


@dataclass(frozen=True)
class Event:
    home: str
    away: str
    start: datetime


@dataclass(frozen=True)
class Pair:
    left: Event
    right: Event
    score: float
    mirrored: bool  # home and away are swapped in the right-hand feed


def normalise(name: str) -> str:
    text = unicodedata.normalize("NFKD", name.lower().translate(LETTERS))
    text = "".join(c for c in text if not unicodedata.combining(c))
    words = re.findall(r"[a-z0-9]+", text)
    return " ".join(w for w in words if w not in NOISE) or " ".join(words)


def similarity(a: str, b: str) -> float:
    return fuzz.token_sort_ratio(normalise(a), normalise(b))


def match_events(left: list[Event], right: list[Event], *, max_start_diff: timedelta = timedelta(minutes=15),
                 min_score: float = 80) -> list[Pair]:
    """Greedy one-to-one assignment in descending order of similarity, constrained by kick-off time.

    The score of a pair is the weaker of its two team similarities, so both sides must agree. Both orientations are evaluated:
    `mirrored` marks feeds that list the teams in reverse order, which lets the caller realign prices before comparing them.
    """
    found = []
    for i, a in enumerate(left):
        for j, b in enumerate(right):
            if abs(a.start - b.start) > max_start_diff:
                continue
            straight = min(similarity(a.home, b.home), similarity(a.away, b.away))
            swapped = min(similarity(a.home, b.away), similarity(a.away, b.home))
            score = max(straight, swapped)
            if score >= min_score:
                found.append((score, i, j, swapped > straight))
    pairs, used_left, used_right = [], set(), set()
    for score, i, j, mirrored in sorted(found, key=lambda f: (-f[0], f[1], f[2])):
        if i not in used_left and j not in used_right:
            used_left.add(i)
            used_right.add(j)
            pairs.append(Pair(left[i], right[j], score, mirrored))
    return pairs
