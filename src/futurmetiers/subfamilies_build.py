"""Test v5 (docs/preregistration/2026-11-21-v5-sous-familles.md) : à l'échelle des
sous-familles, la tendance propre fait-elle mieux que la part dans la famille ?"""

from __future__ import annotations

from typing import Any

from futurmetiers.domain.fragility import fragility
from futurmetiers.domain.outlook import project_outlook
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel
from futurmetiers.domain.subfamilies import BorrowedBand, ParentSplitModel, children_of
from futurmetiers.improvements_build import evaluate

MIN_RUNS = 3


def candidates_v5(published: ProjectionModel) -> dict[str, ProjectionModel]:
    return {"actuel": ParentSplitModel(published), "propre": published}


def candidates_v5b(published: ProjectionModel) -> dict[str, ProjectionModel]:
    split = ParentSplitModel(published)
    return {"actuel": split, "b+zone": BorrowedBand(split, published)}


def evaluate_v5(panel: EmploymentPanel, published: ProjectionModel) -> dict[str, Any]:
    res = evaluate({"FAP 2021 sous-familles": panel}, candidates_v5(published), "propre")
    if res["summary"]["propre"]["runs"] < MIN_RUNS:
        res["decision"] = {"chosen": "actuel", "reasons": ["moins de 3 essais possibles"]}
    return res


def evaluate_v5b(panel: EmploymentPanel, published: ProjectionModel) -> dict[str, Any]:
    res = evaluate({"FAP 2021 sous-familles": panel}, candidates_v5b(published), "b+zone")
    base, cand = res["summary"]["actuel"], res["summary"]["b+zone"]
    why = []
    if not 0.70 <= cand["coverage"] <= 0.90:
        why.append("couverture hors 70–90 %")
    if cand["score"] >= base["score"]:
        why.append("zone probable pas meilleure")
    res["decision"] = {"chosen": "actuel" if why else "b+zone", "reasons": why}
    return res


def published_subfamily_model(published: ProjectionModel, v5b: dict[str, Any]) -> ProjectionModel:
    """Modèle affiché pour les sous-familles, selon les décisions v5 puis v5b."""
    return candidates_v5b(published)[str(v5b["decision"]["chosen"])]


def chosen_model(decision: dict[str, Any], published: ProjectionModel) -> ProjectionModel:
    return candidates_v5(published)[str(decision["chosen"])]


def subfamily_rows(
    panel: EmploymentPanel, labels: dict[str, str], model: ProjectionModel, years: int
) -> dict[str, list[dict[str, Any]]]:
    """Pour chaque famille d'au moins deux sous-familles : historique, projection (effectifs)
    et fragilité de chaque sous-famille, la plus grosse d'abord."""
    outlook = project_outlook(model, panel, years)
    last = max(panel.years())
    total = panel.total(last)
    out: dict[str, list[dict[str, Any]]] = {}
    for fam, codes in children_of(panel.occupations_in(last)).items():
        if len(codes) < 2:
            continue
        rows = []
        for code in sorted(codes, key=lambda c: -panel.employment(c, last)):
            history = [
                [y, panel.employment(code, y)]
                for y in panel.years()
                if code in panel.occupations_in(y)
            ]
            rows.append(
                {
                    "code": code,
                    "label": labels.get(code, code),
                    "history": history,
                    "outlook": [
                        [
                            p.year,
                            round(p.share * total),
                            round(p.lower * total),
                            round(p.upper * total),
                        ]
                        for p in outlook.get(code, [])
                    ],
                    "fragile": fragility([(int(y), float(v)) for y, v in history]),
                }
            )
        out[fam] = rows
    return out
