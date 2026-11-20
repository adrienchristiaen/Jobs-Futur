"""Assemble « le pouls de 2026 » pour le site, selon le pré-enregistrement du 2026-11-20."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from statistics import mean, median
from typing import Any

from futurmetiers.adapters.indeed import read_indeed, read_mapping
from futurmetiers.domain.postings import category_exposure, change_since, gap_series, read_gap

REFERENCE = "2022-11"  # mois de sortie de ChatGPT
PRE = ("2022-01", "2022-11")


def build_postings(
    indeed: Path, mapping_path: Path, exposure: Mapping[str, float]
) -> dict[str, Any]:
    series = read_indeed(indeed)
    mapping = read_mapping(mapping_path)
    exposed = category_exposure(mapping, exposure)
    used = {c: series[c] for c in exposed if c in series}
    changes = {c: change_since(s, REFERENCE) for c, s in series.items()}
    market = mean(changes.values())
    gaps = gap_series(used, exposed)
    cut = median(exposed[c] for c in used)
    groups = {
        "exposed": mean(changes[c] for c in used if exposed[c] > cut),
        "less_exposed": mean(changes[c] for c in used if exposed[c] <= cut),
    }
    per_family: dict[str, list[dict[str, Any]]] = {}
    for cat, families in mapping.items():
        for fam in families:
            per_family.setdefault(fam, []).append({"category": cat, "change": changes[cat]})
    return {
        "meta": {
            "last_month": max(next(iter(series.values()))),
            "reference": REFERENCE,
            "market_change": market,
            "group_change": groups,
            "reading": read_gap(gaps, PRE),
            "gaps": [[m, g] for m, g in gaps.items()],
            "categories": [
                {
                    "category": c,
                    "families": mapping[c],
                    "change": changes.get(c),
                    "exposure": exposed.get(c),
                }
                for c in mapping
            ],
        },
        "per_family": per_family,
    }


def attach_postings(data: dict[str, Any], indeed: Path, mapping_path: Path) -> None:
    """Ajoute (ou remplace) le pouls des offres dans les données du site, sans tout recalculer."""
    families: list[dict[str, Any]] = data["families"]
    exposure = {f["code"]: f["exposure"]["index"] for f in families if f.get("exposure")}
    postings = build_postings(indeed, mapping_path, exposure)
    data["meta"]["postings"] = postings["meta"]
    for f in families:
        f["postings"] = postings["per_family"].get(f["code"], [])
