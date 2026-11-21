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
    """Effectif au 1er janvier N → année N − 1 de la Dares (moyenne annuelle)."""
    return {int(y) - 1: float(v) for y, v in entry["counts_jan1"].items()}


def by_subfamily(registry: list[dict[str, Any]]) -> dict[str, dict[str, dict[int, float]]]:
    out: dict[str, dict[str, dict[int, float]]] = {}
    for e in registry:
        out.setdefault(str(e["sub"]), {})[str(e["slug"])] = dares_counts(e)
    return out


def candidates_v6(published: ProjectionModel) -> dict[str, ProjectionModel]:
    subfamilies = BorrowedBand(ParentSplitModel(published), published)  # v5b
    return {
        "actuel": BorrowedBand(ParentSplitModel(subfamilies, parent_len=SUB_LEN), published),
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


def profession_rows(
    fine: EmploymentPanel,
    registry: list[dict[str, Any]],
    published: ProjectionModel,
    end_year: int,
) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    """Sous-famille → professions affichées ; et le résumé du test v6."""
    panel, focus = split_panel(fine, by_subfamily(registry))
    test = evaluate_v6(panel, focus, published) if focus else None
    outlook: dict[str, Any] = {}
    if test:
        model = candidates_v6(published)[test["decision"]["chosen"]]
        last = max(panel.years())
        total = panel.total(last)
        outlook = {
            c: [
                [p.year, round(p.share * total), round(p.lower * total), round(p.upper * total)]
                for p in pts
            ]
            for c, pts in project_outlook(model, panel, end_year - last).items()
            if c in focus
        }
    out: dict[str, list[dict[str, Any]]] = {}
    for e in registry:
        code = f"{e['sub']}{SEP}{e['slug']}"
        counts = {int(y): v for y, v in e["counts_jan1"].items()}
        out.setdefault(str(e["sub"]), []).append(
            {
                "slug": e["slug"],
                "label": e["label"],
                "sub": e["sub"],
                "titles": e.get("titles", []),
                "history_jan1": [[y, counts[y]] for y in sorted(counts)],
                "outlook": outlook.get(code, []),
                "tested": code in focus,
                "sources": e["sources"],
                "exercise": e.get("exercise"),
                "drivers": e.get("drivers"),
                "official_projection": e.get("official_projection"),
                "studies": e.get("studies", []),
            }
        )
    meta = (
        {k: test[k] for k in ("summary", "decision", "professions")}
        if test
        else {"professions": []}
    )
    return out, meta
