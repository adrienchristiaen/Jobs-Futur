"""Scénarios « besoin × choix budgétaire » pour les métiers financés par l'argent public.

Pour l'instant : les enseignants. Le besoin vient des projections d'élèves du ministère de
l'Éducation (DEPP, document de travail 2026-E08) ; les trois choix reprennent ce que l'État
a fait ou pourrait faire. Ce sont des scénarios, pas une prévision (pré-enregistrement du
2026-11-21, section « hors test »).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from futurmetiers.domain.public_demand import elasticity, elasticity_path, staffing_path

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


# ---- personnes âgées : aides à domicile et aides-soignants ----
ELDERLY_FAMILIES = ("T2A", "V0X")
ELDERLY_GROUP = "Personnes âgées et budget"


def read_population_85(path: Path) -> dict[int, float]:
    """Personnes de 85 ans et plus au 1er janvier, Insee, projections 2021-2070 (scénario
    central ; années passées incluses dans le même fichier)."""
    from python_calamine import CalamineWorkbook

    rows = CalamineWorkbook.from_path(str(path)).get_sheet_by_name("population").to_python()
    header = rows[1]
    cols = {int(y): i for i, y in enumerate(header) if isinstance(y, float)}
    ages = [r for r in rows[2:] if isinstance(r[0], float) or "+" in str(r[0])]
    old = [r for r in ages if (isinstance(r[0], float) and r[0] >= 85) or "+" in str(r[0])]
    return {y: sum(float(str(r[i])) for r in old) for y, i in cols.items()}


def attach_elderly_scenarios(payload: dict[str, Any], pop85: dict[int, float]) -> None:
    meta = payload.get("meta", {}).get("scenarios")
    if not meta:
        return
    families: list[dict[str, Any]] = payload["families"]
    meta["definitions"] = [d for d in meta["definitions"] if d["group"] != ELDERLY_GROUP]
    rise = round((pop85[2040] / pop85[2024] - 1) * 100)
    rates = {}
    for f in families:
        if f["code"] in ELDERLY_FAMILIES:
            hist = {int(y): v for y, v in f["history"]}
            e = elasticity(hist[min(hist)], hist[max(hist)], pop85[min(hist)], pop85[max(hist)])
            rates[f["code"]] = round((1.1**e - 1) * 100)
    past = " et ".join(
        f"+{rates[c]} % {name}"
        for c, name in (("T2A", "d'aides à domicile"), ("V0X", "d'aides-soignants"))
        if c in rates
    )
    meta["definitions"] += [
        {
            "key": "ages-besoin",
            "group": ELDERLY_GROUP,
            "title": "Les emplois suivent le besoin",
            "text": f"Autant d'emplois en plus que de personnes de 85 ans et plus : +{rise} % "
            "d'ici 2040 selon l'Insee. Il faut que l'argent public suive.",
        },
        {
            "key": "ages-passe",
            "group": ELDERLY_GROUP,
            "title": "Comme ces 20 dernières années",
            "text": "Les emplois suivent le vieillissement au même rythme partiel qu'entre 2004 "
            f"et 2024 : chaque hausse de 10 % des 85 ans et plus a alors donné environ {past}.",
        },
        {
            "key": "ages-gel",
            "group": ELDERLY_GROUP,
            "title": "Budget gelé",
            "text": "Le nombre d'emplois ne bouge plus, malgré le vieillissement.",
        },
    ]
    for f in families:
        if f["code"] not in ELDERLY_FAMILIES or "scenarios" not in f:
            continue
        hist = {int(y): v for y, v in f["history"]}
        first, last = min(hist), max(hist)
        e = elasticity(hist[first], hist[last], pop85[first], pop85[last])
        years = [o[0] for o in f["outlook"]]
        for key, k in (("ages-besoin", 1.0), ("ages-passe", e), ("ages-gel", 0.0)):
            f["scenarios"][key] = {
                "path": elasticity_path(hist[last], pop85, last, k, years),
                "elasticity": round(k, 2),
            }
