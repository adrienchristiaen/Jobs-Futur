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


def yoy(
    hist: Mapping[str, Mapping[str, Any]],
    query: str = "offers",
    nomenclature: str = "TOFF-CUMUL12MOIS",
) -> float:
    """Variation sur un an, tous métiers, au dernier trimestre (offres 12 mois par défaut)."""
    tot: dict[str, float] = defaultdict(float)
    for h in hist.values():
        for p, n in h.get(query, {}).get(nomenclature, {}).items():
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


SIGNALS = [("offers", "offers", "TOFF-CUMUL12MOIS", 1), ("seekers", "seekers", "ABC", -1)]


def _signed_band(
    hist: Mapping[str, Any],
    family_of: Mapping[str, str],
    weights: Mapping[str, float],
    query: str,
    nom: str,
    sign: int,
) -> tuple[float, float]:
    """Bande placebo orientée comme le signal (signe inversé pour les demandeurs)."""
    lo, hi = placebo_band(hist, family_of, weights, query, nom)
    return (lo, hi) if sign > 0 else (-hi, -lo)


def signals_for(
    hist: Mapping[str, Any],
    family_of: Mapping[str, str],
    exposed: set[str],
    bands: Mapping[str, tuple[float, float]],
    preds: Mapping[str, float],
) -> dict[str, dict[str, Any]]:
    """S1 (offres) et S2 (demandeurs) pour un partage donné ; le bruit vient de `bands`."""
    out: dict[str, dict[str, Any]] = {}
    for name, query, nom, sign in SIGNALS:
        series = ratio_series(hist, family_of, exposed, query, nom)
        slope = sign * slope_per_year(series)
        band = bands[name]
        out[name] = {
            "slope": round(slope, 4),
            "band": [round(band[0], 4), round(band[1], 4)],
            "verdict": verdict(slope, band, preds),
            "series": [[p, round(v, 4)] for p, v in series.items()],
        }
    return out


def concordance(a: Mapping[str, str], b: Mapping[str, str]) -> str:
    """v12 : les deux mesures d'exposition donnent-elles le même verdict sur chaque signal ?"""
    return "concordent" if all(a[k] == b.get(k) for k in a) else "divergent"


def seekers_threshold(employment: float, annual_drop: float, seekers: float) -> float:
    """v9 : moitié de la hausse annuelle des demandeurs prévue par la Rupture IA, si chaque emploi
    perdu devient un demandeur d'emploi."""
    return employment * annual_drop / seekers / 2


def recession(growth: Mapping[str, float]) -> tuple[bool, str | None]:
    """v10 : les deux derniers trimestres publiés en recul (taux arrondis officiels) ; renvoie
    aussi le premier trimestre de l'épisode de recul en cours."""
    periods = sorted(growth)
    if len(periods) < 2 or not (growth[periods[-1]] < 0 and growth[periods[-2]] < 0):
        return False, None
    i = len(periods) - 1
    while i > 0 and growth[periods[i - 1]] < 0:
        i -= 1
    return True, periods[i]


DEFAULT_CRISIS_START = 2027


def verdict_v10(v9: str, in_recession: bool) -> str:
    return "crise" if in_recession and v9 in {"tendance", "ia-rythme"} else v9


def crisis_start(growth: Mapping[str, float] | None) -> int:
    """v10 : le scénario Crise démarre l'année où commence la récession constatée."""
    found, start = recession(growth or {})
    return int(start[:4]) if found and start else DEFAULT_CRISIS_START


OUT = {"ia-rythme", "ia-chomage"}  # verdicts « hors de la marge du hasard, exposés en recul »


