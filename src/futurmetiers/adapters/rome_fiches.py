"""Fiches métiers du ROME 4.0 (France Travail, open data) : définition, accès, compétences.

Fichiers CSV « Toutes les données du ROME » (api.francetravail.fr/.../open-data/csv)."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any

MAX_ITEMS = 8


def _rows(folder: Path, stem: str) -> list[dict[str, str]]:
    path = next(folder.glob(f"unix_{stem}_v*_utf8.csv"))
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _clean(text: str) -> str:
    return " ".join(text.replace("''", "'").split())


def build_fiches(folder: Path) -> dict[str, dict[str, Any]]:
    codes = _rows(folder, "referentiel_code_rome")
    texts: dict[str, dict[str, list[tuple[int, str]]]] = defaultdict(lambda: defaultdict(list))
    for r in _rows(folder, "texte"):
        texts[r["code_rome"]][r["libelle_type_texte"]].append(
            (int(r["position_phrase"] or 0), _clean(r["libelle_texte"]))
        )
    items = {r["code_ogr"]: r for r in _rows(folder, "item")}
    links: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for r in _rows(folder, "coherence_item"):
        links[r["code_rome"]].append((r["code_ogr"], r["coeur_metier"].strip()))
    out: dict[str, dict[str, Any]] = {}
    for c in codes:
        code = c["code_rome"]
        by_rubric: dict[str, list[tuple[bool, str]]] = defaultdict(list)
        for ogr, core in links.get(code, []):
            it = items.get(ogr)
            if it:
                by_rubric[it["code_rubrique"]].append((core == "Principale", _clean(it["libelle"])))
        know_how = sorted(by_rubric["1"], key=lambda x: not x[0])  # cœur de métier d'abord
        out[code] = {
            "label": _clean(c["libelle_rome"]),
            "cadre": c["emploi_cadre"].strip() == "O",
            "reglemente": c["emploi_reglemente"].strip() == "O",
            "numerique": c["transition_num"].strip() == "O",
            "definition": [t for _, t in sorted(texts[code]["definition"])],
            "acces": [t for _, t in sorted(texts[code]["acces_metier"])],
            "savoir_faire": [t for _, t in know_how][:MAX_ITEMS],
            "coeur": [t for core, t in know_how if core],
            "savoirs": [t for _, t in by_rubric["3"]][:MAX_ITEMS],
            "contextes": [t for _, t in by_rubric[""]][:MAX_ITEMS],
        }
    return out


def split_by_domain(
    fiches: dict[str, dict[str, Any]], titles: list[list[str]]
) -> dict[str, dict[str, dict[str, Any]]]:
    """Fiches citées par l'index de recherche, rangées par grand domaine du ROME (1re lettre),
    avec leur sous-famille statistique (la plus fréquente parmi leurs intitulés)."""
    subs: dict[str, list[str]] = defaultdict(list)
    names: dict[str, list[str]] = defaultdict(list)
    for label, fap, code in titles:
        subs[code].append(fap)
        names[code].append(label)
    out: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for code, faps in subs.items():
        if code in fiches:
            out[code[0]][code] = {
                **fiches[code],
                "sub": max(set(faps), key=faps.count),
                "titles": names[code],
            }
    return dict(out)
