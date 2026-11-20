"""Adaptateur pour le fichier Dares « Dynamique de l'emploi – effectifs de 2004 à 2024 ».

Format attendu (une seule feuille) : Année | Code FAP | Libellé | Effectif.
Les codes sont emboîtés (nomenclature FAP 2021) :
  - « ENS » : ensemble des personnes en emploi (total) ;
  - FAP 22 : une lettre (« A ») ;
  - FAP 86 : trois caractères (« A0X », mais aussi « QAX » pour la banque) ;
  - FAP 228 : FAP 86 + deux chiffres (« A0X40 »).

Attention (voir la note méthodologique Dares d'avril 2026) : avant 2021 ces séries sont
RÉTROPOLÉES, c'est-à-dire recodées après coup ; et elles semblent lissées sur trois ans.
Utiliser `data_lag=1` dans le backtest.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path

EXPECTED_HEADER = ("Année", "Code FAP", "Libellé", "Effectif")
TOTAL_CODE = "ENS"
LEVELS: dict[str, re.Pattern[str]] = {
    "fap22": re.compile(r"[A-Z]"),
    "fap86": re.compile(r"[A-Z][0-9A-Z][A-Z]"),
    "fap228": re.compile(r"[A-Z][0-9A-Z][A-Z]\d\d"),
}
# Niveaux censés couvrir tout l'emploi : on vérifie que la somme retombe sur le total.
EXHAUSTIVE_LEVELS = {"fap22", "fap86"}
ROUNDING_STEP = 100.0  # effectifs arrondis à la centaine dans le fichier

Row = Sequence[object]
Record = tuple[str, int, float]


class DaresFormatError(ValueError):
    pass


def read_dares_xlsx(path: Path) -> list[Row]:
    """Lit la feuille brute. python-calamine est utilisé car le fichier Dares
    référence un dessin absent de l'archive, ce qui fait échouer openpyxl."""
    from python_calamine import CalamineWorkbook

    sheet = CalamineWorkbook.from_path(str(path)).get_sheet_by_index(0).to_python()
    if not sheet or tuple(str(c).strip() for c in sheet[0][:4]) != EXPECTED_HEADER:
        found = sheet[0] if sheet else None
        raise DaresFormatError(f"en-tête inattendu : {found}, attendu {EXPECTED_HEADER}")
    return [tuple(row) for row in sheet[1:] if any(cell not in (None, "") for cell in row)]


AGE_HEADER = ("Code FAP", "Libellé", "Âge", "Période", "Pourcentage", "Effectif")


def read_age_xlsx(path: Path) -> list[Row]:
    """Fichier « évolution de la structure par âge »."""
    from python_calamine import CalamineWorkbook

    sheet = CalamineWorkbook.from_path(str(path)).get_sheet_by_index(0).to_python()
    if not sheet or tuple(str(c).strip() for c in sheet[0][:6]) != AGE_HEADER:
        raise DaresFormatError(f"en-tête inattendu : {sheet[0] if sheet else None}")
    return [tuple(row) for row in sheet[1:]]


def _parse(row: Row) -> tuple[int, str, float]:
    year, code, _label, value = row[:4]
    if not isinstance(year, int | float) or not isinstance(value, int | float):
        raise DaresFormatError(f"ligne illisible : {row}")
    return int(year), str(code).strip(), float(value)


def extract_level(rows: Sequence[Row], level: str) -> list[Record]:
    if level not in LEVELS:
        raise ValueError(f"niveau inconnu : {level} (attendus : {', '.join(LEVELS)})")
    pattern = LEVELS[level]
    totals: dict[int, float] = {}
    by_year: dict[int, dict[str, float]] = defaultdict(dict)
    for row in rows:
        year, code, value = _parse(row)
        if code == TOTAL_CODE:
            totals[year] = value
        elif pattern.fullmatch(code):
            by_year[year][code] = value

    if level in EXHAUSTIVE_LEVELS:
        _check_exhaustive(by_year, totals)
    return [
        (code, year, value) for year, row in sorted(by_year.items()) for code, value in row.items()
    ]


def _check_exhaustive(by_year: dict[int, dict[str, float]], totals: dict[int, float]) -> None:
    all_codes = set().union(*(set(r) for r in by_year.values())) if by_year else set()
    for year, row in sorted(by_year.items()):
        if year not in totals:
            raise DaresFormatError(f"total {TOTAL_CODE} absent pour {year}")
        missing = sorted(all_codes - set(row))
        if missing:
            raise DaresFormatError(f"{year} : familles absentes {', '.join(missing)}")
        gap = abs(sum(row.values()) - totals[year])
        tolerance = ROUNDING_STEP / 2 * len(row)
        if gap > tolerance:
            raise DaresFormatError(
                f"{year} : la somme des familles s'écarte du total de {gap:.0f} "
                f"(tolérance d'arrondi {tolerance:.0f})"
            )


def extract_labels(rows: Sequence[Row]) -> dict[str, str]:
    """Libellé de chaque code, tous niveaux confondus (le total « ENS » est exclu)."""
    labels: dict[str, str] = {}
    for row in rows:
        code, label = str(row[1]).strip(), str(row[2]).strip()
        if code != TOTAL_CODE:
            labels.setdefault(code, label)
    return labels


AgeRow = Sequence[object]


def extract_age_shares(rows: Sequence[AgeRow], period: str) -> dict[str, dict[str, float]]:
    """Fichier « évolution de la structure par âge » : Code FAP | Libellé | Âge | Période |
    Pourcentage | Effectif. Renvoie, pour une période, la part de chaque tranche d'âge."""
    shares: dict[str, dict[str, float]] = {}
    for row in rows:
        code, _label, age, row_period, share = row[:5]
        if str(row_period).strip() == period and isinstance(share, int | float):
            shares.setdefault(str(code).strip(), {})[str(age).strip()] = float(share)
    return shares
