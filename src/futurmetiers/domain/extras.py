"""Outils communs aux compléments des fiches : conversions, rangs, quantiles de tranches."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence

Split = Mapping[str, Mapping[str, float]]


def convert_counts(values: Mapping[str, float], split: Split) -> dict[str, float]:
    """Convertit des effectifs d'une nomenclature à une autre (somme des parts transférées)."""
    out: dict[str, float] = defaultdict(float)
    for old, value in values.items():
        for new, share in split.get(old, {}).items():
            out[new] += value * share
    return dict(out)


def scores_by_pcs(
    isco_given_pcs: Split, isco_scores: Mapping[str, float], min_coverage: float = 0.5
) -> dict[str, float]:
    """Score moyen de chaque métier Insee, sur ses professions internationales notées.
    Un métier dont moins de `min_coverage` des emplois sont notés est laissé de côté."""
    out = {}
    for pcs, parts in isco_given_pcs.items():
        known = {i: p for i, p in parts.items() if i in isco_scores}
        covered = sum(known.values())
        if covered >= min_coverage:
            out[pcs] = sum(p * isco_scores[i] for i, p in known.items()) / covered
    return out


def percentile_ranks(values: Mapping[str, float]) -> dict[str, float]:
    """Rang de chaque valeur, de 0 (la plus basse) à 1 (la plus haute)."""
    ordered = sorted(values, key=lambda k: values[k])
    n = len(ordered) - 1
    return {k: (i / n if n else 0.5) for i, k in enumerate(ordered)}


def bracket_quantile(weights: Sequence[float], bounds: Sequence[float], q: float) -> float | None:
    """Quantile d'une distribution donnée par tranches [bounds[i] ; bounds[i+1][.
    La dernière tranche est ouverte : un quantile qui y tombe est inconnu (None)."""
    total = sum(weights)
    if total <= 0:
        raise ValueError("aucune donnée")
    target = q * total
    seen = 0.0
    for i, w in enumerate(weights):
        if seen + w >= target and w > 0:
            if i == len(bounds) - 1:
                return None
            return bounds[i] + (target - seen) / w * (bounds[i + 1] - bounds[i])
        seen += w
    return None
