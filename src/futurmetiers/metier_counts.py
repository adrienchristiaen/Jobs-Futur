"""Effectif estimé du groupe statistique le plus fin qui contient un métier.

Recensement 2022 (Insee, 311 professions PCS 2020) réparti entre les 341 familles fines de la
Dares (FAP 2021, niveau 341) avec les probabilités de la table de passage officielle
PCS 2020 → FAP 2021. Aucune source publique ne compte les métiers du ROME un par un.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any


def read_pcs_fap341(path: Path) -> list[tuple[str, str, float]]:
    import openpyxl

    wb = openpyxl.load_workbook(path, read_only=True)
    rows = wb["PCS2020_FAP341"].iter_rows(values_only=True)
    next(rows)
    out = [(str(r[0]).strip(), str(r[2]).strip(), float(r[4])) for r in rows if r and r[0]]
    wb.close()
    return out


def fap341_estimates(
    counts: Mapping[str, float], rows: Iterable[tuple[str, str, float]]
) -> dict[str, float]:
    est: dict[str, float] = defaultdict(float)
    for pcs, fap, proba in rows:
        est[fap] += counts.get(pcs, 0.0) * proba
    return dict(est)


MIN_GROUP_OFFERS = 30
MARGIN = 2.0  # facteur : la part dans les offres n'est pas la part dans l'emploi
THIN = 0.02  # moins de 2 offres par an pour 100 emplois : le groupe recrute surtout autrement


def offer_estimate(group_people: float, offers: int, group_offers: int) -> dict[str, float] | None:
    """Effectif du métier seul ≈ effectif du groupe × sa part des offres d'emploi du groupe.
    Marge ×/÷ 2, bornée par le groupe. Rien si trop peu d'offres pour une part stable."""
    if offers <= 0 or group_offers < MIN_GROUP_OFFERS:
        return None
    share = offers / group_offers
    mid = group_people * share
    return {
        "low": round(mid / MARGIN, -2),
        "mid": round(mid, -2),
        "high": min(round(mid * MARGIN, -2), round(group_people, -2)),
        "share": round(share, 3),
        "offers": offers,
        "group_offers": group_offers,
        "thin": group_offers / group_people < THIN if group_people else True,
    }


def calibrate(cases: list[tuple[float, float]], factor: float = MARGIN) -> dict[str, float]:
    """cases : (vrai chiffre du registre, estimation centrale). Part des vrais chiffres dans la
    fourchette ÷ factor à × factor, et plus petit facteur qui en couvre 70 %."""
    import math

    ratios = sorted(max(t / m, m / t) for t, m in cases if t > 0 and m > 0)
    inside = sum(r <= factor for r in ratios)
    k = math.ceil(0.7 * len(ratios)) - 1
    return {
        "n": len(ratios),
        "inside": inside,
        "coverage": round(inside / len(ratios), 3) if ratios else 0.0,
        "factor_70": round(ratios[k], 2) if ratios else 0.0,
    }


# Professions à registre qui correspondent à une seule fiche ROME 4.0 (pré-enregistrement v7).
REGISTRY_ROME = {
    "kinesitherapeutes": "J1404",
    "orthophonistes": "J1406",
    "ergotherapeutes": "J1403",
    "dieteticiens": "J1402",
    "orthoptistes": "J1407",
    "manipulateurs-radio": "J1306",
    "opticiens": "J1405",
    "audioprothesistes": "J1401",
    "dentistes": "J1103",
    "pharmaciens": "J1202",
    "sages-femmes": "J1104",
    "pedicures-podologues": "J1409",
    "aides-soignants": "J1501",
    "avocats": "K1915",
    "notaires": "K1901",
    "huissiers": "K1905",
    "architectes": "F1101",
    "veterinaires": "A1504",
}
CENSUS_YEAR = 2022
SHARED = 0.8  # en dessous, le métier partage vraiment son groupe


def _near(counts: Mapping[str, float], year: int) -> float:
    best = min(counts, key=lambda y: abs(int(y) - year))
    return float(counts[best])


