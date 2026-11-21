"""Canal technologique : ce qu'une vague technique passée a fait aux métiers selon leur
exposition, et la correction qu'on peut en tirer (pré-enregistrement v4, 2026-11-21)."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from statistics import mean, pstdev

from futurmetiers.domain.errors import InsufficientHistoryError
from futurmetiers.domain.forecast import Forecast
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.ports import ProjectionModel

CALIBRATION_HORIZON = 6


def standardize(values: Mapping[str, float]) -> dict[str, float]:
    m, s = mean(values.values()), pstdev(values.values())
    return {k: (v - m) / s for k, v in values.items()}


def ols_slope(x: Sequence[float], y: Sequence[float]) -> tuple[float, float]:
    """Pente et erreur-type d'une régression simple de y sur x."""
    n = len(x)
    mx, my = mean(x), mean(y)
    sxx = sum((a - mx) ** 2 for a in x)
    slope = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True)) / sxx
    resid = [b - my - slope * (a - mx) for a, b in zip(x, y, strict=True)]
    se = math.sqrt(sum(r * r for r in resid) / (n - 2) / sxx) if n > 2 else float("nan")
    return slope, se


def share_growth(panel: EmploymentPanel, start: int, end: int) -> dict[str, float]:
    a, b = panel.shares(start), panel.shares(end)
    return {o: math.log(b[o] / a[o]) / (end - start) for o in b if a.get(o, 0) > 0 and b[o] > 0}


@dataclass(frozen=True)
class TechChannel:
    """Projection de `inner`, corrigée de la part de l'évolution liée à l'exposition z que
    `inner` a manquée dans le passé (pente de ses erreurs passées sur z)."""

    inner: ProjectionModel
    z: Mapping[str, float]

    @property
    def name(self) -> str:
        return f"{self.inner.name}+canal"

    def gamma(self, history: EmploymentPanel) -> float:
        years = history.years()
        xs: list[float] = []
        ys: list[float] = []
        for origin in years:
            target = origin + CALIBRATION_HORIZON
            if target not in years:
                continue
            try:
                past = self.inner.project(history.until(origin), target)
            except InsufficientHistoryError:
                continue
            actual = history.shares(target)
            for o, f in past.items():
                if o in self.z and f.share > 0 and actual.get(o, 0) > 0:
                    xs.append(self.z[o])
                    ys.append(math.log(actual[o] / f.share) / CALIBRATION_HORIZON)
        if len(xs) < 10:
            raise InsufficientHistoryError("pas assez d'erreurs passées pour le canal")
        return ols_slope(xs, ys)[0]

    def project(self, history: EmploymentPanel, target_year: int) -> dict[str, Forecast]:
        g = self.gamma(history)
        h = target_year - history.years()[-1]
        base = self.inner.project(history, target_year)
        factor = {o: math.exp(g * self.z.get(o, 0.0) * h) for o in base}
        norm = sum(f.share * factor[o] for o, f in base.items())
        out = {}
        for o, f in base.items():
            k = factor[o] / norm
            out[o] = Forecast(
                o,
                target_year,
                min(1.0, f.share * k),
                None if f.lower is None else f.lower * k,
                None if f.upper is None else min(1.0, f.upper * k),
            )
        return out
