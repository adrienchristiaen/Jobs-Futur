"""Recensement de la population 2022 (Insee), fichier détail « individus localisés à la région ».

On n'en garde que : la profession détaillée (PROF, PCS 2020 en 311 postes, actifs occupés),
le secteur d'activité (NA88) et le poids de chaque individu (IPONDI).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

# Tertiaire principalement non marchand (Insee, regroupement OQ de la NA) : administration
# publique (84), enseignement (85), santé humaine (86), hébergement médico-social (87),
# action sociale sans hébergement (88).
NON_MARKET_NA88 = {"84", "85", "86", "87", "88"}
NOT_EMPLOYED = "ZZZZ"


def aggregate_census(
    rows: Iterable[tuple[str, str, float]],
) -> tuple[dict[str, float], dict[str, float]]:
    """(profession, secteur NA88, poids) → effectifs par profession, part non marchande."""
    counts: dict[str, float] = defaultdict(float)
    public: dict[str, float] = defaultdict(float)
    for prof, na88, weight in rows:
        if prof == NOT_EMPLOYED:
            continue
        counts[prof] += weight
        if na88 in NON_MARKET_NA88:
            public[prof] += weight
    return dict(counts), {p: public[p] / n for p, n in counts.items() if n > 0}


def read_census(paths: Iterable[Path]) -> tuple[dict[str, float], dict[str, float]]:
    """Lit un ou plusieurs fichiers du recensement (parquet, ou CSV séparés par « ; »)."""
    import duckdb

    totals: dict[tuple[str, str], float] = defaultdict(float)
    for path in paths:
        source = (
            f"read_parquet('{path}')"
            if path.suffix == ".parquet"
            else f"read_csv('{path}', delim=';', header=true, all_varchar=true)"
        )
        query = f"SELECT PROF, NA88, SUM(CAST(IPONDI AS DOUBLE)) FROM {source} GROUP BY PROF, NA88"
        relation = duckdb.sql(query)
        if relation is None:
            raise ValueError(f"lecture impossible : {path}")
        for prof, na88, weight in relation.fetchall():
            totals[(str(prof), str(na88))] += float(weight)
    return aggregate_census((p, n, w) for (p, n), w in totals.items())
