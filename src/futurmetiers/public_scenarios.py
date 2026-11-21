"""Scénarios « besoin × choix budgétaire » pour les métiers financés par l'argent public.

Pour l'instant : les enseignants. Le besoin vient des projections d'élèves du ministère de
l'Éducation (DEPP, document de travail 2026-E08) ; les trois choix reprennent ce que l'État
a fait ou pourrait faire. Ce sont des scénarios, pas une prévision (pré-enregistrement du
2026-11-21, section « hors test »).
"""

from __future__ import annotations

from typing import Any

from futurmetiers.domain.public_demand import staffing_path

# Élèves du premier et du second degré, rentrée 2025 → 2035 (DEPP 2026) :
# premier degré 6,15 M → 5,22 M (−933 000) ; second degré −743 800 (−13,2 %, soit ≈ 5,63 M en 2025).
PUPILS_2025 = 6_150_000 + 5_635_000
PUPILS_CHANGE = {2025: 0.0, 2035: -(933_000 + 743_800) / PUPILS_2025}

# Budget 2027 : « la reprise de 100 % des effets de la démographie aurait conduit à reprendre
# plus de 9 600 emplois d'enseignants en 2027, seuls 3 644 postes sont repris » (ministère).
SHARE_2027 = 3644 / 9600

DEFINITIONS = [
    {
        "key": "eleves-proportionnel",
        "group": "Élèves et budget",
        "title": "L'État suit la baisse des élèves",
        "text": "Les postes baissent autant que le nombre d'élèves : environ −14 % d'ici 2035 "
        "selon le ministère de l'Éducation (projection officielle jusqu'en 2035, supposée "
        "stable ensuite).",
    },
    {
        "key": "eleves-2027",
        "group": "Élèves et budget",
        "title": "L'État fait comme en 2027",
        "text": "Seuls 38 % de la baisse des élèves se traduisent en postes en moins (3 644 postes "
        "sur 9 600 au budget 2027) ; le reste sert à alléger les classes.",
    },
    {
        "key": "eleves-maintien",
        "group": "Élèves et budget",
        "title": "L'État garde tous les postes",
        "text": "Le nombre d'enseignants ne bouge pas : les classes deviennent plus petites.",
    },
]
FINANCED = {"eleves-proportionnel": 1.0, "eleves-2027": SHARE_2027, "eleves-maintien": 0.0}
FAMILIES = {"W0X"}


def attach_public_scenarios(payload: dict[str, Any]) -> None:
    families: list[dict[str, Any]] = payload["families"]
    meta = payload.get("meta", {}).get("scenarios")
    if not meta:
        return
    meta["definitions"] = [d for d in meta["definitions"] if d["group"] != "Élèves et budget"]
    meta["definitions"] += DEFINITIONS
    for f in families:
        if f["code"] not in FAMILIES or "scenarios" not in f:
            continue
        now = f["history"][-1][1]
        years = [o[0] for o in f["outlook"]]
        for key, share in FINANCED.items():
            f["scenarios"][key] = {"path": staffing_path(now, PUPILS_CHANGE, share, years)}
