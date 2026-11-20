"""France Travail, répertoire ROME 4.0 (open data, octobre 2026) et Dares, table de passage
ROME × qualification → FAP 2021.

La table Dares utilise les 532 fiches ROME d'origine ; le ROME 4.0 a ajouté des sous-fiches,
rattachées ici à leur fiche parente (`code_rome_parent`). Faute de répartition connue des
emplois entre niveaux de qualification, chaque niveau compte pour une part égale.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from futurmetiers.adapters.exposure_sources import split_from_rows


def read_dares_rome_fap(path: Path) -> dict[str, dict[str, float]]:
    with path.open(encoding="cp1252", newline="") as handle:
        rows = [
            (r["ROME"].strip(), r["FAP341"].strip()[:3], 1.0)
            for r in csv.DictReader(handle, delimiter=";")
            if r["ROME"].strip() and r["FAP341"].strip()
        ]
    return split_from_rows(rows)


def _parents(codes: Path) -> dict[str, str]:
    with codes.open(encoding="utf-8", newline="") as handle:
        return {
            r["code_rome"].strip(): (r["code_rome_parent"].strip() or r["code_rome"].strip())
            for r in csv.DictReader(handle)
        }


def read_mobilities(mobility: Path, codes: Path) -> list[tuple[str, str]]:
    parent = _parents(codes)
    seen: dict[tuple[str, str], None] = defaultdict(lambda: None)
    with mobility.open(encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            a = parent.get(r["code_rome"].strip(), r["code_rome"].strip())
            b = parent.get(r["code_rome_cible"].strip(), r["code_rome_cible"].strip())
            if a != b:
                seen[(a, b)]
    return list(seen)
