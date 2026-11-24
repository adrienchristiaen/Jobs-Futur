"""« Quel scénario la réalité suit-elle ? » (pré-enregistrement v8).

Compare, trimestre après trimestre, les métiers exposés à l'IA et les autres (offres et
demandeurs d'emploi France Travail) aux trajectoires des scénarios, avec un placebo (partages
aléatoires des familles) pour mesurer le bruit. Règles fixées avant calcul (tag prereg-v8)."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Mapping
from typing import Any

START = "2022T4"  # sortie de ChatGPT
CRISIS_DROP = -0.15
DRAWS = 1000


def exposed_split(index: Mapping[str, float], weights: Mapping[str, float]) -> set[str]:
    """Familles au-dessus de la médiane d'exposition pondérée par l'emploi."""
    total, run, out = sum(weights.values()), 0.0, set()
    for c in sorted(index, key=lambda c: -index[c]):
        if run >= total / 2:
            break
        out.add(c)
        run += weights.get(c, 0.0)
    return out


def _years(period: str) -> float:
    return int(period[:4]) + (int(period[-1]) - 1) / 4


def ratio_series(
    hist: Mapping[str, Mapping[str, Any]],
    family_of: Mapping[str, str],
    exposed: set[str],
    query: str,
    nomenclature: str,
) -> dict[str, float]:
    """log(exposés / peu exposés), ramené à 0 au point de départ."""
    a: dict[str, float] = defaultdict(float)
    b: dict[str, float] = defaultdict(float)
    for code, h in hist.items():
        fam = family_of.get(code)
        if fam is None:
            continue
        for p, n in h.get(query, {}).get(nomenclature, {}).items():
            (a if fam in exposed else b)[p] += n
    s = {p: math.log(a[p] / b[p]) for p in a if a[p] > 0 and b.get(p, 0) > 0}
    base = s.get(START, 0.0)
    return {p: v - base for p, v in sorted(s.items())}


def slope_per_year(series: Mapping[str, float], start: str = START) -> float:
    pts = [(_years(p), v) for p, v in series.items() if p >= start]
    if len(pts) < 2:
        return 0.0
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    den = sum((x - mx) ** 2 for x, _ in pts)
    return sum((x - mx) * (y - my) for x, y in pts) / den if den else 0.0


def yoy(hist: Mapping[str, Mapping[str, Any]]) -> float:
    """Variation sur un an des offres (12 mois), tous métiers, au dernier trimestre."""
    tot: dict[str, float] = defaultdict(float)
    for h in hist.values():
        for p, n in h.get("offers", {}).get("TOFF-CUMUL12MOIS", {}).items():
            tot[p] += n
    last = max(tot)
    prev = f"{int(last[:4]) - 1}{last[4:]}"
    return tot[last] / tot[prev] - 1 if tot.get(prev) else 0.0


def placebo_band(
    hist: Mapping[str, Mapping[str, Any]],
    family_of: Mapping[str, str],
    weights: Mapping[str, float],
    query: str,
    nomenclature: str,
    draws: int = DRAWS,
    seed: int = 0,
) -> tuple[float, float]:
    rng = random.Random(seed)
    fams = sorted(weights)
    slopes = []
    for _ in range(draws):
        rng.shuffle(fams)
        group, run = set(), 0.0
        for f in fams:
            if run >= sum(weights.values()) / 2:
                break
            group.add(f)
            run += weights[f]
        slopes.append(slope_per_year(ratio_series(hist, family_of, group, query, nomenclature)))
    slopes.sort()
    return slopes[int(0.05 * draws)], slopes[int(0.95 * draws) - 1]


def verdict(slope: float, band: tuple[float, float], preds: Mapping[str, float]) -> str:
    if band[0] <= slope <= band[1]:
        return "tendance"
    if all(slope * p <= 0 for p in preds.values()):
        return "tendance-plus"
    return min(preds, key=lambda k: abs(slope - preds[k]))


def scenario_gap(families: list[dict[str, Any]], exposed: set[str], key: str) -> float:
    """Écart annuel moyen 2025-2030 entre exposés et peu exposés, par rapport à la tendance."""

    def gap(path_of: Any) -> float:
        a: dict[int, float] = defaultdict(float)
        b: dict[int, float] = defaultdict(float)
        for f in families:
            for y, v in path_of(f):
                (a if f["code"] in exposed else b)[int(y)] += v
        return (math.log(a[2030] / b[2030]) - math.log(a[2025] / b[2025])) / 5

    def scen(f: dict[str, Any]) -> list[tuple[int, float]]:
        s = (f.get("scenarios") or {}).get(key)
        return [(y, v) for y, v in s["path"]] if s else [(y, v) for y, v, *_ in f["outlook"]]

    return gap(scen) - gap(lambda f: [(y, v) for y, v, *_ in f["outlook"]])


def build(
    site: Mapping[str, Any], fiches: Mapping[str, Any], hist: Mapping[str, Any]
) -> dict[str, Any]:
    """Tableau de bord complet, à partir des données du site, des fiches et de l'historique."""
    families = [f for f in site["families"] if f.get("exposure")]
    index = {f["code"]: f["exposure"]["index"] for f in families}
    weights = {f["code"]: float(f["history"][-1][1]) for f in families}
    family_of = {c: f["sub"][:3] for c, f in fiches.items() if f.get("sub", "")[:3] in index}
    exposed = exposed_split(index, weights)
    codes = hist["codes"]
    preds = {k: scenario_gap(families, exposed, k) for k in ("ia-rythme", "ia-chomage")}
    signals: dict[str, dict[str, Any]] = {}
    for name, query, nom, sign in [
        ("offers", "offers", "TOFF-CUMUL12MOIS", 1),
        ("seekers", "seekers", "ABC", -1),
    ]:
        series = ratio_series(codes, family_of, exposed, query, nom)
        lo, hi = placebo_band(codes, family_of, weights, query, nom)
        band = (sign * lo, sign * hi) if sign > 0 else (-hi, -lo)
        slope = sign * slope_per_year(series)
        signals[name] = {
            "slope": round(slope, 4),
            "band": [round(band[0], 4), round(band[1], 4)],
            "verdict": verdict(slope, band, preds),
            "series": [[p, round(v, 4)] for p, v in series.items()],
        }
    change = yoy(codes)
    v1, v2 = signals["offers"]["verdict"], signals["seekers"]["verdict"]
    return {
        "start": START,
        "last": max(p for s in signals.values() for p, _ in s["series"]),
        "predictions": {k: round(v, 4) for k, v in preds.items()},
        "signals": signals,
        "crisis": {
            "yoy": round(change, 4),
            "verdict": "crise" if change < CRISIS_DROP else "pas-de-crise",
        },
        "verdict": v1 if v1 == v2 else "contradictoires",
        "exposed_share": round(sum(weights[c] for c in exposed) / sum(weights.values()), 3),
    }
