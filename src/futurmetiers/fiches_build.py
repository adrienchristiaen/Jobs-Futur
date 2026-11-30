"""Fiches métier (ROME 4.0) enrichies, du plus fin au plus large :
métier seul (estimation, testée sur les registres), groupe fin du recensement (série annuelle),
marché du travail du métier (France Travail). Écrit un fichier JSON par grand domaine."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from futurmetiers.adapters import dares_portraits
from futurmetiers.adapters.extras_sources import read_pcs2003_pcs2020
from futurmetiers.adapters.rome import build_title_index
from futurmetiers.adapters.rome_fiches import build_fiches, split_by_domain
from futurmetiers.domain.job_projection import backtest
from futurmetiers.metier_counts import (
    REGISTRY_ROME,
    attach_history,
    calibration_report,
    group_series,
    latest_counts,
    market_series,
    read_pcs_fap341,
)
from futurmetiers.orientation_build import orientation_data


@dataclass(frozen=True)
class Inputs:
    appellations: Path  # ROME 4.0, référentiel des appellations
    rome_full: Path  # ROME 4.0, fiches complètes
    rome_fap: Path  # Dares, ROME → FAP 2021
    pcs_fap: Path  # Dares, PCS 2020 → FAP 2021
    pcs2003_2020: Path  # Insee, PCS 2003 → PCS 2020
    census: Path  # data/cache/census_prof (un JSON par recensement)
    dares: Path  # data/cache/dares_portraits (portraits statistiques des métiers)
    market: Path  # data/cache/ft_marche_historique.json
    registry: Path  # data/professions/registre.json


def _labels(rome_fap: Path) -> dict[str, str]:
    with rome_fap.open(encoding="cp1252", newline="") as handle:
        return {
            r["FAP341"].strip(): r["Intitule_FAP341"].strip()
            for r in csv.DictReader(handle, delimiter=";")
            if r["FAP341"].strip()
        }


def _load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def job_backtest(series: dict[str, dict[int, float]]) -> dict[str, Any]:
    """v13 : la dynamique propre d'un groupe dans sa famille prédit-elle mieux à 5 ans ?"""
    return backtest(
        {c: v for c, v in series.items() if len(c) == 5},
        {c: v for c, v in series.items() if len(c) == 3},
    )


def build(inp: Inputs, titles: list[list[str]], out_dir: Path) -> dict[str, Any]:
    """Écrit les fiches ; renvoie les métadonnées du site (test sur les registres, repères)."""
    years = {int(p.stem): _load(p) for p in sorted(inp.census.glob("*.json"))}
    groups = group_series(
        years, read_pcs2003_pcs2020(inp.pcs2003_2020), read_pcs_fap341(inp.pcs_fap)
    )
    # Série annuelle de la Dares (2004 →) quand elle existe ; le recensement sert de secours.
    dares_series, quality = dares_portraits.load(inp.dares)
    groups["bridged"] = set(groups["series"]) - set(dares_series)
    groups["series"].update(dares_series)
    latest = {g: s[max(s)] for g, s in groups["series"].items() if s}
    hist = _load(inp.market)
    offers = latest_counts(hist, "offers", "TOFF-CUMUL12MOIS") if hist else None
    fine = build_title_index(inp.appellations, inp.rome_fap, digits=6)
    parts = split_by_domain(
        build_fiches(inp.rome_full), titles, fine, latest, _labels(inp.rome_fap), offers
    )
    if hist:
        group_of = {
            c: f["group"]["code"] for p in parts.values() for c, f in p.items() if "group" in f
        }
        market = market_series(hist["codes"], group_of)
        for p in parts.values():
            for c, f in p.items():
                if c in market:
                    f["market"] = market[c]
    attach_history(parts, groups)
    for slug, code in REGISTRY_ROME.items():  # profession à registre : chiffre officiel affiché
        if code in parts.get(code[0], {}):
            parts[code[0]][code]["registry"] = slug
    if quality:
        for p in parts.values():
            for f in p.values():
                if "group" in f and f["group"]["code"] in quality["groups"]:
                    f["quality"] = quality["groups"][f["group"]["code"]]
    out_dir.mkdir(parents=True, exist_ok=True)
    for letter, fiches in parts.items():
        (out_dir / f"{letter}.json").write_text(
            json.dumps(fiches, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
        )
    print(f"{sum(map(len, parts.values()))} fiches métiers dans {out_dir}")
    orientation = orientation_data(inp.rome_full, parts)
    (out_dir.parent / "orientation.json").write_text(
        json.dumps(orientation, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    meta: dict[str, Any] = {"v13": job_backtest(dares_series)}
    if quality:
        meta["quality"] = {"period": quality["period"], "all": quality["all"]}
    if hist:
        cal = calibration_report(out_dir, inp.registry, latest_counts(hist, "seekers", "ABC"))
        meta["v7"] = {k: v for k, v in cal.items() if k != "cases"} | {
            "source": offers and offers["source"]
        }
    return meta
