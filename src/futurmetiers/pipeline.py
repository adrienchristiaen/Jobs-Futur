"""Chaîne complète, sans intervention : données brutes rangées par `fetch-data` → données du site.

Disposition attendue de data/raw : celle que produit futurmetiers.sources.update_sources.
"""

from __future__ import annotations

import json
from pathlib import Path


def export_args(raw: Path, out: Path, mappings: Path) -> list[str]:
    return [
        "export-site",
        "--fap2021", str(raw / "dynamique_emploi_2004_2024.xlsx"),
        "--ages", str(raw / "structure_age.xlsx"),
        "--fap2009", str(raw / "fap2009_dynamique_emploi.xls"),
        "--out", str(out / "site-data.json"),
        "--years", "16",
        "--ilo", str(raw / "ilo_wp140.pdf"),
        "--insee-isco", str(raw / "insee_pcs2020_isco08.csv"),
        "--dares-pcs", str(raw / "pcs2020_fap2021.xlsx"),
        "--census", str(raw / "census"),
        "--bascule", str(raw / "bascule_fap2009_fap2021.xlsx"),
        "--survey", str(raw / "eec"),
        "--rome-fap", str(raw / "dares_rome_fap2021.csv"),
        "--rome-dir", str(raw / "rome"),
        "--titles-out", str(out / "search-index.json"),
        "--indeed", str(raw / "indeed_fr_sector.csv"),
        "--indeed-map", str(mappings / "indeed_categories_fap86.csv"),
        "--extras-dir", str(raw),
    ]  # fmt: skip


def attach_sources(site_data: Path, lock: Path) -> None:
    """Ajoute au site la liste des sources, leur édition et la date de dernière vérification."""
    data = json.loads(site_data.read_text(encoding="utf-8"))
    entries = json.loads(lock.read_text(encoding="utf-8")) if lock.exists() else {}
    data["meta"]["sources"] = [
        {
            "name": name,
            **{
                k: e.get(k)
                for k in ("producer", "licence", "url", "edition", "checked", "updated", "status")
            },
        }
        for name, e in entries.items()
    ]
    site_data.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
