"""Professions de santé : effectifs DREES → data/professions/registre.json.

Les fichiers viennent de data.drees (téléchargés à la main : le site bloque les robots) et
sont rangés dans data/raw/drees/. Chaque profession a une série principale homogène (même
répertoire, même champ) ; quand le répertoire a changé (ADELI → RPPS), l'autre comptage est
gardé à part, jamais raccordé à la série principale.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from futurmetiers.adapters.drees import read_drees_national

DATA_PAGE = (
    "https://data.drees.solidarites-sante.gouv.fr/explore/dataset/"
    "la-demographie-des-professionnels-de-sante-depuis-2012/information/"
)
ACCESSED = "2026-11-22"
ADELI = "ADELI, actifs au 1er janvier, moins de 62 ans"
RPPS = "RPPS, actifs au 1er janvier"
RPPS_EXERCICE = "RPPS, en exercice au 1er janvier (tous âges, y compris sans activité déclarée)"

DD76 = "https://drees.solidarites-sante.gouv.fr/sites/default/files/2021-03/DD76.pdf"
ER1075 = "https://www.drees.solidarites-sante.gouv.fr/sites/default/files/er1075.pdf"

SPECS: list[dict[str, Any]] = [
    {
        "slug": "kinesitherapeutes",
        "label": "Masseurs-kinésithérapeutes",
        "sub": "V3X80",
        "titles": ["masseur-kiné", "masseur kiné", "kinésithérapeute"],
        "main": ("Kin_sith_rapeutes_RPPS_2017-2026.xlsx", RPPS + " (salariés recalés sur la SAE)"),
        "other": ("Kin_sith_rapeutes_ADELI_2012-2016.xlsx", ADELI),
        "drivers": "Surtout les tarifs de l'Assurance maladie "
        "(activité très majoritairement libérale) et le nombre de places en formation, "
        "plus les diplômés venus de l'étranger. "
        "Les besoins montent avec le vieillissement.",
        "official_projection": {
            "who": "DREES, Études et résultats n° 1075",
            "when": "juillet 2018",
            "url": ER1075,
            "what": "85 000 kinés en 2016, 133 000 en 2040 (+57 %) si rien ne change : "
            "plus vite que les besoins de soins (densité ajustée aux besoins : +20 %).",
        },
    },
    {
        "slug": "orthophonistes",
        "label": "Orthophonistes",
        "sub": "V3X80",
        "titles": ["orthophoniste"],
        "main": ("Orthophonistes_ADELI_2012-2024.xlsx", ADELI),
        "other": ("Orthophonistes_RPPS2025-2026.xlsx", RPPS_EXERCICE),
        "drivers": "Surtout les tarifs de l'Assurance maladie (activité très majoritairement "
        "libérale) et le nombre de places en formation. La demande augmente (enfants, "
        "personnes âgées).",
        "studies": [
            {
                "who": "Question écrite à l'Assemblée nationale n° 9837",
                "when": "2025",
                "url": "https://www.assemblee-nationale.fr/dyn/17/questions/QANR5L17QE9837",
                "what": "Selon une députée, en libéral, les délais d'attente atteignent parfois "
                "deux ans dans les zones sous-dotées. C'est un constat politique, pas une mesure.",
            }
        ],
    },
    {
        "slug": "ergotherapeutes",
        "label": "Ergothérapeutes",
        "sub": "V3X80",
        "titles": ["ergothérapeute"],
        "main": ("Ergoth_rapeutes_ADELI_2012-2024.xlsx", ADELI),
        "other": ("Ergoth_rapeutes_RPPS2025-2026.xlsx", RPPS_EXERCICE),
        "drivers": "Surtout les budgets publics : la plupart sont salariés d'hôpitaux et "
        "d'établissements pour personnes handicapées ou âgées.",
    },
    {
        "slug": "dieteticiens",
        "label": "Diététiciens",
        "sub": "V3X80",
        "titles": ["diététicien"],
        "main": ("Di_t_ticiens_ADELI_2012-2024.xlsx", ADELI),
        "drivers": "Moitié libéraux (consultations peu remboursées), moitié salariés "
        "(hôpitaux, restauration collective).",
    },
    {
        "slug": "orthoptistes",
        "label": "Orthoptistes",
        "sub": "V3X80",
        "titles": ["orthoptiste"],
        "main": ("Orthoptistes_ADELI_2012-2024.xlsx", ADELI),
        "drivers": "Surtout le manque d'ophtalmologistes : les orthoptistes prennent en charge "
        "une partie de leurs examens (tarifs de l'Assurance maladie).",
    },
    {
        "slug": "manipulateurs-radio",
        "label": "Manipulateurs en radiologie (ERM)",
        "sub": "V3X70",
        "titles": [
            "manipulateur en électroradiologie",
            "manipulateur radio",
            "manipulateur en radio",
        ],
        "main": ("Manipulateurs_ERM_ADELI_2012-2024.xlsx", ADELI),
        "other": ("Manipulateurs_ERM_RPPS2025-2026.xlsx", RPPS_EXERCICE),
        "drivers": "Surtout les budgets des hôpitaux (plus de la moitié à l'hôpital public) "
        "et l'équipement en imagerie.",
    },
    {
        "slug": "opticiens",
        "label": "Opticiens-lunetiers",
        "sub": "V3X71",
        "titles": ["opticien"],
        "main": ("Opticiens-lunetiers_ADELI_2012-2024.xlsx", ADELI),
        "other": ("Opticiens-lunetiers_RPPS2025-2026.xlsx", RPPS_EXERCICE),
        "drivers": "Surtout le commerce (magasins d'optique) et les règles de remboursement "
        "des lunettes (« 100 % santé » depuis 2020).",
    },
    {
        "slug": "audioprothesistes",
        "label": "Audioprothésistes",
        "sub": "V3X71",
        "titles": ["audioprothésiste"],
        "main": ("Audioproth_sistes_ADELI_2012-2024.xlsx", ADELI),
        "other": ("Audioproth_sistes_RPPS2025-2026.xlsx", RPPS_EXERCICE),
        "drivers": "Surtout le commerce (centres auditifs) et le remboursement des appareils "
        "(« 100 % santé » depuis 2021).",
    },
    {
        "slug": "dentistes",
        "label": "Chirurgiens-dentistes",
        "sub": "V2X91",
        "titles": ["chirurgien-dentiste", "chirurgien dentiste", "dentiste"],
        "main": ("Chirurgiens-dentistes_RPPS_2012-2026.xlsx", RPPS),
        "drivers": "Surtout les tarifs de l'Assurance maladie (activité très majoritairement "
        "libérale) et le nombre d'étudiants admis, plus les diplômés venus de l'étranger.",
        "official_projection": {
            "who": "DREES, Les dossiers de la DREES n° 76",
            "when": "mars 2021",
            "url": DD76,
            "what": "41 800 dentistes en activité en 2020, 53 900 en 2040 et 61 800 en 2050 "
            "(+48 %) si rien ne change.",
        },
    },
]

EXERCICE_DIMS = ("exercice",)


def _parts(by: dict[str, dict[str, dict[int, float]]], year: int) -> list[list[Any]]:
    dim = next((d for d in by if d.lower() in EXERCICE_DIMS), None)
    if not dim:
        return []
    raw = {k: v.get(year, 0.0) for k, v in by[dim].items() if not k.lower().startswith("non")}
    total = sum(raw.values())
    return [[k.lower(), round(v / total, 3)] for k, v in raw.items() if total and v]


def _summary(parts: list[list[Any]]) -> str:
    liberal = sum(v for k, v in parts if k.startswith(("libéra", "mixte")))
    return (
        f"{round(liberal * 100)} % exercent en libéral (seuls ou avec une activité salariée), "
        f"{round((1 - liberal) * 100)} % sont uniquement salariés."
    )


def build_entry(spec: dict[str, Any], raw_dir: Path) -> dict[str, Any]:
    file, scope = spec["main"]
    data = read_drees_national(raw_dir / file)
    last = max(data["total"])
    parts = _parts(data["by"], last)
    sources = [
        {
            "label": f"DREES, démographie des professionnels de santé, "
            f"fichier « {file} » ({scope})",
            "url": DATA_PAGE,
            "accessed": ACCESSED,
        }
    ]
    entry: dict[str, Any] = {
        "slug": spec["slug"],
        "label": spec["label"],
        "sub": spec["sub"],
        "titles": spec["titles"],
        "counts_jan1": {str(y): round(v) for y, v in sorted(data["total"].items())},
        "sources": sources,
        "exercise": {"year": last, "parts": parts, "summary": _summary(parts), "source": 0}
        if parts
        else None,
        "drivers": spec.get("drivers"),
        "official_projection": spec.get("official_projection"),
        "studies": spec.get("studies", []),
    }
    if "other" in spec:
        ofile, oscope = spec["other"]
        other = read_drees_national(raw_dir / ofile)["total"]
        entry["other_count"] = {
            "scope": oscope,
            "counts_jan1": {str(y): round(v) for y, v in sorted(other.items())},
            "note": "Autre répertoire, autre champ : "
            "ces chiffres ne se raccordent pas à la courbe.",
        }
        sources.append(
            {
                "label": f"DREES, fichier « {ofile} » ({oscope})",
                "url": DATA_PAGE,
                "accessed": ACCESSED,
            }
        )
    return entry


def update_registry(registry: Path, raw_dir: Path) -> list[str]:
    """Remplace dans le registre les professions décrites ici ; renvoie leurs identifiants."""
    data = json.loads(registry.read_text(encoding="utf-8"))
    new = [build_entry(s, raw_dir) for s in SPECS if (raw_dir / s["main"][0]).exists()]
    slugs = {e["slug"] for e in new}
    data["professions"] = [p for p in data["professions"] if p["slug"] not in slugs] + new
    registry.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return sorted(slugs)
