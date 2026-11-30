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


def test_rupture_is_at_least_as_severe_as_current_pace_for_every_family() -> None:
    import json
    from pathlib import Path

    site = Path("site/data/site-data.json")
    if not site.exists():
        return
    for f in json.loads(site.read_text(encoding="utf-8"))["families"]:
        s = f.get("scenarios") or {}
        if "ia-chomage" in s and "ia-rythme" in s:
            for (y, a), (_, b) in zip(s["ia-chomage"]["path"], s["ia-rythme"]["path"], strict=True):
                assert a <= b + 1, (f["code"], y)


def test_rate_on_paths_hits_the_total_drop_target() -> None:
    from futurmetiers.domain.scenarios import mass_unemployment_rate_on_paths

    paths = {"a": (100.0, 120.0), "b": (300.0, 330.0)}  # emploi 2026, emploi 2031 sans choc
    index = {"a": 0.8, "b": 0.2}
    k = mass_unemployment_rate_on_paths(paths, index, drop=0.10, years=5)
    after = sum(end * math.exp(-k * index[c] * 5) for c, (_, end) in paths.items())
    assert after == pytest.approx(0.9 * 400.0, rel=1e-6)
