"""E. Obecná kombinatorika nad balíčkem (bez herní strategie)."""
from math import comb
from collections import Counter
from .db import CARD_DB


def remaining(known_ids):
    known = set(known_ids)
    return [c for cid, c in CARD_DB.items() if cid not in known]


def draw_probabilities(known_ids):
    rem = remaining(known_ids)
    n = len(rem)
    return {
        "remaining": n,
        "rank": {k: v / n for k, v in Counter(c["rank"] for c in rem).items()},
        "suit": {k: v / n for k, v in Counter(c["suit"] for c in rem).items()},
        "color": {k: v / n for k, v in Counter(c["color"] for c in rem).items()},
    }


def hypergeom_at_least(N, K, n, k):
    """P(alespoň k úspěchů v n tazích bez vracení z N, kde je K úspěchů)."""
    return sum(comb(K, i) * comb(N - K, n - i) for i in range(k, min(K, n) + 1)) / comb(N, n)
