"""Projection d'un métier seul (pré-enregistrement v13).

Le métier suit sa famille dans chaque scénario, à partir de son effectif estimé aujourd'hui, et
garde sa propre dynamique (sa part dans la famille monte ou baisse), amortie avec le temps."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from itertools import pairwise
from statistics import median
from typing import Any

PHI = 0.8  # amortissement de la dynamique propre
CAP = 0.25  # pente propre maximale, par an (en log)
WINDOW = 4  # années utilisées pour la pente
HORIZON = 5  # test sur le passé
MIN_GROUP = 5000  # en dessous, la série Dares d'un groupe est surtout du bruit d'enquête
UNTIL = 2035


def damp(h: int, phi: float = PHI) -> float:
    """Somme de phi^1 … phi^h : la dynamique propre pèse de moins en moins chaque année."""
    return phi * (1 - phi**h) / (1 - phi)


def _slope(points: Sequence[tuple[int, float]]) -> float:
    mx = sum(x for x, _ in points) / len(points)
    my = sum(y for _, y in points) / len(points)
    den = sum((x - mx) ** 2 for x, _ in points)
    return sum((x - mx) * (y - my) for x, y in points) / den if den else 0.0


def own_slope(shares: Mapping[int, float], window: int = WINDOW, cap: float = CAP) -> float:
    """Pente annuelle de log(part dans la famille) sur les dernières années, bornée."""
    pts = [(y, math.log(v)) for y, v in sorted(shares.items()) if v > 0][-window:]
    if len(pts) < 2:
        return 0.0
    return max(-cap, min(cap, _slope(pts)))


def _interp(path: Sequence[Sequence[float]], year: int) -> float | None:
    pts = sorted((int(p[0]), float(p[1])) for p in path)
    for (y0, v0), (y1, v1) in pairwise(pts):
        if y0 <= year <= y1:
            return v0 + (v1 - v0) * (year - y0) / (y1 - y0)
    return pts[-1][1] if pts and year == pts[-1][0] else None


def project(
    mid: float, a0: int, family: Sequence[Sequence[float]], b: float, until: int = UNTIL
) -> list[list[float]]:
    """Effectif du métier, année par année, de `a0` à `until`, dans un scénario de sa famille."""
    base = _interp(family, a0)
    if not base:
        return []
    out = []
    for year in range(a0, until + 1):
        f = _interp(family, year)
        if f is None:
            break
        out.append([year, round(mid * f / base * math.exp(b * damp(year - a0)))])
    return out


def backtest(
    groups: Mapping[str, Mapping[int, float]], families: Mapping[str, Mapping[int, float]]
) -> dict[str, Any]:
    """Groupes fins dans leur famille, horizon 5 ans, vraie évolution de la famille :
    « suit sa famille » (M0) contre « dynamique propre amortie » (M1)."""
    e0, e1 = [], []
    for code, g in groups.items():
        fam = families.get(code[:3])
        if not fam:
            continue
        for t in range(min(g) + WINDOW - 1, max(g) - HORIZON + 1):
            years = range(t - WINDOW + 1, t + 1)
            if any(y not in g or y not in fam for y in [*years, t + HORIZON]):
                continue
            if g[t] < MIN_GROUP:
                continue
            share = {y: g[y] / fam[y] for y in years}
            m0 = share[t] * fam[t + HORIZON]
            m1 = m0 * math.exp(own_slope(share) * damp(HORIZON))
            e0.append(abs(math.log(m0 / g[t + HORIZON])))
            e1.append(abs(math.log(m1 / g[t + HORIZON])))
    if not e0:
        return {"n": 0, "m0": None, "m1": None, "wins": None, "keep": False}
    m0, m1 = median(e0), median(e1)
    return {
        "n": len(e0),
        "m0": round(m0, 4),
        "m1": round(m1, 4),
        "wins": round(sum(b < a for a, b in zip(e0, e1, strict=True)) / len(e0), 3),
        "keep": m1 < m0,
    }
