"""Service applicatif : assemble les données du site à partir des fichiers Dares.

Le modèle publié est EXACTEMENT celui testé (tendance amortie 5 ans, φ = 0,8, fourchette
empirique à 80 %), et les scores de validation sont recalculés ici, pas recopiés à la main.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any, cast

from futurmetiers.adapters.csv_source import CsvEmploymentSource
from futurmetiers.adapters.dares_fap import (
    extract_age_shares,
    extract_labels,
    extract_level,
    read_age_xlsx,
    read_dares_xlsx,
)
from futurmetiers.adapters.dares_fap2009 import extract_fap2009, read_fap2009_xls
from futurmetiers.adapters.site_export import FamilyInfo, build_payload
from futurmetiers.domain.backtest import BacktestResult, run_backtest
from futurmetiers.domain.baselines import (
    CombinationModel,
    DampedTrendShareModel,
    EmpiricalBand,
    NaiveShareModel,
)
from futurmetiers.domain.fragility import fragility
from futurmetiers.domain.gate import GateCriteria, evaluate_gate
from futurmetiers.domain.improvements import FamilyBand
from futurmetiers.domain.long_horizon import HorizonSwitch, ScaledBand
from futurmetiers.domain.outlook import project_outlook
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel
from futurmetiers.public_scenarios import attach_public_scenarios
from futurmetiers.scenario_build import ScenarioInputs, build_scenarios

AGE_PERIOD = "2023-2025"
OLD_DATA = "Dares FAP 2009 (séries d'époque)"
SENIOR, YOUNG = "55 ans et plus", "Moins de 30 ans"


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def tested_v1_model() -> ProjectionModel:
    """Modèle des tests de novembre 2026 (v1) : tendance amortie, zone commune à tous les
    métiers. Les cartes « tests sur le passé » le gardent tel quel."""
    point = DampedTrendShareModel(lookback=5, phi=0.8)
    return HorizonSwitch(
        EmpiricalBand(point, coverage=0.8),
        ScaledBand(point, base_horizon=6, power=0.5, coverage=0.8),
        max_short=6,
    )


def published_model() -> ProjectionModel:
    """v3 (2026-11-21) : projection = moyenne de trois méthodes simples (part constante,
    tendances amorties sur 5 et 10 ans) ; zone probable propre à chaque métier, calibrée sur
    la tendance amortie, jamais plus étroite pour les métiers publics.
    Voir docs/resultats/2026-11-21-ameliorations-v2.md et 2026-11-21-v3-combinaison.md."""
    damped = DampedTrendShareModel(lookback=5, phi=0.8)
    combo = CombinationModel(
        (NaiveShareModel(), damped, DampedTrendShareModel(lookback=10, phi=0.9))
    )
    return FamilyBand(combo, calibrate_with=damped)


def _validation_entry(
    name: str, data: str, panel: EmploymentPanel, origins: Sequence[int], decisive: bool
) -> dict[str, object]:
    def run(model: ProjectionModel) -> list[BacktestResult]:
        return [run_backtest(model, panel, o, 5, data_lag=1) for o in origins]

    naive, model = run(NaiveShareModel()), run(tested_v1_model())
    decision = evaluate_gate(model, naive, GateCriteria())
    return {
        "name": name,
        "data": data,
        "periods": [f"{r.known_year}→{r.target_year}" for r in model],
        "decisive": decisive,
        "naive_error": round(_mean([r.sum_abs_diff_pp for r in naive]), 2),
        "model_error": round(_mean([r.sum_abs_diff_pp for r in model]), 2),
        "wins": sum(
            m.sum_abs_diff_pp < n.sum_abs_diff_pp for m, n in zip(model, naive, strict=True)
        ),
        "runs": len(model),
        "coverage": round(_mean([r.coverage or 0.0 for r in model]), 3),
        "direction": round(_mean([r.direction_accuracy for r in model]), 3),
        "rank": round(_mean([r.spearman or 0.0 for r in model]), 3),
        "verdict": "GO" if decision.passed else "NO-GO",
        "reasons": decision.reasons,
    }


def _long_horizon(old: EmploymentPanel, panel: EmploymentPanel) -> dict[str, object]:
    from futurmetiers.long_horizon_build import long_horizon_report

    report = long_horizon_report({"FAP 2009 (1983-2013)": old, "FAP 2021 (2004-2024)": panel})
    return {h: {law: v["verdict"] for law, v in laws.items()} for h, laws in report.items()}


def _v2(old: EmploymentPanel, panel: EmploymentPanel) -> dict[str, object]:
    from futurmetiers.improvements_build import evaluate

    res = evaluate({"FAP 2009 (1983-2013)": old, "FAP 2021 (2004-2024)": panel})
    return {"summary": res["summary"], "decision": res["decision"]}


def _v3(old: EmploymentPanel, panel: EmploymentPanel) -> dict[str, object]:
    from futurmetiers.improvements_build import candidates_v3, evaluate

    res = evaluate({"FAP 2009 (1983-2013)": old, "FAP 2021 (2004-2024)": panel}, candidates_v3())
    return {"summary": res["summary"], "decision": res["decision"]}


def _v4() -> dict[str, object] | None:
    """Résultat du test v4 (canal informatique), lu dans docs/resultats : il dépend du
    recensement et de la table RTI, qui ne font pas partie des entrées de cette fonction."""
    import json

    path = (
        Path(__file__).resolve().parents[2] / "docs/resultats/2026-11-21-v4-vague-informatique.json"
    )
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"q1": data["q1"], "summary": data["q2"]["summary"], "decision": data["q2"]["decision"]}


def _attach_subfamilies(
    payload: dict[str, object], rows: Sequence[Any], labels: dict[str, str], years: int
) -> None:
    """Sous-familles (v5 / v5b) : tests recalculés ici, puis projection du modèle retenu."""
    from futurmetiers.subfamilies_build import (
        evaluate_v5,
        evaluate_v5b,
        published_subfamily_model,
        subfamily_rows,
    )

    fine = EmploymentPanel.from_records(extract_level(rows, "fap228"))
    v5, v5b = evaluate_v5(fine, published_model()), evaluate_v5b(fine, published_model())
    model = published_subfamily_model(published_model(), v5b)
    subs = subfamily_rows(fine, labels, model, years)
    for r in cast(list[dict[str, Any]], payload["families"]):
        if str(r["code"]) in subs:
            r["subs"] = subs[str(r["code"])]
    meta = payload["meta"]
    assert isinstance(meta, dict)
    _attach_professions(payload, fine)
    meta["v5"] = {
        "summary": {**v5["summary"], "b+zone": v5b["summary"]["b+zone"]},
        "decision": v5["decision"],
        "decision_b": v5b["decision"],
    }


REGISTRY = Path(__file__).resolve().parents[2] / "data/professions/registre.json"


def _attach_professions(payload: dict[str, object], fine: EmploymentPanel) -> None:
    """Professions à registre officiel (v6) : rangées sous leur sous-famille."""
    from futurmetiers.professions_build import profession_rows, read_registry

    if not REGISTRY.exists():
        return
    families = cast(list[dict[str, Any]], payload["families"])
    end = max(int(o[0]) for o in families[0]["outlook"])
    rows, test = profession_rows(fine, read_registry(REGISTRY), published_model(), end)
    for r in families:
        mine = [p for sub, ps in sorted(rows.items()) if sub.startswith(str(r["code"])) for p in ps]
        if mine:
            r["professions"] = mine
    meta = payload["meta"]
    assert isinstance(meta, dict)
    meta["v6"] = test


def build_site_data(
    fap2021: Path,
    ages: Path,
    fap2009: Path,
    years: int,
    scenario_inputs: ScenarioInputs | None = None,
) -> dict[str, object]:
    rows = read_dares_xlsx(fap2021)
    panel = EmploymentPanel.from_records(extract_level(rows, "fap86"))
    labels = extract_labels(rows)
    age = extract_age_shares(read_age_xlsx(ages), AGE_PERIOD)
    codes = panel.occupations_in(max(panel.years()))

    families = {
        code: FamilyInfo(
            label=labels[code],
            domain=code[0],
            keywords=tuple(
                sorted(
                    {lab for c, lab in labels.items() if c.startswith(code) and c != code}
                    - {labels[code]}
                )
            ),
            senior_share=age.get(code, {}).get(SENIOR),
            young_share=age.get(code, {}).get(YOUNG),
        )
        for code in codes
    }
    old = EmploymentPanel.from_records(extract_fap2009(read_fap2009_xls(fap2009)))
    validation = [
        _validation_entry(
            "Test sur données jamais vues",
            "Dares FAP 2009 (séries d'époque)",
            old,
            (1995, 1996, 1997),
            True,
        ),
        _validation_entry("Test final", "Dares FAP 2021 (rétropolée)", panel, (2019,), True),
        _validation_entry(
            "Contrôle large (indicatif)",
            "Dares FAP 2009 (séries d'époque)",
            old,
            tuple(range(1995, 2009)),
            False,
        ),
    ]
    payload = build_payload(
        panel=panel,
        outlook=project_outlook(published_model(), panel, years),
        families=families,
        domains={c: lab for c, lab in labels.items() if len(c) == 1},
        validation=validation,
        meta={
            "generated": date.today().isoformat(),
            "model": "Moyenne de trois méthodes simples, zone à 80 % propre à chaque métier (v3)",
            "source": "Dares, Portraits statistiques des métiers (FAP 2021 et FAP 2009)",
            "age_period": AGE_PERIOD,
            "long_horizon": _long_horizon(old, panel),
            "v2": _v2(old, panel),
            "v3": _v3(old, panel),
            "v4": _v4(),
            "fingerprints": {
                p.name: CsvEmploymentSource(p).fingerprint() for p in (fap2021, ages, fap2009)
            },
        },
    )
    families_out = cast(list[dict[str, Any]], payload["families"])
    for r in families_out:
        r["fragile"] = fragility([(int(y), float(v)) for y, v in r["history"]])
    _attach_subfamilies(payload, rows, labels, years)
    if scenario_inputs is None:
        return payload
    outlook_people = {str(r["code"]): r["outlook"] for r in families_out}
    per_family, scen_meta = build_scenarios(panel, old, outlook_people, scenario_inputs)
    for r in families_out:
        r.update(per_family.get(str(r["code"]), {}))
    meta = payload["meta"]
    assert isinstance(meta, dict)
    meta["scenarios"] = scen_meta
    attach_public_scenarios(payload)
    return payload
