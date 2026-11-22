"""Test v6 et données du site pour les professions à registre officiel
(docs/preregistration/2026-11-21-v6-professions-a-registre.md)."""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean
from typing import Any

from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.improvements import interval_score
from futurmetiers.domain.metrics import interval_coverage, sum_abs_share_diff_pp
from futurmetiers.domain.outlook import project_outlook
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel
from futurmetiers.domain.professions import SEP, split_panel
from futurmetiers.domain.subfamilies import BorrowedBand, ParentSplitModel

DATA_LAG = 1
HORIZONS = (5, 10, 15)
MIN_RUNS = 5
SUB_LEN = 5


def read_registry(path: Path) -> list[dict[str, Any]]:
    return list(json.loads(path.read_text(encoding="utf-8"))["professions"])


def dares_counts(entry: dict[str, Any]) -> dict[int, float]:
    """Effectif au 1er janvier N → année N − 1 de la Dares (moyenne annuelle) ;
    effectif annuel (« counts_year ») → même année."""
    if "counts_jan1" in entry:
        return {int(y) - 1: float(v) for y, v in entry["counts_jan1"].items()}
    return {int(y): float(v) for y, v in entry["counts_year"].items()}


def by_subfamily(registry: list[dict[str, Any]]) -> dict[str, dict[str, dict[int, float]]]:
    out: dict[str, dict[str, dict[int, float]]] = {}
    for e in registry:
        out.setdefault(str(e["sub"]), {})[str(e["slug"])] = dares_counts(e)
    return out


def subfamily_model(published: ProjectionModel) -> ProjectionModel:
    """Modèle des sous-familles adopté en v5b."""
    return BorrowedBand(ParentSplitModel(published), published)


def candidates_v6(published: ProjectionModel) -> dict[str, ProjectionModel]:
    return {
        "actuel": BorrowedBand(
            ParentSplitModel(subfamily_model(published), parent_len=SUB_LEN), published
        ),
        "propre": published,
    }


def _run(
    model: ProjectionModel, panel: EmploymentPanel, focus: list[str], origin: int, h: int
) -> dict[str, float]:
    known, target = origin - DATA_LAG, origin + h
    forecasts = model.project(panel.until(known), target)
    actual = panel.shares(target)
    f = {c: forecasts[c] for c in focus if c in forecasts and c in actual}
    a = {c: actual[c] for c in f}
    return {
        "error": sum_abs_share_diff_pp(f, a),
        "coverage": interval_coverage(f, a) or 0.0,
        "score": interval_score(f, a),
    }


def evaluate_v6(
    panel: EmploymentPanel, focus: list[str], published: ProjectionModel
) -> dict[str, Any]:
    models = candidates_v6(published)
    runs: dict[str, list[dict[str, Any]]] = {n: [] for n in models}
    years = panel.years()
    for h in HORIZONS:
        for origin in years:
            if origin - DATA_LAG not in years or origin + h not in years:
                continue
            try:
                res = {n: _run(m, panel, focus, origin, h) for n, m in models.items()}
            except (InsufficientHistoryError, ValueError):
                continue
            for n, r in res.items():
                runs[n].append({"origin": origin, "horizon": h, **r})
    summary = {
        n: {k: mean(r[k] for r in rs) for k in ("error", "coverage", "score")} | {"runs": len(rs)}
        if rs
        else {"error": 0.0, "coverage": 0.0, "score": 0.0, "runs": 0}
        for n, rs in runs.items()
    }
    base, cand = summary["actuel"], summary["propre"]
    why = []
    if cand["runs"] < MIN_RUNS:
        why.append(f"moins de {MIN_RUNS} essais possibles")
    else:
        if cand["error"] >= base["error"]:
            why.append("projection pas plus juste")
        if cand["score"] > base["score"]:
            why.append("zone probable moins bonne")
        if not 0.70 <= cand["coverage"] <= 0.90:
            why.append("couverture hors 70–90 %")
    decision = {"chosen": "actuel" if why else "propre", "reasons": why}
    return {
        "summary": summary,
        "decision": decision,
        "professions": focus,
        "runs": runs,
    }


