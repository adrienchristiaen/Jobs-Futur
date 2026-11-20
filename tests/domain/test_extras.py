import math

import pytest

from futurmetiers.domain.extras import (
    bracket_quantile,
    convert_counts,
    percentile_ranks,
    scores_by_pcs,
)


def test_convert_counts_splits_quantities() -> None:
    split = {"OLD1": {"A": 0.5, "B": 0.5}, "OLD2": {"B": 1.0}}
    assert convert_counts({"OLD1": 10.0, "OLD2": 4.0, "GONE": 9.0}, split) == {"A": 5.0, "B": 9.0}


def test_scores_by_pcs_renormalises_over_known_occupations() -> None:
    isco = {"P1": {"1111": 0.5, "2222": 0.5}, "P2": {"9999": 1.0}, "P3": {"1111": 0.2, "9999": 0.8}}
    out = scores_by_pcs(isco, {"1111": 1.0, "2222": 3.0}, min_coverage=0.5)
    assert out == {"P1": 2.0}


def test_percentile_ranks_go_from_zero_to_one() -> None:
    assert percentile_ranks({"a": 3.0, "b": 1.0, "c": 2.0}) == {"a": 1.0, "b": 0.0, "c": 0.5}


BOUNDS = [0, 1000, 2000, 4000]  # dernière tranche ouverte : [4000 ; +∞[


def test_bracket_quantile_interpolates_inside_a_bracket() -> None:
    weights = [0.0, 10.0, 10.0, 0.0]
    assert math.isclose(bracket_quantile(weights, BOUNDS, 0.5) or 0, 2000.0)
    assert math.isclose(bracket_quantile(weights, BOUNDS, 0.25) or 0, 1500.0)


def test_bracket_quantile_is_unknown_in_the_open_top_bracket() -> None:
    assert bracket_quantile([1.0, 0.0, 0.0, 9.0], BOUNDS, 0.5) is None


def test_bracket_quantile_needs_data() -> None:
    with pytest.raises(ValueError):
        bracket_quantile([0.0, 0.0, 0.0, 0.0], BOUNDS, 0.5)
