"""Indeed Hiring Lab (CC BY 4.0) : offres par catégorie, et correspondance vers la FAP 86."""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

from futurmetiers.domain.postings import monthly_means


def read_indeed(path: Path, variable: str = "total postings") -> dict[str, dict[str, float]]:
    rows: dict[str, list[tuple[str, float]]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            if r["variable"] == variable and r["indeed_job_postings_index"]:
                rows[r["display_name"]].append((r["date"], float(r["indeed_job_postings_index"])))
    return {cat: monthly_means(points) for cat, points in rows.items()}


def read_mapping(path: Path) -> dict[str, list[str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["categorie_indeed"]: r["familles_fap86"].split() for r in csv.DictReader(handle)}