def calibration_report(
    fiches_dir: Path, registry_path: Path, seekers: Mapping[str, Any]
) -> dict[str, Any]:
    """Compare l'estimation « métier seul » au registre, pour les offres et pour la variante
    demandeurs d'emploi (même groupe, même règle)."""
    import json

    fiches: dict[str, Any] = {}
    for f in sorted(fiches_dir.glob("*.json")):
        fiches.update(json.loads(f.read_text(encoding="utf-8")))
    group_of = {c: v["group"]["code"] for c, v in fiches.items() if "group" in v}
    seek = seekers["counts"]
    seek_group: dict[str, int] = defaultdict(int)
    for code, n in seek.items():
        if code in group_of:
            seek_group[group_of[code]] += n
    registry = json.loads(registry_path.read_text(encoding="utf-8"))["professions"]
    cases = []
    for p in registry:
        code = REGISTRY_ROME.get(p["slug"])
        fiche = fiches.get(code or "")
        if not fiche or "group" not in fiche:
            continue
        counts = p.get("counts_jan1") or p.get("counts_year")
        g = fiche["group"]
        alt = offer_estimate(g["people"], seek.get(code, 0), seek_group[g["code"]])
        cases.append(
            {
                "slug": p["slug"],
                "label": p["label"],
                "rome": code,
                "group": g["code"],
                "registry": _near(counts, (g.get("years") or [CENSUS_YEAR])[-1]),
                "offers_mid": (fiche.get("estimate") or {}).get("mid"),
                "share": (fiche.get("estimate") or {}).get("share"),
                "seekers_mid": alt and alt["mid"],
            }
        )
    out: dict[str, Any] = {"cases": cases}
    for key in ("offers_mid", "seekers_mid"):
        out[key.split("_")[0]] = calibrate([(c["registry"], c[key]) for c in cases if c[key]])
    # Complément (non pré-enregistré) : seuls les cas où le métier ne remplit pas son groupe
    # testent vraiment la part ; les autres testent surtout l'effectif du groupe.
    shared = [
        (c["registry"], c["offers_mid"]) for c in cases if c["offers_mid"] and c["share"] < SHARED
    ]
    out["offers_shared"] = calibrate(shared)
    out["date"] = seekers.get("date", "")
    scored = [c for c in cases if c["offers_mid"]]
    if scored:
        w = max(
            scored,
            key=lambda c: max(c["registry"] / c["offers_mid"], c["offers_mid"] / c["registry"]),
        )
        out["worst"] = {"label": w["label"], "ratio": round(w["offers_mid"] / w["registry"], 2)}
    return out


def _year_ends(periods: Iterable[str]) -> list[str]:
    """Fins d'année (T4), plus le dernier trimestre s'il est plus récent."""
    ps = sorted(set(periods))
    if not ps:
        return []
    out = [p for p in ps if p.endswith("T4")]
    return out if out and out[-1] == ps[-1] else [*out, ps[-1]]


MIN_YOY_OFFERS = 100  # en dessous, la variation sur un an d'un métier est surtout du bruit


def _year_before(period: str) -> str:
    return f"{int(period[:4]) - 1}{period[4:]}"


def latest_change(
    offers: Mapping[str, int], seekers: Mapping[str, int | None]
) -> dict[str, Any] | None:
    """Dernier trimestre connu comparé au même trimestre un an plus tôt, pour un métier :
    offres sur 12 mois et demandeurs d'emploi. Peu fiable si les offres sont trop peu nombreuses."""
    if not offers:
        return None
    last = max(offers)
    before = _year_before(last)
    if not offers.get(before):
        return None

    def change(series: Mapping[str, int | None]) -> float | None:
        now, then = series.get(last), series.get(before)
        return round(now / then - 1, 3) if now is not None and then else None

    return {
        "period": last,
        "offers": offers[last],
        "offers_yoy": change(offers),
        "seekers": seekers.get(last),
        "seekers_yoy": change(seekers),
        "reliable": min(offers[last], offers[before]) >= MIN_YOY_OFFERS,
    }


