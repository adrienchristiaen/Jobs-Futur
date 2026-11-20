"""Règle go / no-go : un modèle n'est publié que s'il bat la référence naïve.

Les critères sont écrits AVANT de lancer le test final, puis figés (voir README).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from futurmetiers.domain.backtest import BacktestResult


@dataclass(frozen=True)
class GateCriteria:
    coverage_target: float = 0.80
    coverage_tolerance: float = 0.10
    min_spearman: float = 0.0  # la référence naïve n'a aucun pouvoir de classement


@dataclass(frozen=True)
class GateDecision:
    passed: bool
    reasons: list[str] = field(default_factory=list)


def evaluate_gate(
    candidate: Sequence[BacktestResult],
    baseline: Sequence[BacktestResult],
    criteria: GateCriteria,
) -> GateDecision:
    reasons: list[str] = []
    cand = {r.origin: r for r in candidate}
    base = {r.origin: r for r in baseline}
    if not cand or set(cand) != set(base):
        return GateDecision(False, ["les origines du candidat et de la référence diffèrent"])

    for origin in sorted(cand):
        c, b = cand[origin], base[origin]
        if c.sum_abs_diff_pp >= b.sum_abs_diff_pp:
            reasons.append(
                f"{origin} : erreur {c.sum_abs_diff_pp:.2f} pp, pas meilleure que "
                f"la référence ({b.sum_abs_diff_pp:.2f} pp)"
            )

    rhos = [r.spearman for r in candidate]
    if any(rho is None for rho in rhos):
        reasons.append("corrélation de rang indéfinie sur au moins une période")
    else:
        mean_rho = sum(rho for rho in rhos if rho is not None) / len(rhos)
        if mean_rho <= criteria.min_spearman:
            reasons.append(f"corrélation de rang moyenne {mean_rho:.2f} <= {criteria.min_spearman}")

    covs = [r.coverage for r in candidate]
    if any(cov is None for cov in covs):
        reasons.append("fourchettes absentes : impossible de vérifier leur calibration")
    else:
        mean_cov = sum(cov for cov in covs if cov is not None) / len(covs)
        if abs(mean_cov - criteria.coverage_target) > criteria.coverage_tolerance:
            reasons.append(
                f"fourchettes mal calibrées : {mean_cov:.0%} des cas dedans, "
                f"cible {criteria.coverage_target:.0%} ± {criteria.coverage_tolerance:.0%}"
            )

    return GateDecision(passed=not reasons, reasons=reasons)
