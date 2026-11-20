"""Premiers signaux de l'IA générative chez les jeunes (méthode pré-enregistrée :
docs/preregistration/2026-11-20-signaux-precoces-ia.md)."""

from __future__ import annotations

import math
from collections import defaultdict
from collections.abc import Mapping, Sequence

Cell = tuple[str, str, str]  # (période, groupe d'exposition, tranche d'âge)


def group_exposure(
    counts_isco4: Mapping[str, float], gradients: Mapping[str, int], digits: int = 2
) -> dict[str, float]:
    """Exposition moyenne (0 à 1) de chaque groupe ISCO à `digits` chiffres, pondérée
    par l'emploi."""
    num: dict[str, float] = defaultdict(float)
    den: dict[str, float] = defaultdict(float)
    for code, n in counts_isco4.items():
        group = code[:digits]
        num[group] += n * gradients.get(code, 0) / 4
        den[group] += n
    return {g: num[g] / den[g] for g in den if den[g] > 0}


def tercile_groups(index: Mapping[str, float], weights: Mapping[str, float]) -> dict[str, str]:
    """Classe chaque groupe dans le tiers de l'emploi le moins exposé (low), médian (mid) ou le
    plus exposé (high), selon la position du milieu de son effectif dans l'emploi cumulé."""
    items = sorted((index[g], g) for g in index if weights.get(g, 0) > 0)
    total = sum(weights[g] for _, g in items)
    out: dict[str, str] = {}
    cumulated = 0.0
    for _, g in items:
        middle = (cumulated + weights[g] / 2) / total
        out[g] = "low" if middle < 1 / 3 else "high" if middle > 2 / 3 else "mid"
        cumulated += weights[g]
    return out


def did_series(cells: Mapping[Cell, float], baseline: Sequence[str]) -> dict[str, float]:
    """D(t) = ln(jeunes/adultes chez les exposés) − ln(jeunes/adultes chez les peu exposés),
    recentré sur sa moyenne pendant `baseline`."""
    periods = sorted({t for t, _, _ in cells})
    raw = {
        t: math.log(cells[(t, "high", "young")] / cells[(t, "high", "adult")])
        - math.log(cells[(t, "low", "young")] / cells[(t, "low", "adult")])
        for t in periods
    }
    ref = sum(raw[t] for t in baseline) / len(baseline)
    return {t: v - ref for t, v in raw.items()}


def read_signal(
    series: Mapping[str, float], pre: Sequence[str], post: Sequence[str]
) -> dict[str, object]:
    """Lecture pré-enregistrée : la moyenne d'après est-elle sous la plage d'avant ?"""
    lo = min(series[t] for t in pre)
    hi = max(series[t] for t in pre)
    post_mean = sum(series[t] for t in post) / len(post)
    verdict = (
        "signal" if post_mean < lo else "signal inverse" if post_mean > hi else "pas de signal"
    )
    return {"pre_min": lo, "pre_max": hi, "post_mean": post_mean, "verdict": verdict}
