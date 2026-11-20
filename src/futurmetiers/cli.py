"""Ligne de commande : `futurmetiers backtest ...`.

Codes de sortie : 0 = règle go/no-go réussie, 1 = échouée, 2 = erreur d'usage.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Sequence
from pathlib import Path

from futurmetiers.adapters.csv_source import CsvEmploymentSource
from futurmetiers.adapters.preregistration import NotPreregisteredError, check_preregistered
from futurmetiers.domain.backtest import BacktestResult, run_backtest
from futurmetiers.domain.baselines import EmpiricalBand, NaiveShareModel, TrendShareModel
from futurmetiers.domain.gate import GateCriteria, evaluate_gate
from futurmetiers.domain.ports import ProjectionModel


def build_model(spec: str) -> ProjectionModel:
    if spec == "naive":
        return NaiveShareModel()
    if match := re.fullmatch(r"trend(\d+)", spec):
        return TrendShareModel(lookback=int(match.group(1)))
    raise ValueError(f"modèle inconnu : {spec} (attendus : naive, trendN)")


def _fmt(value: float | None, pattern: str) -> str:
    return "—" if value is None else format(value, pattern)


def _table(results: Sequence[BacktestResult]) -> str:
    rows = [
        "| modèle | origine → cible | métiers | erreur (pp) | sens juste | rang (Spearman) "
        "| couverture |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in results:
        rows.append(
            f"| {r.model_name} | {r.origin} → {r.target_year} | {r.n_occupations} | "
            f"{r.sum_abs_diff_pp:.2f} | {r.direction_accuracy:.0%} | "
            f"{_fmt(r.spearman, '.2f')} | {_fmt(r.coverage, '.0%')} |"
        )
    return "\n".join(rows)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="futurmetiers")
    sub = parser.add_subparsers(dest="command", required=True)
    bt = sub.add_parser("backtest", help="noter un modèle contre la référence naïve")
    bt.add_argument("--data", type=Path, required=True, help="CSV long occupation,year,employment")
    bt.add_argument("--origins", required=True, help="années d'origine, ex. 2000,2005,2010")
    bt.add_argument("--horizon", type=int, default=10)
    bt.add_argument("--candidate", default="trend5")
    bt.add_argument("--coverage", type=float, default=0.8)
    bt.add_argument(
        "--holdout", action="store_true", help="test final : exige un pré-enregistrement"
    )
    bt.add_argument("--repo", type=Path, default=Path("."))
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        origins = [int(o) for o in args.origins.split(",")]
        candidate = EmpiricalBand(build_model(args.candidate), coverage=args.coverage)
        if args.holdout:
            tag = check_preregistered(args.repo)
            mode = f"TEST FINAL — modèle pré-enregistré sous le tag {tag}"
        else:
            mode = "MODE EXPLORATOIRE — résultat non publiable (pas de pré-enregistrement)"
        source = CsvEmploymentSource(args.data)
        panel = source.load()
        baseline = [run_backtest(NaiveShareModel(), panel, o, args.horizon) for o in origins]
        scored = [run_backtest(candidate, panel, o, args.horizon) for o in origins]
    except NotPreregisteredError as exc:
        print(f"Refusé : modèle non pré-enregistré. {exc}", file=sys.stderr)
        return 2
    except (ValueError, KeyError, OSError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 2

    decision = evaluate_gate(scored, baseline, GateCriteria(coverage_target=args.coverage))
    print(mode)
    print(f"Données : {args.data} (sha256 {source.fingerprint()})\n")
    print(_table([*baseline, *scored]))
    dropped = sorted({o for r in scored for o in r.dropped_occupations})
    if dropped:
        print(f"\nMétiers non notés (absents à la cible) : {', '.join(dropped)}")
    print(f"\nDécision : {'GO' if decision.passed else 'NO-GO'}")
    for reason in decision.reasons:
        print(f"  - {reason}")
    return 0 if decision.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
