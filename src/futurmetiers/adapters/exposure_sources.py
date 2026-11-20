"""Lecture des sources de l'exposition à l'IA.

- OIT, « Generative AI and Jobs: A Refined Global Index of Occupational Exposure »,
  document de travail 140 (2025), annexe, tableau A1 : les 112 professions ISCO-08 exposées
  et leur niveau (gradient 1 à 4). Les professions absentes sont « non exposées » (0).
- Insee, matrice de passage probabiliste PCS 2020 → ISCO-08 (16/12/2024). Les parts notées
  « ns » (non significatives) sont écartées, les autres renormalisées.
- Dares, table de passage PCS 2020 → FAP 2021 (enquêtes Emploi 2021-2024).
"""

from __future__ import annotations

import csv
import re
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

ILO_ROW = re.compile(r"^\s*Gradient ([1-4])\s+(\d{4})\s", re.MULTILINE)
ILO_EXPECTED = 112


class SourceFormatError(ValueError):
    pass


def parse_ilo_gradients(text: str, expected: int = ILO_EXPECTED) -> dict[str, int]:
    gradients = {code: int(g) for g, code in ILO_ROW.findall(text)}
    if len(gradients) != expected:
        raise SourceFormatError(
            f"{len(gradients)} professions lues dans le tableau A1 de l'OIT, {expected} attendues"
        )
    return gradients


def read_ilo_pdf(path: Path) -> dict[str, int]:
    import subprocess

    text = subprocess.run(
        ["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, check=True
    ).stdout
    return parse_ilo_gradients(text)


def split_from_rows(rows: Iterable[tuple[str, str, float]]) -> dict[str, dict[str, float]]:
    """(origine, destination, part) → parts par origine, renormalisées à 1."""
    raw: dict[str, dict[str, float]] = defaultdict(dict)
    for origin, dest, share in rows:
        raw[origin][dest] = raw[origin].get(dest, 0.0) + share
    out: dict[str, dict[str, float]] = {}
    for origin, parts in raw.items():
        total = sum(parts.values())
        if total <= 0:
            raise SourceFormatError(f"parts nulles pour {origin}")
        out[origin] = {d: s / total for d, s in parts.items()}
    return out


def read_insee_pcs_isco(path: Path) -> dict[str, dict[str, float]]:
    with path.open(encoding="utf-8") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        rows = [
            (r["PCS4"].strip(), r["ISCO4"].strip(), float(r["PCT"]))
            for r in reader
            if r["PCT"].strip() not in ("ns", "")
        ]
    return split_from_rows(rows)


def read_dares_pcs_fap(path: Path, sheet: str = "PCS2020_FAP86") -> dict[str, dict[str, float]]:
    from python_calamine import CalamineWorkbook

    table = CalamineWorkbook.from_path(str(path)).get_sheet_by_name(sheet).to_python()
    header = [str(c).strip() for c in table[0]]
    if header[0] != "PCS2020" or header[-1] != "proba":
        raise SourceFormatError(f"en-tête inattendu dans {sheet} : {header}")
    rows = [(str(r[0]).strip(), str(r[2]).strip(), float(str(r[4]))) for r in table[1:] if r[0]]
    return split_from_rows(rows)
