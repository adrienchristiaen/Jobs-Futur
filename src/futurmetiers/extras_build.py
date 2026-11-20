"""Compléments des fiches : autres mesures d'exposition à l'IA, postes à pourvoir d'ici 2030,
salaires, et vue par région. Chaque bloc est indépendant et documenté sur le site."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from futurmetiers.adapters.exposure_sources import read_dares_pcs_fap, read_insee_pcs_isco
from futurmetiers.adapters.extras_sources import (
    BTS_BOUNDS,
    M2030_FIELDS,
    ese_split,
    read_aioe,
    read_anthropic,
    read_bts,
    read_census_by_region,
    read_gpts,
    read_metiers2030,
    read_metiers2030_regions,
    read_pcs2003_pcs2020,
    read_soc_isco,
    region_paths,
    soc_to_isco,
)
from futurmetiers.domain.exposure import convert_values
from futurmetiers.domain.extras import (
    bracket_quantile,
    convert_counts,
    percentile_ranks,
    scores_by_pcs,
)
from futurmetiers.domain.metrics import spearman

Split = Mapping[str, Mapping[str, float]]
MIN_WAGE_WEIGHT = 1200.0  # ≈ 100 salariés observés (fichier au 1/12)


@dataclass(frozen=True, slots=True)
class ExtrasInputs:
    insee_matrix: Path
    dares_pcs_fap: Path
    census: tuple[Path, ...]
    bascule: Path
    soc_isco: Path
    aioe: Path
    gpts: Path
    anthropic: Path
    metiers2030: Path
    metiers2030_regions: Path
    bts: Path
    pcs2003_2020: Path
    regions_geojson: Path


def split_2009_to_86(bascule: Path) -> dict[str, dict[str, float]]:
    """FAP 2009 (87 familles) → FAP 86, sous-familles à parts égales (même règle qu'ailleurs),
    en gardant T2A et T2B distinctes comme dans Métiers 2030."""
    from python_calamine import CalamineWorkbook

    rows = (
        CalamineWorkbook.from_path(str(bascule)).get_sheet_by_name("FAP2009_FAP86").to_python()[1:]
    )
    acc: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    subs: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        code = str(r[0]).strip()
        acc[code[:3]][str(r[2]).strip()] += float(str(r[4]))
        subs[code[:3]].add(code)
    return {f: {n: v / len(subs[f]) for n, v in d.items()} for f, d in acc.items()}


def _measures(
    inputs: ExtrasInputs,
    counts: Mapping[str, float],
    pcs_fap: Split,
    pcs_isco: Split,
    ilo_index: Mapping[str, float],
) -> tuple[dict[str, dict[str, float]], dict[str, Any]]:
    soc_isco = read_soc_isco(inputs.soc_isco)
    sources = {
        "aioe": read_aioe(inputs.aioe),
        "gpt": read_gpts(inputs.gpts),
        "usage": read_anthropic(inputs.anthropic),
    }
    by_measure: dict[str, dict[str, float]] = {"oit": dict(ilo_index)}
    for key, soc_scores in sources.items():
        isco_scores = soc_to_isco(soc_scores, soc_isco)
        pcs_scores = scores_by_pcs(pcs_isco, isco_scores)
        by_measure[key] = convert_values(pcs_scores, pcs_fap, counts)
    families = set.intersection(*(set(v) for v in by_measure.values()))
    ranks = {k: percentile_ranks({f: v[f] for f in families}) for k, v in by_measure.items()}
    keys = list(by_measure)
    order = sorted(families)
    agreement = {
        f"{a}|{b}": spearman([by_measure[a][f] for f in order], [by_measure[b][f] for f in order])
        for i, a in enumerate(keys)
        for b in keys[i + 1 :]
    }
    per_family = {f: {k: round(ranks[k][f], 3) for k in keys} for f in families}
    return per_family, {"keys": keys, "agreement": agreement, "families": len(families)}


def _wages(
    inputs: ExtrasInputs, pcs_fap: Split
) -> tuple[dict[str, dict[str, list[float]]], dict[str, list[float]]]:
    rows = read_bts(inputs.bts)
    to2020 = ese_split({r[0] for r in rows}, read_pcs2003_pcs2020(inputs.pcs2003_2020))
    n = len(BTS_BOUNDS)
    by_region: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: defaultdict(lambda: [0.0] * n)
    )
    national: dict[str, list[float]] = defaultdict(lambda: [0.0] * n)
    for ese, region, bracket, weight in rows:
        for pcs, p1 in to2020.get(ese, {}).items():
            for fap, p2 in pcs_fap.get(pcs, {}).items():
                w = weight * p1 * p2
                national[fap][bracket] += w
                by_region[fap][region][bracket] += w
    return {f: dict(d) for f, d in by_region.items()}, dict(national)


def _monthly(weights: list[float]) -> dict[str, float | None] | None:
    if sum(weights) < MIN_WAGE_WEIGHT:
        return None

    def q(p: float) -> float | None:
        v = bracket_quantile(weights, BTS_BOUNDS, p)
        return None if v is None else round(v / 12, -1)

    return {"p25": q(0.25), "median": q(0.5), "p75": q(0.75)}


COHERENCE = (0.6, 1.5)  # emploi 2019 converti / emploi 2022 recensé


def _outlook(
    m2030: Mapping[str, Mapping[str, float]], fap: str, census: float
) -> dict[str, float] | None:
    """Projection Métiers 2030 de la famille, écartée si la conversion de nomenclature la
    rend douteuse (familles regroupées autrement dans l'étude)."""
    emp = m2030["employment_2019"].get(fap)
    if not emp or not census or not COHERENCE[0] <= emp / census <= COHERENCE[1]:
        return None
    return {k: round(m2030[k][fap], -2) for k in M2030_FIELDS}


def build_extras(inputs: ExtrasInputs, ilo_index: Mapping[str, float]) -> dict[str, Any]:
    pcs_fap = read_dares_pcs_fap(inputs.dares_pcs_fap)
    pcs_isco = read_insee_pcs_isco(inputs.insee_matrix)
    by_region_pcs = read_census_by_region(inputs.census)
    counts: dict[str, float] = defaultdict(float)
    for d in by_region_pcs.values():
        for pcs, n in d.items():
            counts[pcs] += n

    measures, measures_meta = _measures(inputs, counts, pcs_fap, pcs_isco, ilo_index)

    split = split_2009_to_86(inputs.bascule)
    national_2030 = read_metiers2030(inputs.metiers2030)
    m2030 = {
        field: convert_counts({c: v[field] for c, v in national_2030.items()}, split)
        for field in M2030_FIELDS
    }
    regional_2030 = {
        r: convert_counts(v, split)
        for r, v in read_metiers2030_regions(inputs.metiers2030_regions).items()
    }

    wages_region, wages_nat = _wages(inputs, pcs_fap)
    all_weights = [sum(w[i] for w in wages_nat.values()) for i in range(len(BTS_BOUNDS))]

    geo = region_paths(inputs.regions_geojson)
    region_codes = [r["code"] for r in geo["regions"]]
    fam_region = {r: convert_counts(by_region_pcs.get(r, {}), pcs_fap) for r in region_codes}
    region_total = {r: sum(v.values()) for r, v in fam_region.items()}
    fam_total = convert_counts(counts, pcs_fap)
    grand = sum(region_total.values())

    per_family: dict[str, dict[str, Any]] = {}
    for fap, total in fam_total.items():
        regions = {}
        for r in region_codes:
            emp = fam_region[r].get(fap, 0.0)
            spec = (emp / region_total[r]) / (total / grand) if total and region_total[r] else None
            wage = _monthly(wages_region.get(fap, {}).get(r, [0.0] * len(BTS_BOUNDS)))
            regions[r] = {
                "emp": round(emp, -1),
                "spec": round(spec, 2) if spec is not None else None,
                "wage": wage["median"] if wage else None,
                "needs": round(regional_2030[r][fap], -2)
                if fap in regional_2030.get(r, {})
                else None,
            }
        per_family[fap] = {
            "measures": measures.get(fap),
            "outlook_2030": _outlook(m2030, fap, total),
            "wages": _monthly(wages_nat.get(fap, [0.0] * len(BTS_BOUNDS))),
            "regions": regions,
        }
    meta = {
        "measures": measures_meta,
        "wages_all": _monthly(all_weights),
        "regions": geo,
        "metiers2030_total_needs": round(sum(v["needs"] for v in national_2030.values()), -3),
    }
    return {"per_family": per_family, "meta": meta}


def default_inputs(raw: Path, census: tuple[Path, ...], bascule: Path) -> ExtrasInputs:
    """Noms de fichiers attendus dans data/raw (voir data/README.md)."""
    mappings = Path(__file__).resolve().parents[2] / "data" / "mappings"
    return ExtrasInputs(
        insee_matrix=raw / "insee_pcs2020_isco08.csv",
        dares_pcs_fap=raw / "pcs2020_fap2021.xlsx",
        census=census,
        bascule=bascule,
        soc_isco=mappings / "soc2010_isco08.csv",
        aioe=raw / "aioe.xlsx",
        gpts=raw / "gpts.csv",
        anthropic=raw / "anthropic_job_exposure.csv",
        metiers2030=raw / "metiers2030_national.xlsx",
        metiers2030_regions=raw / "metiers2030_regions.xlsx",
        bts=raw / "bts_salaries_2023.parquet",
        pcs2003_2020=raw / "insee_pcs2003_pcs2020.csv",
        regions_geojson=raw / "regions.geojson",
    )


def attach_extras(data: dict[str, Any], inputs: ExtrasInputs) -> None:
    families: list[dict[str, Any]] = data["families"]
    ilo = {f["code"]: f["exposure"]["index"] for f in families if f.get("exposure")}
    extras = build_extras(inputs, ilo)
    data["meta"]["extras"] = extras["meta"]
    for f in families:
        f.update(extras["per_family"].get(f["code"], {}))
