"""Lecteurs des sources complémentaires : autres mesures d'exposition, salaires, Métiers 2030,
recensement par région et contours des régions."""

from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from statistics import mean
from typing import Any

# ---- mesures d'exposition (codes SOC américains → ISCO-08) ----


def read_soc_isco(path: Path) -> dict[str, list[str]]:
    """Correspondance SOC 2010 → ISCO-08 (BLS, reprise par le paquet iscoCrosswalks)."""
    out: dict[str, list[str]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            out[r["soc2010"]].append(r["isco08"])
    return dict(out)


def soc_to_isco(scores: dict[str, float], soc_isco: dict[str, list[str]]) -> dict[str, float]:
    """Moyenne simple des métiers américains rattachés à chaque profession ISCO."""
    acc: dict[str, list[float]] = defaultdict(list)
    for soc, value in scores.items():
        for isco in soc_isco.get(soc, []):
            acc[isco].append(value)
    return {isco: mean(v) for isco, v in acc.items()}


def read_aioe(path: Path) -> dict[str, float]:
    """Felten, Raj et Seamans (2021) : exposition des métiers à l'IA (toutes formes d'IA)."""
    from python_calamine import CalamineWorkbook

    rows = CalamineWorkbook.from_path(str(path)).get_sheet_by_name("Appendix A").to_python()
    return {str(r[0]).strip(): float(str(r[2])) for r in rows[1:] if r[0] and r[2] != ""}


def read_gpts(path: Path, column: str = "dv_rating_beta") -> dict[str, float]:
    """Eloundou et al. (2024, Science) : part des tâches qu'un modèle de langage accélère
    (mesure β, notée par GPT-4). Codes O*NET agrégés au code SOC à 6 chiffres."""
    acc: dict[str, list[float]] = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as handle:
        for r in csv.DictReader(handle):
            acc[r["O*NET-SOC Code"][:7]].append(float(r[column]))
    return {soc: mean(v) for soc, v in acc.items()}


def read_anthropic(path: Path) -> dict[str, float]:
    """Anthropic Economic Index : exposition observée (usage réel de Claude) par métier."""
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["occ_code"]: float(r["observed_exposure"]) for r in csv.DictReader(handle)}


# ---- salaires (Insee, base Tous salariés 2023, fichier salariés au 1/12) ----

BTS_BOUNDS = [
    0, 200, 500, 1000, 1500, 2000, 3000, 4000, 6000, 8000, 10000, 12000, 14000, 16000,
    18000, 20000, 22000, 24000, 26000, 28000, 30000, 35000, 40000, 50000,
]  # fmt: skip


def read_bts(path: Path) -> list[tuple[str, str, int, float]]:
    """(PCS-ESE, région du lieu de travail, tranche de salaire net annuel, poids).
    Champ : temps complet, présent toute l'année, emploi ordinaire, poste principal."""
    import duckdb

    query = f"""
        SELECT lower(PCS), REGT, CAST(TRNNETO AS INTEGER), SUM(POND)
        FROM read_parquet('{path}')
        WHERE CPFD = 'C' AND DUREE >= 360 AND TYP_EMPLOI = 'O' AND FILT = '1'
          AND PCS IS NOT NULL AND TRNNETO IS NOT NULL
        GROUP BY ALL"""
    relation = duckdb.sql(query)
    if relation is None:
        raise ValueError(f"lecture impossible : {path}")
    return [(str(p), str(r or ""), int(t), float(w)) for p, r, t, w in relation.fetchall()]


def read_pcs2003_pcs2020(path: Path) -> dict[str, dict[str, float]]:
    """Matrice probabiliste Insee PCS 2003 → PCS 2020 (cases « ns » et « a » écartées)."""
    acc: dict[str, dict[str, float]] = defaultdict(dict)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        for r in csv.DictReader(handle, delimiter=";"):
            pct = r["pct"].replace(",", ".")
            try:
                value = float(pct)
            except ValueError:
                continue
            acc[r["PCS2003"].strip().lower()][r["PCS2020"].strip()] = value
    return {k: {c: v / sum(d.values()) for c, v in d.items()} for k, d in acc.items() if d}


def ese_split(
    codes: Iterable[str], p2003: dict[str, dict[str, float]]
) -> dict[str, dict[str, float]]:
    """PCS-ESE 2017 → PCS 2020. Un code ESE absent de la PCS 2003 (sous-code propre aux
    employeurs) prend la moyenne des codes PCS 2003 de même préfixe à 3 caractères."""
    out = {}
    for code in codes:
        if code in p2003:
            out[code] = p2003[code]
            continue
        siblings = [d for k, d in p2003.items() if k[:3] == code[:3]]
        if siblings:
            acc: dict[str, float] = defaultdict(float)
            for d in siblings:
                for c, v in d.items():
                    acc[c] += v / len(siblings)
            out[code] = dict(acc)
    return out


