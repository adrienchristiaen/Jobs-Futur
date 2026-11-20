"""Mesures de qualité d'une projection, calculées sur des parts d'emploi."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

from futurmetiers.domain.forecast import Forecast


def _check_keys(forecasts: Mapping[str, Forecast], actual: Mapping[str, float]) -> None:
    if set(forecasts) != set(actual):
        raise ValueError("les métiers projetés et observés ne correspondent pas")


def sum_abs_share_diff_pp(forecasts: Mapping[str, Forecast], actual: Mapping[str, float]) -> float:
    """Somme des écarts absolus de part, en points de pourcentage (mesure du BLS).

    Naturellement pondérée par la taille : se tromper sur un gros métier coûte plus cher.
    """
    _check_keys(forecasts, actual)
    return 100.0 * sum(abs(forecasts[o].share - actual[o]) for o in actual)


def _direction(base: float, value: float, rel_tol: float) -> int:
    delta = value - base
    if abs(delta) <= rel_tol * max(base, 1e-12):
        return 0
    return 1 if delta > 0 else -1


def direction_accuracy(
    forecasts: Mapping[str, Forecast],
    base: Mapping[str, float],
    actual: Mapping[str, float],
    rel_tol: float = 1e-4,
) -> float:
    """Part des métiers dont le sens (hausse / stable / baisse) a été bien prévu."""
    _check_keys(forecasts, actual)
    hits = sum(
        _direction(base[o], forecasts[o].share, rel_tol) == _direction(base[o], actual[o], rel_tol)
        for o in actual
    )
    return hits / len(actual)


def _ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        average = (i + j) / 2 + 1
        for k in range(i, j + 1):
            ranks[order[k]] = average
        i = j + 1
    return ranks


def spearman(x: Sequence[float], y: Sequence[float]) -> float | None:
    """Corrélation de rang (gère les ex aequo). None si une série est constante."""
    if len(x) != len(y) or len(x) < 2:
        raise ValueError("séries de longueurs différentes ou trop courtes")
    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry, strict=True))
    vx = sum((a - mx) ** 2 for a in rx)
    vy = sum((b - my) ** 2 for b in ry)
    if vx == 0 or vy == 0:
        return None
    return cov / math.sqrt(vx * vy)


def interval_coverage(
    forecasts: Mapping[str, Forecast], actual: Mapping[str, float]
) -> float | None:
    """Part des valeurs réelles tombées dans la fourchette. None si aucune fourchette."""
    _check_keys(forecasts, actual)
    banded = [o for o, f in forecasts.items() if f.has_interval]
    if not banded:
        return None
    return sum(forecasts[o].contains(actual[o]) for o in banded) / len(banded)
