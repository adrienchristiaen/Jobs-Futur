"""Familles dont les chiffres sont trop fragiles pour trancher.

Les séries viennent de l'enquête Emploi (un sondage) et sont des moyennes sur 3 ans : un saut
de plus de 15 % d'une année sur l'autre y est très peu plausible pour l'emploi réel, et signale
plutôt un aléa d'échantillon ou un changement de classement. Les petites familles ont peu de
personnes enquêtées. Règle fixée le 2026-11-20, avant de regarder quelles familles elle touche.
"""

from __future__ import annotations

from collections.abc import Sequence
from itertools import pairwise

SMALL = 50_000
MAX_JUMP = 0.15
RECENT_YEARS = 10


def fragility(history: Sequence[tuple[int, float]]) -> list[str]:
    reasons = []
    if history[-1][1] < SMALL:
        reasons.append("petite famille (moins de 50 000 personnes) : chiffres d'enquête peu précis")
    last = history[-1][0]
    recent = [p for p in history if p[0] >= last - RECENT_YEARS]
    jumps = [abs(b[1] / a[1] - 1) for a, b in pairwise(recent) if a[1] > 0]
    if jumps and max(jumps) > MAX_JUMP:
        reasons.append(
            f"saut de {round(max(jumps) * 100)} % d'une année sur l'autre : probable aléa "
            "d'enquête ou changement de classement"
        )
    return reasons