def market_series(
    hist: Mapping[str, Mapping[str, Any]], group_of: Mapping[str, str]
) -> dict[str, dict[str, Any]]:
    """Pour chaque métier : offres sur 12 mois, demandeurs d'emploi (ABC) et part des offres de
    son groupe, à chaque fin d'année et au dernier trimestre connu. Ce sont des signaux du marché
    du travail du métier, pas des effectifs."""
    offers = {c: h.get("offers", {}).get("TOFF-CUMUL12MOIS", {}) for c, h in hist.items()}
    group_tot: dict[tuple[str, str], int] = defaultdict(int)
    for code, series in offers.items():
        if code in group_of:
            for p, n in series.items():
                group_tot[(group_of[code], p)] += n
    out: dict[str, dict[str, Any]] = {}
    for code, series in offers.items():
        if not series or not any(series.values()) or code not in group_of:
            continue
        periods = _year_ends(series)
        seekers = hist[code].get("seekers", {}).get("ABC", {})
        g = group_of[code]
        out[code] = {
            "periods": periods,
            "offers": [series.get(p, 0) for p in periods],
            "seekers": [seekers.get(p) for p in periods],
            "share": [
                round(series.get(p, 0) / group_tot[(g, p)], 3) if group_tot[(g, p)] else None
                for p in periods
            ],
            "now": latest_change(series, seekers),
            "quarters": {
                "periods": (qs := sorted(series)),
                "offers": [series[p] for p in qs],
                "seekers": [seekers.get(p) for p in qs],
            },
        }
    return out


def latest_counts(hist: Mapping[str, Any], query: str, nomenclature: str) -> dict[str, Any]:
    """Valeur du dernier trimestre commun, pour chaque code (format des fichiers d'offres)."""
    series = {c: h.get(query, {}).get(nomenclature, {}) for c, h in hist["codes"].items()}
    last = max((p for s in series.values() for p in s), default="")
    return {
        "date": last,
        "source": "France Travail, API Marché du travail, mise à jour du "
        + str(hist.get("datMaj", ""))[:10],
        "counts": {c: s[last] for c, s in series.items() if last in s},
    }


def group_series(
    years: Mapping[int, Mapping[str, Any]],
    to2020: Mapping[str, Mapping[str, float]],
    pcs_fap: Iterable[tuple[str, str, float]],
) -> dict[str, Any]:
    """Effectif de chaque groupe fin (FAP 341), recensement par recensement. Les années codées en
    PCS 2003 passent d'abord en PCS 2020 (matrice Insee), d'où une rupture à l'année `break`."""
    rows = list(pcs_fap)
    series: dict[str, dict[int, float]] = defaultdict(dict)
    first_new = None
    for year in sorted(years):
        y = years[year]
        counts: Mapping[str, float] = y["counts"]
        if y["nomenclature"] == "PCS2003":
            bridged: dict[str, float] = defaultdict(float)
            for code, n in counts.items():
                for new, share in to2020.get(code.lower(), {}).items():
                    bridged[new] += n * share
            counts = bridged
        elif first_new is None:
            first_new = year
        for fap, n in fap341_estimates(counts, rows).items():
            series[fap][year] = round(n, 1)
    return {"series": dict(series), "break": first_new}


def attach_history(
    parts: Mapping[str, Mapping[str, dict[str, Any]]], groups: Mapping[str, Any]
) -> None:
    """Ajoute à chaque fiche la courbe de son groupe fin et, les années où l'on a à la fois le
    recensement et les offres, l'estimation du métier seul (groupe × part des offres)."""
    series = groups["series"]
    for fiches in parts.values():
        for fiche in fiches.values():
            g = fiche.get("group")
            if not g or g["code"] not in series:
                continue
            s = series[g["code"]]
            years = sorted(s)
            bridged = g["code"] in groups.get("bridged", series)  # recensement raccordé
            g.update(
                {
                    "years": years,
                    "values": [round(s[y]) for y in years],
                    "break": groups["break"] if bridged else None,
                }
            )
            m = fiche.get("market")
            if not m:
                continue
            share = {
                int(p[:4]): v
                for p, v in zip(m["periods"], m["share"], strict=True)
                if p.endswith("T4") and v
            }
            common = [y for y in years if y in share]
            if common:
                fiche["history"] = {
                    "years": common,
                    "mid": [round(s[y] * share[y], -2) for y in common],
                }