def global_verdict(signals: Mapping[str, str], s3: float, s4: float, threshold: float) -> str:
    """Règle v9 (tag prereg-v9)."""
    exposed_down = signals["offers"] in OUT or signals["seekers"] in OUT
    if s4 < threshold:
        return "ia-rythme" if exposed_down else "tendance"
    offers_out = signals["offers"] in OUT
    crisis = s3 < CRISIS_DROP
    if offers_out and crisis:
        return "crise-ou-rupture"
    if offers_out:
        return "ia-chomage"
    return "crise"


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
    site: Mapping[str, Any],
    fiches: Mapping[str, Any],
    hist: Mapping[str, Any],
    gdp: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Tableau de bord complet, à partir des données du site, des fiches et de l'historique."""
    families = [f for f in site["families"] if f.get("exposure")]
    index = {f["code"]: f["exposure"]["index"] for f in families}
    weights = {f["code"]: float(f["history"][-1][1]) for f in families}
    family_of = {c: f["sub"][:3] for c, f in fiches.items() if f.get("sub", "")[:3] in index}
    exposed = exposed_split(index, weights)
    codes = hist["codes"]
    preds = {k: scenario_gap(families, exposed, k) for k in ("ia-rythme", "ia-chomage")}
    bands = {
        name: _signed_band(codes, family_of, weights, q, nom, sign)
        for name, q, nom, sign in SIGNALS
    }
    signals = signals_for(codes, family_of, exposed, bands, preds)
    change = yoy(codes)
    v1, v2 = signals["offers"]["verdict"], signals["seekers"]["verdict"]
    # v9 : emploi total (demandeurs tous métiers) ; baisse annuelle de la Rupture IA 2026-2031
    employment = sum(weights.values())
    mass = sum(
        v for f in families for y, v in f["scenarios"]["ia-chomage"]["path"] if int(y) == 2031
    )
    base = sum(
        v for f in families for y, v in f["scenarios"]["ia-chomage"]["path"] if int(y) == 2026
    )
    drop = 1 - (mass / base) ** (1 / 5) if base else 0.0
    seekers_now = sum(
        max(h.get("seekers", {}).get("ABC", {}).items(), default=("", 0))[1] for h in codes.values()
    )
    threshold = seekers_threshold(employment, drop, seekers_now) if seekers_now else 0.0
    s4 = yoy(codes, "seekers", "ABC")
    return {
        "start": START,
        "last": max(p for s in signals.values() for p, _ in s["series"]),
        "predictions": {k: round(v, 4) for k, v in preds.items()},
        "signals": signals,
        "crisis": {
            "yoy": round(change, 4),
            "verdict": "crise" if change < CRISIS_DROP else "pas-de-crise",
        },
        "verdict_v8": v1 if v1 == v2 else "contradictoires",
        "total": {"seekers_yoy": round(s4, 4), "threshold": round(threshold, 4)},
        "verdict_v9": (v9 := global_verdict({"offers": v1, "seekers": v2}, change, s4, threshold)),
        "gdp": _gdp_signal(gdp),
        "verdict": verdict_v10(v9, recession(gdp["growth"])[0] if gdp else False),
        "exposed_share": round(sum(weights[c] for c in exposed) / sum(weights.values()), 3),
        "v12": _observed(families, weights, codes, family_of, bands, signals),
    }


def _observed(
    families: list[dict[str, Any]],
    weights: Mapping[str, float],
    codes: Mapping[str, Any],
    family_of: Mapping[str, str],
    bands: Mapping[str, tuple[float, float]],
    oit: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any] | None:
    """v12 : mêmes calculs, partage selon l'exposition observée (Anthropic) au lieu de l'OIT."""
    usage = {f["code"]: f["measures"]["usage"] for f in families if f.get("measures")}
    if not usage:
        return None
    exposed = exposed_split(usage, {c: weights[c] for c in usage})
    preds = {k: scenario_gap(families, exposed, k) for k in ("ia-rythme", "ia-chomage")}
    signals = signals_for(codes, family_of, exposed, bands, preds)
    verdicts = {k: v["verdict"] for k, v in signals.items()}
    return {
        "signals": {k: {"slope": v["slope"], "verdict": v["verdict"]} for k, v in signals.items()},
        "concordance": concordance({k: v["verdict"] for k, v in oit.items()}, verdicts),
        "overlap": round(
            len(
                exposed
                & exposed_split({f["code"]: f["exposure"]["index"] for f in families}, weights)
            )
            / len(exposed),
            3,
        ),
    }


def _gdp_signal(gdp: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not gdp:
        return None
    growth = gdp["growth"]
    last4 = sorted(growth)[-4:]
    level = gdp.get("level", {})
    lv = sorted(level)
    found, start = recession(growth)
    return {
        "quarters": [[p, growth[p]] for p in last4],
        "recession": found,
        "since": start,
        "levels_down": len(lv) >= 3 and level[lv[-1]] < level[lv[-2]] < level[lv[-3]],
    }
