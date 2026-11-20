"""Adaptateur pour les anciennes séries Dares « Dynamique de l'emploi » (FAP 2009).

Fichier d'époque (enregistré en 2016), séries 1982-1984 à 2012-2014 en moyennes sur 3 ans,
en tableau large : une ligne par famille (« A0Z - Libellé »), une colonne par période.

Règles fixées à l'avance (docs/preregistration/2026-11-20-confirmation-fap2009.md) :
- l'année retenue est l'année centrale de la période (1982-1984 → 1983) ;
- une famille sans aucune donnée publiée est exclue (T6Z, X0Z) ;
- T2A et T2B, séparées seulement à partir du milieu des années 1990, sont additionnées
  dans T2Z sur toute la période.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from pathlib import Path

PERIOD = re.compile(r"(\d{4})-(\d{4})")
FAMILY = re.compile(r"([A-Z]\d[A-Z]) - ")
MERGED = {"T2A": "T2Z", "T2B": "T2Z"}

Record = tuple[str, int, float]


class Fap2009FormatError(ValueError):
    pass


def read_fap2009_xls(path: Path, sheet: str = "Dynamique de l'emploi") -> list[list[object]]:
    from python_calamine import CalamineWorkbook

    workbook = CalamineWorkbook.from_path(str(path))
    return [list(row) for row in workbook.get_sheet_by_name(sheet).to_python()]


def _header(rows: Sequence[Sequence[object]]) -> tuple[int, dict[int, int]]:
    for index, row in enumerate(rows):
        columns = {
            col: (int(m.group(1)) + int(m.group(2))) // 2
            for col, cell in enumerate(row)
            if (m := PERIOD.fullmatch(str(cell).strip()))
        }
        if columns:
            return index, columns
    raise Fap2009FormatError("en-tête des périodes (« 1982-1984 »...) introuvable")


def extract_fap2009(rows: Sequence[Sequence[object]]) -> list[Record]:
    header_index, columns = _header(rows)
    series: dict[str, dict[int, float]] = {}
    for row in rows[header_index + 1 :]:
        match = FAMILY.match(str(row[0]) if row else "")
        if not match:
            continue
        code = match.group(1)
        values: dict[int, float] = {}
        for col, year in columns.items():
            cell = row[col] if col < len(row) else None
            if isinstance(cell, int | float):
                values[year] = float(cell)
        if not values:
            continue  # famille jamais publiée
        target = MERGED.get(code, code)
        bucket = series.setdefault(target, {})
        for year, value in values.items():
            bucket[year] = bucket.get(year, 0.0) + value

    years = sorted(columns.values())
    for code, values in series.items():
        missing = [y for y in years if y not in values]
        if missing:
            raise Fap2009FormatError(f"{code} : années manquantes {missing}")
    return [(code, year, series[code][year]) for code in sorted(series) for year in years]