def _pool(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Regroupe les essais de toutes les professions, puis applique la règle figée."""
    runs: dict[str, list[dict[str, Any]]] = {"actuel": [], "propre": []}
    for r in results:
        for n in runs:
            runs[n] += r["runs"][n]
    summary = {
        n: {k: mean(r[k] for r in rs) for k in ("error", "coverage", "score")} | {"runs": len(rs)}
        if rs
        else {"error": 0.0, "coverage": 0.0, "score": 0.0, "runs": 0}
        for n, rs in runs.items()
    }
    base, cand = summary["actuel"], summary["propre"]
    why = []
    if cand["runs"] < MIN_RUNS:
        why.append(f"moins de {MIN_RUNS} essais possibles")
    else:
        if cand["error"] >= base["error"]:
            why.append("projection pas plus juste")
        if cand["score"] > base["score"]:
            why.append("zone probable moins bonne")
        if not 0.70 <= cand["coverage"] <= 0.90:
            why.append("couverture hors 70–90 %")
    return {
        "summary": summary,
        "decision": {"chosen": "actuel" if why else "propre", "reasons": why},
    }


def _people(points: list[Any], total: float, weight: float = 1.0) -> list[list[int]]:
    return [
        [
            p.year,
            round(p.share * total * weight),
            round(p.lower * total * weight),
            round(p.upper * total * weight),
        ]
        for p in points
    ]


def profession_rows(
    fine: EmploymentPanel,
    registry: list[dict[str, Any]],
    published: ProjectionModel,
    end_year: int,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Sous-famille → professions affichées ; et le résumé du test v6.

    Chaque profession est testée sur son propre panneau (ses années communes avec la Dares),
    puis les essais sont regroupés. Affichage : modèle retenu sur ce panneau si possible ;
    sinon avenir de la sous-famille (panneau complet) × poids de la profession à la dernière
    année commune, avec la zone de la sous-famille."""
    sub_model = subfamily_model(published)
    last_fine = max(fine.years())
    sub_outlook = project_outlook(sub_model, fine, end_year - last_fine)
    tests, kept, own = [], [], {}
    reasons: dict[str, str] = {}
    for e in registry:
        code = f"{e['sub']}{SEP}{e['slug']}"
        years = sorted(y for y in dares_counts(e) if y in fine.years())
        if not years or years != list(range(years[0], years[-1] + 1)):
            reasons[code] = "gaps"
            continue
        one = {str(e["sub"]): {str(e["slug"]): dares_counts(e)}}
        panel, focus = split_panel(fine, one)
        if not focus:
            reasons[code] = "incompatible"
            continue
        kept.append(focus[0])
        tests.append(evaluate_v6(panel, focus, published))
        own[focus[0]] = panel
    test = _pool(tests) if tests else None
    out: dict[str, list[dict[str, Any]]] = {}
    for e in registry:
        sub, code = str(e["sub"]), f"{e['sub']}{SEP}{e['slug']}"
        counts = dares_counts(e)
        outlook: list[list[int]] = []
        if code in own and test:
            panel = own[code]
            last = max(panel.years())
            if test["decision"]["chosen"] == "propre":
                pts = project_outlook(published, panel, end_year - last).get(code, [])
                outlook = _people(pts, panel.total(last))
            else:
                weight = counts[last] / fine.employment(sub, last)
                outlook = _people(sub_outlook.get(sub, []), fine.total(last_fine), weight)
        out.setdefault(sub, []).append(
            {
                "slug": e["slug"],
                "label": e["label"],
                "sub": sub,
                "titles": e.get("titles", []),
                "basis": "jan1" if "counts_jan1" in e else "year",
                "history": [[y, v] for y, v in sorted(_raw_counts(e).items())],
                "outlook": outlook,
                "tested": code in kept,
                "sources": e["sources"],
                "exercise": e.get("exercise"),
                "drivers": e.get("drivers"),
                "official_projection": e.get("official_projection"),
                "studies": e.get("studies", []),
                "other_count": e.get("other_count"),
                "no_projection": reasons.get(code),
                "gap_note": e.get("gap_note"),
            }
        )
    meta = {**test, "professions": kept} if test else {"professions": []}
    return out, meta


def _raw_counts(entry: dict[str, Any]) -> dict[int, float]:
    key = "counts_jan1" if "counts_jan1" in entry else "counts_year"
    return {int(y): float(v) for y, v in entry[key].items()}
