"""v4 : la vague informatique en France.

Voir docs/preregistration/2026-11-21-v4-vague-informatique.md.
"""

from __future__ import annotations

import csv
from pathlib import Path
from statistics import mean
from typing import Any

from futurmetiers.adapters.census import read_census
from futurmetiers.adapters.exposure_sources import read_dares_pcs_fap, read_insee_pcs_isco
from futurmetiers.domain.exposure import convert_values
from futurmetiers.domain.extras import scores_by_pcs
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.tech import TechChannel, ols_slope, share_growth, standardize
from futurmetiers.extras_build import split_2009_to_86
from futurmetiers.improvements_build import evaluate
from futurmetiers.site_build import published_model


def read_rti(path: Path) -> dict[str, float]:
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["isco08"]: float(r["rti"]) for r in csv.DictReader(handle)}


def family_rti(
    rti: Path, insee_isco: Path, dares_pcs: Path, census: tuple[Path, ...], bascule: Path
) -> tuple[dict[str, float], dict[str, float]]:
    """RTI par famille FAP 86 et par famille FAP 2009 (voir le pré-enregistrement)."""
    counts, _ = read_census(census)
    pcs_fap = read_dares_pcs_fap(dares_pcs)
    pcs_scores = scores_by_pcs(read_insee_pcs_isco(insee_isco), read_rti(rti))
    fap86 = convert_values(pcs_scores, pcs_fap, counts)
    fap09: dict[str, float] = {}
    for old, split in split_2009_to_86(bascule).items():
        known = {n: w for n, w in split.items() if n in fap86}
        if known:
            fap09[old] = sum(w * fap86[n] for n, w in known.items()) / sum(known.values())
    if "T2A" in fap09 and "T2B" in fap09:
        fap09["T2Z"] = (fap09["T2A"] + fap09["T2B"]) / 2
    return fap86, fap09


def describe(panel09: EmploymentPanel, z09: dict[str, float]) -> dict[str, Any]:
    """Q1 : pente de la croissance annuelle des parts sur z, par période."""
    out = {}
    for a, b in ((1983, 2013), (1983, 1998), (1998, 2013)):
        g = share_growth(panel09, a, b)
        common = sorted(set(g) & set(z09))
        slope, se = ols_slope([z09[o] for o in common], [g[o] for o in common])
        out[f"{a}-{b}"] = {"b": slope, "se": se, "families": len(common)}
    return out


def run_v4(
    panels: dict[str, EmploymentPanel], z86: dict[str, float], z09: dict[str, float]
) -> dict[str, Any]:
    v3 = published_model()
    z = {**z86, **z09}
    res = evaluate(panels, {"actuel": v3, "canal": TechChannel(v3, z)}, candidate="canal")
    return {"summary": res["summary"], "decision": res["decision"]}


def zscores(
    fap86: dict[str, float], fap09: dict[str, float]
) -> tuple[dict[str, float], dict[str, float]]:
    return standardize(fap86), standardize(fap09)


__all__ = ["describe", "family_rti", "mean", "run_v4", "zscores"]
