"""Scénarios « et si… » : crises, budgets publics, IA.

Ce ne sont PAS des prévisions. Chaque scénario applique une hypothèse explicite et sourcée
à la trajectoire centrale, pour montrer ce qui changerait si elle se réalisait.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence

from futurmetiers.domain.panel import EmploymentPanel

PHI = 0.8  # même amortissement que le modèle publié
LOOKBACK = 5


def _damped_level(panel: EmploymentPanel, occ: str, known: int, horizon: int) -> float | None:
    start = known - LOOKBACK
    try:
        now, past = panel.employment(occ, known), panel.employment(occ, start)
    except KeyError:
        return None
    if now <= 0 or past <= 0:
        return None
    slope = math.log(now / past) / LOOKBACK
    return now * math.exp(slope * sum(PHI**i for i in range(1, horizon + 1)))


def crisis_deviation(panel: EmploymentPanel, known_year: int, horizon: int) -> dict[str, float]:
    """Écart relatif, `horizon` ans après `known_year`, entre l'emploi réel et sa tendance amortie
    d'avant la crise (en effectifs, donc y compris la baisse de l'emploi total)."""
    target = known_year + horizon
    out: dict[str, float] = {}
    for occ in panel.occupations_in(known_year) & panel.occupations_in(target):
        trend = _damped_level(panel, occ, known_year, horizon)
        if trend:
            out[occ] = panel.employment(occ, target) / trend - 1
    return out


def normal_deviation_band(
    panel: EmploymentPanel, horizon: int, exclude: Iterable[int], q: float = 0.1
) -> dict[str, tuple[float, float]]:
    """Écarts « ordinaires » (hors crise) de chaque métier : quantiles q et 1-q.
    Un écart de crise qui reste dans cette bande ne se distingue pas du bruit habituel."""
    banned = set(exclude)
    samples: dict[str, list[float]] = {}
    for known in panel.years():
        window = set(range(known - LOOKBACK, known + horizon + 1))  # tendance comprise
        if window & banned or known + horizon not in panel.years():
            continue
        for occ, d in crisis_deviation(panel, known, horizon).items():
            samples.setdefault(occ, []).append(d)
    bands = {}
    for occ, values in samples.items():
        values.sort()
        lo = values[int(q * (len(values) - 1))]
        hi = values[round((1 - q) * (len(values) - 1))]
        bands[occ] = (lo, hi)
    return bands


def ai_adjustment(
    exposure: Mapping[str, float], weights: Mapping[str, float], beta: float, years: int
) -> dict[str, float]:
    """Multiplicateur d'emploi après `years` ans : les métiers plus exposés que la moyenne
    (pondérée par l'emploi) croissent de `beta` par an et par point d'exposition en moins,
    les moins exposés d'autant en plus. Effet de réallocation, nul en moyenne (log)."""
    total = sum(weights[o] for o in exposure)
    mean = sum(exposure[o] * weights[o] for o in exposure) / total
    return {o: math.exp(-beta * (e - mean) * years) for o, e in exposure.items()}


def budget_path(
    baseline: Sequence[tuple[int, float]],
    now: float,
    public_share: float,
    annual_rate: float,
    start: int,
) -> list[tuple[int, float]]:
    """La part financée publiquement suit `annual_rate` depuis son niveau actuel ;
    le reste suit la trajectoire centrale."""
    return [
        (y, (1 - public_share) * v + public_share * now * (1 + annual_rate) ** (y - start))
        for y, v in baseline
    ]


# OCDE (Georgieff et Milanez, 2021), 21 pays, 2012-2019 : +6 % d'emploi dans les métiers à risque
# élevé d'automatisation contre +18 % dans les métiers à risque faible.
OECD_ANNUAL_GAP = math.log(1.18 / 1.06) / 7


def _weighted_slice(items: list[tuple[float, float]], share: float) -> float:
    """Moyenne pondérée des valeurs couvrant les premiers `share` de l'effectif."""
    total = sum(w for _, w in items)
    target, got, acc = share * total, 0.0, 0.0
    for value, weight in items:
        take = min(weight, target - got)
        if take <= 0:
            break
        acc += value * take
        got += take
    return acc / got


def quartile_gap(exposure: Mapping[str, float], weights: Mapping[str, float]) -> float:
    """Écart d'exposition entre le quart de l'emploi le plus exposé et le quart le moins exposé."""
    items = sorted((exposure[o], weights[o]) for o in exposure)
    return _weighted_slice(items[::-1], 0.25) - _weighted_slice(items, 0.25)


def beta_from_reference(exposure: Mapping[str, float], weights: Mapping[str, float]) -> float:
    return OECD_ANNUAL_GAP / quartile_gap(exposure, weights)


def mass_unemployment_rate(
    exposure: Mapping[str, float], weights: Mapping[str, float], drop: float, years: int
) -> float:
    """Taux k tel que, si chaque famille perd exp(-k × exposition × t), l'emploi total baisse de
    `drop` en `years` ans (scénario « Rupture IA », pré-enregistrement v8)."""
    total = sum(weights.values())

    def kept(k: float) -> float:
        return sum(w * math.exp(-k * exposure[c] * years) for c, w in weights.items()) / total

    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if kept(mid) > 1 - drop else (lo, mid)
    return (lo + hi) / 2


def mass_unemployment_rate_on_paths(
    paths: Mapping[str, tuple[float, float]], exposure: Mapping[str, float], drop: float, years: int
) -> float:
    """v11 : k tel que l'emploi total, partant des trajectoires « IA au rythme actuel »
    (emploi au départ, emploi `years` ans plus tard), baisse de `drop` sur la période."""
    start = sum(a for a, _ in paths.values())

    def kept(k: float) -> float:
        return sum(b * math.exp(-k * exposure[c] * years) for c, (_, b) in paths.items()) / start

    lo, hi = 0.0, 2.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if kept(mid) > 1 - drop else (lo, mid)
    return (lo + hi) / 2
