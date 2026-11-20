import pytest

from futurmetiers.domain.forecast import Forecast


def test_interval_must_surround_point() -> None:
    with pytest.raises(ValueError):
        Forecast(occupation="A", target_year=2010, share=0.5, lower=0.6, upper=0.7)


def test_interval_bounds_go_together() -> None:
    with pytest.raises(ValueError):
        Forecast(occupation="A", target_year=2010, share=0.5, lower=0.4)


def test_share_must_be_a_proportion() -> None:
    with pytest.raises(ValueError):
        Forecast(occupation="A", target_year=2010, share=1.5)


def test_contains() -> None:
    f = Forecast(occupation="A", target_year=2010, share=0.5, lower=0.4, upper=0.6)
    assert f.contains(0.45)
    assert not f.contains(0.7)
    assert f.has_interval
