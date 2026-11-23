"""Scénario « IA au rythme actuel ».

Hypothèse : chaque point de travailleurs qui se met à utiliser l'IA a le même effet sur les
métiers exposés qu'un point de salariés qui se mettait à utiliser l'informatique pendant la
vague 1983-2013 (effet mesuré en France, v4). La diffusion de l'IA suit son rythme mesuré
aujourd'hui, jusqu'au niveau atteint par l'informatique (au-delà, aucun repère mesuré).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AiPace:
    computer_pp_per_year: float  # diffusion passée de l'informatique, points par an
    ai_level_base: float  # part (en %) qui utilise l'IA au travail l'année de base
    ai_pp_per_year: float  # diffusion actuelle de l'IA, points par an
    cap: float  # niveau où l'on arrête (celui atteint par l'informatique)

    def level(self, year: int, base: int) -> float:
        return min(self.cap, self.ai_level_base + self.ai_pp_per_year * max(0, year - base))


def diffusion_effect(pace: AiPace, slope: float, z: float, year: int, base: int) -> float:
    """Écart (en log de la part d'emploi) dû à l'IA entre l'année de base et `year`.
    `slope` : effet annuel mesuré par écart-type d'exposition pendant la vague informatique."""
    per_point = slope / pace.computer_pp_per_year
    return per_point * (pace.level(year, base) - pace.ai_level_base) * z
