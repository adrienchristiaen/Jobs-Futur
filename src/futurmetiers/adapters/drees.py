"""Fichiers « démographie des professionnels de santé » de la DREES (data.drees).

Feuille « Effectifs » : une colonne par dimension (territoire, région, exercice, sexe…),
puis une colonne `effectif_AAAA` par année. On garde la ligne France entière où toutes les
dimensions valent « Ensemble », et les ventilations où une seule dimension varie.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import openpyxl

YEAR = re.compile(r"^effectif_(\d{4})$")
ALL = ("ensemble", "france entière")


def _is_all(value: Any) -> bool:
    return any(k in str(value).lower() for k in ALL)


def _label(value: Any) -> str:
    """« 3-Salarié hospitalier » → « Salarié hospitalier »."""
    return re.sub(r"^\s*\d+\s*-\s*", "", str(value)).strip()


def _number(value: Any) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def read_drees_national(path: Path) -> dict[str, Any]:
    wb = openpyxl.load_workbook(path, read_only=True)
    sheet = next(n for n in wb.sheetnames if n.strip().lower() in ("effectifs", "effectif"))
    rows = wb[sheet].iter_rows(values_only=True)
    header = [str(h) if h is not None else "" for h in next(rows)]
    years = {i: int(m.group(1)) for i, h in enumerate(header) if (m := YEAR.match(h))}
    dims = [i for i, h in enumerate(header) if h and i not in years]
    total: dict[int, float] = {}
    by: dict[str, dict[str, dict[int, float]]] = {}
    for row in rows:
        if not row or row[dims[0]] is None or not _is_all(row[dims[0]]):
            continue
        varying = [i for i in dims if not _is_all(row[i])]
        values = {y: v for i, y in years.items() if (v := _number(row[i])) is not None}
        if not varying:
            if not total:
                total = values
        elif len(varying) == 1:
            dim = header[varying[0]]
            by.setdefault(dim, {}).setdefault(_label(row[varying[0]]), values)
    wb.close()
    return {"total": total, "by": by}
