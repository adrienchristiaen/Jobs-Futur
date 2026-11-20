"""Passerelles entre familles de métiers, à partir des mobilités du répertoire ROME
(France Travail) : pour chaque fiche métier, les fiches vers lesquelles une mobilité est
jugée accessible. On les agrège par famille Dares (FAP 2021) avec la table de passage
ROME → FAP de la Dares."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

Split = Mapping[str, Mapping[str, float]]


def family_links(
    mobilities: Iterable[tuple[str, str]], rome_fap: Split
) -> dict[str, dict[str, float]]:
    """Force du lien famille → famille : nombre moyen de mobilités par fiche ROME de la
    famille de départ (fiches partagées entre familles comptées au prorata)."""
    sheets: dict[str, float] = defaultdict(float)
    for parts in rome_fap.values():
        for fap, share in parts.items():
            sheets[fap] += share
    raw: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for origin, target in mobilities:
        if origin not in rome_fap or target not in rome_fap:
            continue
        for f_from, p_from in rome_fap[origin].items():
            for f_to, p_to in rome_fap[target].items():
                if f_from != f_to:
                    raw[f_from][f_to] += p_from * p_to
    return {f: {t: v / sheets[f] for t, v in d.items()} for f, d in raw.items()}


@dataclass(frozen=True, slots=True)
class Pathway:
    code: str
    strength: float
    less_exposed: bool


def rank_pathways(
    links: Mapping[str, Mapping[str, float]],
    exposure: Mapping[str, float],
    origin: str,
    limit: int = 5,
    min_strength: float = 0.1,
    margin: float = 0.1,
) -> list[Pathway]:
    """« Moins exposé » seulement si l'exposition baisse d'au moins `margin` (sur 0 à 1)."""
    candidates = [
        Pathway(code, strength, exposure.get(code, 0.0) <= exposure.get(origin, 0.0) - margin)
        for code, strength in links.get(origin, {}).items()
        if strength >= min_strength
    ]
    return sorted(candidates, key=lambda p: -p.strength)[:limit]
