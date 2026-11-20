"""Exposition d'une famille de métiers à l'IA générative.

Chaîne (toutes les pièces sont officielles) :
  effectif de chaque métier Insee (PCS 2020)            ← recensement 2022
  × répartition de ce métier entre familles Dares (FAP)  ← Dares, table PCS 2020 → FAP 2021
  × répartition entre professions internationales (ISCO) ← Insee, matrice PCS 2020 → ISCO-08
  → niveau d'exposition de l'OIT (0 = non exposé ... 4)  ← OIT, document de travail 140 (2025)

Hypothèse affichée : à métier Insee donné, la répartition entre familles et la répartition
entre professions internationales sont indépendantes.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass, field

Split = Mapping[str, Mapping[str, float]]
TOLERANCE = 1e-6


@dataclass(frozen=True, slots=True)
class Exposure:
    people: float
    index: float  # moyenne pondérée du niveau OIT ramené entre 0 et 1
    share_exposed: float  # part des emplois dans une profession exposée (niveaux 1 à 4)
    share_high: float  # part dans une profession très exposée (niveaux 3 et 4)
    missing_professions: tuple[str, ...] = field(default=())


def _check(name: str, split: Split) -> None:
    for key, parts in split.items():
        total = sum(parts.values())
        if abs(total - 1.0) > 1e-3:
            raise ValueError(f"{name} : les parts de {key} totalisent {total:.3f} au lieu de 1")


def family_exposure(
    counts: Mapping[str, float],
    fap_given_pcs: Split,
    isco_given_pcs: Split,
    gradients: Mapping[str, int],
) -> dict[str, Exposure]:
    _check("familles", fap_given_pcs)
    _check("professions internationales", isco_given_pcs)
    people: dict[str, float] = defaultdict(float)
    weighted: dict[str, float] = defaultdict(float)
    exposed: dict[str, float] = defaultdict(float)
    high: dict[str, float] = defaultdict(float)
    missing: dict[str, set[str]] = defaultdict(set)
    for pcs, faps in fap_given_pcs.items():
        if pcs not in counts or pcs not in isco_given_pcs:
            for fap in faps:
                missing[fap].add(pcs)
            continue
        for fap, p_fap in faps.items():
            for isco, p_isco in isco_given_pcs[pcs].items():
                n = counts[pcs] * p_fap * p_isco
                g = gradients.get(isco, 0)
                people[fap] += n
                weighted[fap] += n * g / 4
                exposed[fap] += n if g >= 1 else 0.0
                high[fap] += n if g >= 3 else 0.0
    result: dict[str, Exposure] = {}
    for fap in set(people) | set(missing):
        n = people[fap]
        result[fap] = Exposure(
            people=n,
            index=weighted[fap] / n if n > TOLERANCE else 0.0,
            share_exposed=exposed[fap] / n if n > TOLERANCE else 0.0,
            share_high=high[fap] / n if n > TOLERANCE else 0.0,
            missing_professions=tuple(sorted(missing[fap])),
        )
    return result


def convert_values(
    values: Mapping[str, float], split: Split, weights: Mapping[str, float]
) -> dict[str, float]:
    """Convertit un indicateur d'une nomenclature à une autre : chaque nouveau code reçoit la
    moyenne des anciens codes qui l'alimentent, pondérée par les effectifs transférés."""
    num: dict[str, float] = defaultdict(float)
    den: dict[str, float] = defaultdict(float)
    for old, parts in split.items():
        if old not in values or old not in weights:
            continue
        for new, share in parts.items():
            n = weights[old] * share
            num[new] += n * values[old]
            den[new] += n
    return {new: num[new] / den[new] for new in num if den[new] > 0}
