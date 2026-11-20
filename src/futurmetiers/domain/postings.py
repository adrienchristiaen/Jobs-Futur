"""Pouls des offres d'emploi : écart entre catégories exposées et moins exposées à l'IA."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Iterable, Mapping
from statistics import mean, median

MIN_MONTHS = 6  # sur les 12 derniers mois (pré-enregistré)


def monthly_means(rows: Iterable[tuple[str, float]]) -> dict[str, float]:
    by_month: dict[str, list[float]] = defaultdict(list)
    for day, value in rows:
        by_month[day[:7]].append(value)
    return {m: mean(v) for m, v in sorted(by_month.items())}


def category_exposure(
    mapping: Mapping[str, list[str]], exposure: Mapping[str, float]
) -> dict[str, float]:
    out = {}
    for cat, families in mapping.items():
        known = [exposure[f] for f in families if f in exposure]
        if known:
            out[cat] = mean(known)
    return out


def change_since(series: Mapping[str, float], reference: str) -> float:
    last = max(series)
    return series[last] / series[reference] - 1


def _previous_year(month: str) -> str:
    return f"{int(month[:4]) - 1}{month[4:]}"


def gap_series(
    series: Mapping[str, Mapping[str, float]], exposure: Mapping[str, float]
) -> dict[str, float]:
    cats = [c for c in series if c in exposure]
    cut = median(exposure[c] for c in cats)
    high = [c for c in cats if exposure[c] > cut]
    low = [c for c in cats if exposure[c] <= cut]
    common = set.intersection(*(set(series[c]) for c in cats))
    gaps = {}
    for m in sorted(common):
        before = _previous_year(m)
        if before not in common:
            continue

        def growth(group: list[str], m: str = m, before: str = before) -> float:
            return mean(math.log(series[c][m] / series[c][before]) for c in group)

        gaps[m] = growth(high) - growth(low)
    return gaps


def read_gap(gaps: Mapping[str, float], pre: tuple[str, str]) -> dict[str, object]:
    pre_values = [v for m, v in gaps.items() if pre[0] <= m <= pre[1]]
    low, high = min(pre_values), max(pre_values)
    recent = [gaps[m] for m in sorted(gaps)[-12:]]
    below = sum(v < low for v in recent)
    above = sum(v > high for v in recent)
    verdict = "signal" if below >= MIN_MONTHS else "inverse" if above >= MIN_MONTHS else "aucun"
    return {
        "verdict": verdict,
        "pre_low": low,
        "pre_high": high,
        "last": recent[-1],
        "last_month": max(gaps),
        "months_below": below,
        "months_above": above,
    }
