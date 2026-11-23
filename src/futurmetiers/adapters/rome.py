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


def _rome_by_level(path: Path, digits: int = 3) -> dict[str, dict[int, str]]:
    levels: dict[str, dict[int, str]] = defaultdict(dict)
    with path.open(encoding="cp1252", newline="") as handle:
        for r in csv.DictReader(handle, delimiter=";"):
            if r["ROME"].strip() and r["FAP341"].strip():
                levels[r["ROME"].strip()][int(r["Qualif"])] = r["FAP341"].strip()[:digits]
    return levels


CADRE_LEVEL = 9  # Q_9 : ingénieurs ou cadres (table Dares)


def build_title_index(titles: Path, rome_fap: Path, digits: int = 3) -> list[list[str]]:
    """Intitulés de métiers du ROME (sans les « peu usités ») → [intitulé, famille FAP 86
    (3 caractères) ou sous-famille FAP 225 (5 caractères), fiche métier ROME].

    Un intitulé de cadre prend la famille du niveau « ingénieurs ou cadres » de sa fiche ;
    les autres prennent la famille la plus fréquente parmi les autres niveaux."""
    levels = _rome_by_level(rome_fap, digits)
    index: dict[tuple[str, str, str], None] = {}
    with titles.open(encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            if r["peu_usite"].strip() == "O":
                continue
            rome = r["code_rome_parent"].strip() or r["code_rome"].strip()
            by_level = levels.get(rome)
            if not by_level:
                continue
            if r["emploi_cadre"].strip() == "O" and CADRE_LEVEL in by_level:
                fap = by_level[CADRE_LEVEL]
            else:
                others = [f for q, f in sorted(by_level.items()) if q != CADRE_LEVEL]
                fap = max(set(others), key=others.count) if others else by_level[CADRE_LEVEL]
            index[(r["libelle_appellation_court"].strip(), fap, r["code_rome"].strip())] = None
    return [[label, fap, code] for label, fap, code in index]
