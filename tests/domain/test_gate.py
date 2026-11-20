from futurmetiers.domain.backtest import BacktestResult
from futurmetiers.domain.gate import GateCriteria, evaluate_gate


def _r(
    name: str,
    origin: int,
    err: float,
    rho: float | None,
    cov: float | None,
) -> BacktestResult:
    return BacktestResult(
        model_name=name,
        origin=origin,
        target_year=origin + 10,
        n_occupations=100,
        sum_abs_diff_pp=err,
        direction_accuracy=0.6,
        spearman=rho,
        coverage=cov,
        dropped_occupations=(),
        known_year=origin,
    )


def test_passes_when_all_criteria_met() -> None:
    cand = [_r("m", 2000, 8.0, 0.3, 0.78), _r("m", 2005, 9.0, 0.2, 0.84)]
    base = [_r("naive", 2000, 10.0, None, None), _r("naive", 2005, 11.0, None, None)]
    decision = evaluate_gate(cand, base, GateCriteria())
    assert decision.passed, decision.reasons


def test_fails_if_error_not_better_than_baseline() -> None:
    cand = [_r("m", 2000, 12.0, 0.3, 0.8)]
    base = [_r("naive", 2000, 10.0, None, None)]
    decision = evaluate_gate(cand, base, GateCriteria())
    assert not decision.passed
    assert any("erreur" in r for r in decision.reasons)


def test_fails_if_rank_correlation_not_positive() -> None:
    cand = [_r("m", 2000, 8.0, 0.0, 0.8)]
    base = [_r("naive", 2000, 10.0, None, None)]
    assert not evaluate_gate(cand, base, GateCriteria()).passed


def test_fails_if_intervals_miscalibrated() -> None:
    cand = [_r("m", 2000, 8.0, 0.3, 0.55)]
    base = [_r("naive", 2000, 10.0, None, None)]
    decision = evaluate_gate(cand, base, GateCriteria())
    assert not decision.passed
    assert any("fourchettes" in r for r in decision.reasons)


def test_fails_without_intervals() -> None:
    cand = [_r("m", 2000, 8.0, 0.3, None)]
    base = [_r("naive", 2000, 10.0, None, None)]
    assert not evaluate_gate(cand, base, GateCriteria()).passed


def test_must_beat_baseline_on_every_origin() -> None:
    """Battre la référence en moyenne ne suffit pas si on perd sur une période."""
    cand = [_r("m", 2000, 2.0, 0.3, 0.8), _r("m", 2005, 12.0, 0.3, 0.8)]
    base = [_r("naive", 2000, 10.0, None, None), _r("naive", 2005, 11.0, None, None)]
    assert not evaluate_gate(cand, base, GateCriteria()).passed


def test_origins_must_match() -> None:
    cand = [_r("m", 2000, 8.0, 0.3, 0.8)]
    base = [_r("naive", 2005, 10.0, None, None)]
    decision = evaluate_gate(cand, base, GateCriteria())
    assert not decision.passed
