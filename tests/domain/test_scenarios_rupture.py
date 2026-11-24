import math

import pytest

from futurmetiers.domain.scenarios import mass_unemployment_rate


def test_rate_is_set_so_total_employment_falls_by_the_target_over_the_period() -> None:
    weights = {"a": 100.0, "b": 300.0}
    index = {"a": 0.8, "b": 0.2}
    k = mass_unemployment_rate(index, weights, drop=0.10, years=5)
    after = sum(w * math.exp(-k * index[c] * 5) for c, w in weights.items())
    assert after == pytest.approx(0.9 * sum(weights.values()), rel=1e-6)
    assert k > 0
