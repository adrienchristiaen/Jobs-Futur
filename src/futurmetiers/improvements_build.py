"""Évaluation des améliorations v2 (docs/preregistration/2026-11-21-ameliorations-v2.md)."""

from __future__ import annotations

from statistics import mean
from typing import Any

from futurmetiers.domain.baselines import (
    CombinationModel,
    DampedTrendShareModel,
    EmpiricalBand,
    NaiveShareModel,
)
from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.improvements import FamilyBand, ShrunkDampedModel, interval_score
from futurmetiers.domain.long_horizon import HorizonSwitch, ScaledBand
from futurmetiers.domain.metrics import interval_coverage, sum_abs_share_diff_pp
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel

DATA_LAG = 1
HORIZONS = (5, 10, 15)


def _switch(point: ProjectionModel) -> ProjectionModel:
    return HorizonSwitch(EmpiricalBand(point, 0.8), ScaledBand(point, 6, 0.5, 0.8), 6)


def candidates() -> dict[str, ProjectionModel]:
    damped = DampedTrendShareModel(lookback=5, phi=0.8)
    shrunk = ShrunkDampedModel(lookback=5, phi=0.8)
    combo = CombinationModel(
        (NaiveShareModel(), damped, DampedTrendShareModel(lookback=10, phi=0.9))
    )
    return {
        "actuel": _switch(damped),
        "zone-par-metier": FamilyBand(damped),
        "retrecissement": _switch(shrunk),
        "retrecissement+zone": FamilyBand(shrunk),
        "combinaison+zone": FamilyBand(combo),
    }


def _run(model: ProjectionModel, panel: EmploymentPanel, origin: int, h: int) -> dict[str, float]:
    known, target = origin - DATA_LAG, origin + h
    history = panel.until(known)
    forecasts = model.project(history, target)
    actual = panel.shares(target)
    now = history.shares(known)
    forecasts = {o: f for o, f in forecasts.items() if o in actual}
    decided = sum(
        (f.lower or 0.0) > now.get(o, 0) or (f.upper or 1.0) < now.get(o, 0)
        for o, f in forecasts.items()
    )
    return {
        "error": sum_abs_share_diff_pp(forecasts, {o: actual[o] for o in forecasts}),
        "coverage": interval_coverage(forecasts, {o: actual[o] for o in forecasts}) or 0.0,
        "score": interval_score(forecasts, actual),
        "decided": decided / len(forecasts),
    }


def evaluate(
    panels: dict[str, EmploymentPanel],
    models: dict[str, ProjectionModel] | None = None,
    candidate: str = "combinaison",
) -> dict[str, Any]:
    models = models or candidates()
    runs: dict[str, list[dict[str, Any]]] = {name: [] for name in models}
    for series, panel in panels.items():
        years = panel.years()
        for h in HORIZONS:
            for origin in years:
                if origin - DATA_LAG not in years or origin + h not in years:
                    continue
                try:
                    results = {n: _run(m, panel, origin, h) for n, m in models.items()}
                except (InsufficientHistoryError, ValueError):
                    continue  # origine non commune à tous les candidats
                for n, r in results.items():
                    runs[n].append({"series": series, "origin": origin, "horizon": h, **r})
    summary = {
        n: {k: mean(r[k] for r in rs) for k in ("error", "coverage", "score", "decided")}
        | {"runs": len(rs)}
        for n, rs in runs.items()
    }
    decision = decide(summary) if "zone-par-metier" in summary else decide_v3(summary, candidate)
    return {"summary": summary, "decision": decision, "runs": runs}


def decide(summary: dict[str, dict[str, float]]) -> dict[str, Any]:
    base = summary["actuel"]
    passing = []
    reasons: dict[str, list[str]] = {}
    for name, s in summary.items():
        if name == "actuel":
            continue
        why = []
        if s["error"] > base["error"]:
            why.append("projection moins juste")
        if s["score"] >= base["score"]:
            why.append("score d'intervalle pas meilleur")
        if not 0.70 <= s["coverage"] <= 0.90:
            why.append("couverture hors 70–90 %")
        reasons[name] = why
        if not why:
            passing.append(name)
    order = list(summary)
    passing.sort(key=lambda n: (summary[n]["score"], order.index(n)))
    chosen = "actuel"
    if passing:
        best = summary[passing[0]]["score"]
        close = [n for n in passing if summary[n]["score"] <= best * 1.01]
        chosen = min(close, key=order.index)
    return {"chosen": chosen, "passing": passing, "reasons": reasons}


def candidates_v3() -> dict[str, ProjectionModel]:
    """v3 (2026-11-21) : la combinaison projette, la zone est calibrée sur la tendance amortie
    (plus d'origines testables qu'en v2, où la combinaison calibrait aussi sa zone)."""
    damped = DampedTrendShareModel(lookback=5, phi=0.8)
    combo = CombinationModel(
        (NaiveShareModel(), damped, DampedTrendShareModel(lookback=10, phi=0.9))
    )
    return {
        "actuel": FamilyBand(damped),
        "combinaison": FamilyBand(combo, calibrate_with=damped),
    }


def decide_v3(
    summary: dict[str, dict[str, float]], candidate: str = "combinaison"
) -> dict[str, Any]:
    """Règle des v3 et v4 : un candidat contre le modèle publié."""
    base, cand = summary["actuel"], summary[candidate]
    why = []
    if cand["error"] >= base["error"]:
        why.append("projection pas plus juste")
    if cand["score"] > base["score"]:
        why.append("zone probable moins bonne")
    if not 0.70 <= cand["coverage"] <= 0.90:
        why.append("couverture hors 70–90 %")
    return {"chosen": "actuel" if why else candidate, "reasons": why}