# ---- Métiers 2030 (France Stratégie et Dares, 2022) ----

M2030_FIELDS = ("employment_2019", "net_creation", "retirements", "needs", "young", "gap")


def read_metiers2030(path: Path) -> dict[str, dict[str, float]]:
    """Tableau de synthèse A, scénario de référence, en milliers → en personnes."""
    from python_calamine import CalamineWorkbook

    rows = (
        CalamineWorkbook.from_path(str(path))
        .get_sheet_by_name("Annexe 4 -Tableau de synthèse A")
        .to_python()
    )
    out = {}
    for r in rows:
        code = str(r[1]).strip()
        if len(code) == 3 and code[0].isalpha():
            out[code] = {f: float(str(r[4 + i])) * 1000 for i, f in enumerate(M2030_FIELDS)}
    return out


REGION_CODES = {
    "Île-de-France": "11", "Centre-Val de Loire": "24", "Bourgogne-Franche-Comté": "27",
    "Normandie": "28", "Hauts-de-France": "32", "Grand Est": "44", "Pays de la Loire": "52",
    "Bretagne": "53", "Nouvelle Aquitaine": "75", "Nouvelle-Aquitaine": "75", "Occitanie": "76",
    "Auvergne-Rhône-Alpes": "84", "Provence-Alpes-Côte d'Azur": "93", "Corse": "94",
}  # fmt: skip


def read_metiers2030_regions(path: Path) -> dict[str, dict[str, float]]:
    """Besoins de recrutement 2019-2030 par région et famille (familles regroupées écartées)."""
    from python_calamine import CalamineWorkbook

    rows = CalamineWorkbook.from_path(str(path)).get_sheet_by_name("données").to_python()
    out: dict[str, dict[str, float]] = defaultdict(dict)
    for r in rows[1:]:
        code, region = str(r[0]).strip(), REGION_CODES.get(str(r[2]).strip())
        if region and len(code) == 3 and r[6] != "" and r[8] != "":
            out[region][code] = (float(str(r[6])) + float(str(r[8]))) * 1000  # créations + départs
    return dict(out)


# ---- recensement par région ----


def read_census_by_region(paths: Iterable[Path]) -> dict[str, dict[str, float]]:
    import duckdb

    out: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    for path in paths:
        query = (
            f"SELECT REGION, PROF, SUM(CAST(IPONDI AS DOUBLE)) FROM "
            f"read_csv('{path}', delim=';', header=true, all_varchar=true) "
            f"WHERE PROF <> 'ZZZZ' GROUP BY ALL"
        )
        relation = duckdb.sql(query)
        if relation is None:
            raise ValueError(f"lecture impossible : {path}")
        for region, prof, weight in relation.fetchall():
            out[str(region)][str(prof)] += float(weight)
    return {r: dict(d) for r, d in out.items()}


# ---- contours des régions (géométrie simplifiée, licence ouverte) ----


def region_paths(path: Path, width: float = 600.0, step: float = 0.02) -> dict[str, Any]:
    """GeoJSON des régions → chemins SVG (projection simple corrigée de la latitude)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    lat0 = math.radians(46.5)

    def project(lon: float, lat: float) -> tuple[float, float]:
        return lon * math.cos(lat0), -lat

    rings: list[tuple[str, str, list[list[tuple[float, float]]]]] = []
    for f in data["features"]:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        parts = []
        for poly in polys:
            ring, last = [], None
            for lon, lat in poly[0]:
                if last is None or abs(lon - last[0]) + abs(lat - last[1]) >= step:
                    ring.append(project(lon, lat))
                    last = (lon, lat)
            if len(ring) >= 4:
                parts.append(ring)
        rings.append((f["properties"]["code"], f["properties"]["nom"], parts))
    xs = [x for _, _, ps in rings for p in ps for x, _ in p]
    ys = [y for _, _, ps in rings for p in ps for _, y in p]
    scale = width / (max(xs) - min(xs))
    height = (max(ys) - min(ys)) * scale
    regions = []
    for code, name, parts in rings:
        d = " ".join(
            "M"
            + "L".join(f"{(x - min(xs)) * scale:.1f},{(y - min(ys)) * scale:.1f}" for x, y in p)
            + "Z"
            for p in parts
        )
        regions.append({"code": code, "name": name, "d": d})
    return {"width": width, "height": round(height, 1), "regions": regions}
