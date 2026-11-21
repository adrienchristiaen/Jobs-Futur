"""Métiers financés par l'argent public : un besoin (élèves, personnes âgées…) que l'on sait
projeter, et une part de ce besoin que l'État choisit de financer."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from itertools import pairwise


def demand_change(points: Mapping[int, float], year: int) -> float:
    """Variation du besoin depuis la première année connue, interpolée entre les points publiés,
    constante avant et après (on ne prolonge pas une projection officielle)."""
    years = sorted(points)
    if year <= years[0]:
        return points[years[0]]
    if year >= years[-1]:
        return points[years[-1]]
    for a, b in pairwise(years):
        if a <= year <= b:
            return points[a] + (points[b] - points[a]) * (year - a) / (b - a)
    raise AssertionError("inatteignable")


def staffing_path(
    now: float, points: Mapping[int, float], financed: float, years: Iterable[int]
) -> list[list[float]]:
    """Emplois si l'État répercute la part `financed` (0 à 1) de la variation du besoin."""
    return [[y, round(now * (1 + financed * demand_change(points, y)))] for y in years]


def elasticity(emp0: float, emp1: float, need0: float, need1: float) -> float:
    """Combien l'emploi a suivi le besoin : rapport des variations en log (1 = au même rythme)."""
    return math.log(emp1 / emp0) / math.log(need1 / need0)


def elasticity_path(
    now: float, need: Mapping[int, float], base_year: int, e: float, years: Iterable[int]
) -> list[list[float]]:
    """Emplois = emplois actuels × (besoin à l'année t ÷ besoin actuel) ^ e."""
    return [[y, round(now * (need[y] / need[base_year]) ** e)] for y in years]
