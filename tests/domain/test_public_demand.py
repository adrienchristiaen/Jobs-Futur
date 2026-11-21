import pytest

from futurmetiers.domain.public_demand import demand_change, staffing_path


def test_demand_change_is_linear_between_known_points_and_flat_after() -> None:
    points = {2025: 0.0, 2035: -0.14}
    assert demand_change(points, 2030) == pytest.approx(-0.07)
    assert demand_change(points, 2040) == pytest.approx(-0.14)
    assert demand_change(points, 2024) == 0.0


def test_staffing_follows_the_share_of_the_need_the_state_finances() -> None:
    points = {2025: 0.0, 2035: -0.10}
    full = staffing_path(1000.0, points, 1.0, range(2025, 2036))
    half = staffing_path(1000.0, points, 0.5, range(2025, 2036))
    kept = staffing_path(1000.0, points, 0.0, range(2025, 2036))
    assert full[-1] == [2035, 900] and half[-1] == [2035, 950] and kept[-1] == [2035, 1000]
