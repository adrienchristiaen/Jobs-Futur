"""Insee, enquête Emploi en continu, fichiers détail 2021-2025 (CSV)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

AGE_GROUPS = {"15": "young", "25": "adult"}  # 15-24 ans, 25-49 ans
APPRENTICE_OR_INTERN = "24"
EMPLOYED = "1"

Row = tuple[str, str, str, str, str, str, float]


def _precise(isco2: str) -> bool:
    """Les codes finissant par 0 (sauf forces armées 0x) ne précisent que le grand groupe."""
    return len(isco2) == 2 and isco2.isdigit() and not (isco2.endswith("0") or isco2 == "00")


def aggregate_survey(rows: Iterable[Row]) -> dict[tuple[str, str, str], float]:
    cells: dict[tuple[str, str, str], float] = defaultdict(float)
    for year, quarter, isco2, age6, statut, acteu, weight in rows:
        if acteu != EMPLOYED or statut == APPRENTICE_OR_INTERN or age6 not in AGE_GROUPS:
            continue
        if not _precise(isco2):
            continue
        cells[(f"{year}T{quarter}", isco2, AGE_GROUPS[age6])] += weight
    return dict(cells)


def read_survey(files: dict[str, Path]) -> dict[tuple[str, str, str], float]:
    import duckdb

    rows: list[Row] = []
    for year, path in sorted(files.items()):
        relation = duckdb.sql(
            f"SELECT TRIM, ISCO2, AGE6, STATUTDET, ACTEU, SUM(CAST(EXTRIAN AS DOUBLE)) "
            f"FROM read_csv('{path}', all_varchar=true, header=true) "
            "GROUP BY ALL"
        )
        if relation is None:
            raise ValueError(f"lecture impossible : {path}")
        rows += [
            (year, str(t), str(i), str(a), str(s), str(ac), float(w))
            for t, i, a, s, ac, w in relation.fetchall()
        ]
    return aggregate_survey(rows)
