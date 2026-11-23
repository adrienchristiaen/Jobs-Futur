import math

import pytest

from futurmetiers.domain.ai_pace import AiPace, diffusion_effect


def pace() -> AiPace:
    # informatique : +20 points en 15 ans ; IA : 10 % en 2024, +8 points par an, plafond 70 %
    return AiPace(computer_pp_per_year=20 / 15, ai_level_base=10.0, ai_pp_per_year=8.0, cap=70.0)


def test_level_grows_linearly_then_stops_at_cap() -> None:
    p = pace()
    assert p.level(2024, 2024) == 10.0
    assert p.level(2026, 2024) == 26.0
    assert p.level(2040, 2024) == 70.0


def test_effect_is_historical_effect_per_point_times_points_gained() -> None:
    p = pace()
    slope = -0.01  # par an et par écart-type, pendant que l'informatique gagnait 4/3 point par an
    per_point = slope / (20 / 15)
    assert diffusion_effect(p, slope, z=2.0, year=2026, base=2024) == pytest.approx(
        per_point * 16 * 2
    )
    # après le plafond, l'effet ne grandit plus
    assert diffusion_effect(p, slope, 2.0, 2040, 2024) == diffusion_effect(
        p, slope, 2.0, 2050, 2024
    )
    assert math.isclose(diffusion_effect(p, slope, 0.0, 2040, 2024), 0.0)
