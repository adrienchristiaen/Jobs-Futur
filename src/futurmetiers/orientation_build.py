"""Données du parcours « Trouver ma voie » : pour chaque métier du ROME 4.0, son profil
d'intérêts (RIASEC majeur / mineur, France Travail), ses centres d'intérêt officiels et les
faits utilisés par les priorités (cadre, salaire médian, CDI, travail le samedi). Tableau
compact : une ligne par métier."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any

COLUMNS = [
    "code",
    "label",
    "sub",
    "riasec",
    "riasec2",
    "interests",
    "cadre",
    "salary",
    "cdi",
    "saturday",
    "people",
    "group",
]


def _rows(folder: Path, stem: str) -> list[dict[str, str]]:
    path = next(folder.glob(f"unix_{stem}_v*_utf8.csv"))
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def orientation_data(
    rome_full: Path, parts: dict[str, dict[str, dict[str, Any]]]
) -> dict[str, Any]:
    riasec = {
        r["code_rome"]: (r["riasec_majeur"], r["riasec_mineur"])
        for r in _rows(rome_full, "referentiel_code_rome_riasec")
    }
    interests = sorted(
        (int(r["code_centre_interet"]), r["libelle_centre_interet"])
        for r in _rows(rome_full, "centre_interet")
    )
    links: dict[str, set[int]] = defaultdict(set)
    for r in _rows(rome_full, "arborescence_centre_interet"):
        links[r["code_rome"]].add(int(r["code_centre_interet"]))
    jobs = []
    for code, f in sorted((c, f) for p in parts.values() for c, f in p.items()):
        q = f.get("quality") or {}
        major, minor = riasec.get(code, ("", ""))
        jobs.append(
            [
                code,
                f["label"],
                f.get("sub", ""),
                major,
                minor,
                sorted(links.get(code, ())),
                int(bool(f.get("cadre"))),
                q.get("salary"),
                q.get("cdi"),
                q.get("saturday"),
                (f.get("estimate") or {}).get("mid"),
                (f.get("group") or {}).get("code"),
            ]
        )
    return {"columns": COLUMNS, "interests": [list(i) for i in interests], "jobs": jobs}
