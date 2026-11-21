"""Professions suivies par un registre officiel (docs/preregistration/2026-11-21-v6).

Une sous-famille Dares (ex. L5X91) est coupée en « profession » (L5X91~avocats) et « reste de
la sous-famille » (L5X91~reste) ; le préfixe à 5 caractères reste celui de la sous-famille.
"""

from __future__ import annotations

from collections.abc import Mapping

from futurmetiers.domain.panel import EmploymentPanel

REST = "reste"
SEP = "~"


def split_panel(
    fine: EmploymentPanel, professions: Mapping[str, Mapping[str, Mapping[int, float]]]
) -> tuple[EmploymentPanel, list[str]]:
    """`professions` : sous-famille → profession → effectif par année (année Dares).
    Garde les années communes à toutes les professions retenues. Une profession plus nombreuse
    que sa sous-famille une seule année est écartée (définitions incompatibles)."""
    kept: dict[str, dict[str, Mapping[int, float]]] = {}
    for sub, profs in professions.items():
        for slug, counts in profs.items():
            years = [y for y in fine.years() if y in counts and sub in fine.occupations_in(y)]
            if years and all(counts[y] < fine.employment(sub, y) for y in years):
                kept.setdefault(sub, {})[slug] = counts
    if not kept:
        return fine, []
    years = [
        y for y in fine.years() if all(y in c for profs in kept.values() for c in profs.values())
    ]
    by_year: dict[int, dict[str, float]] = {}
    for y in years:
        row = {c: fine.employment(c, y) for c in fine.occupations_in(y) if c not in kept}
        for sub, profs in kept.items():
            total = fine.employment(sub, y)
            for slug, counts in profs.items():
                row[f"{sub}{SEP}{slug}"] = counts[y]
                total -= counts[y]
            if total < 0:
                raise ValueError(f"{sub} {y} : les professions dépassent la sous-famille")
            row[f"{sub}{SEP}{REST}"] = total
        by_year[y] = row
    codes = sorted(f"{sub}{SEP}{slug}" for sub, profs in kept.items() for slug in profs)
    return EmploymentPanel(by_year), codes
