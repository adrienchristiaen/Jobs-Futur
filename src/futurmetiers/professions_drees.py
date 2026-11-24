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
from futurmetiers.manual_files import find_latest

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
    {
        "slug": "medecins",
        "label": "Médecins",
        "sub": "V2X90",
        "titles": ["médecin"],
        "main": ("M_decins_RPPS_2012-2026.xlsx", RPPS),
        "drivers": "Surtout le nombre d'étudiants admis (fixé par l'État, il faut une dizaine "
        "d'années pour former un médecin), les tarifs de l'Assurance maladie et les budgets "
        "des hôpitaux. Les besoins montent avec le vieillissement.",
        "official_projection": {
            "who": "DREES, Les dossiers de la DREES n° 76",
            "when": "mars 2021",
            "url": DD76,
            "what": "Un creux vers 209 000 médecins actifs en 2024, "
            "le niveau de 2020 retrouvé vers "
            "2030, puis +18 % en 2040 et 292 000 en 2050 (+36 %) si rien ne change.",
        },
    },
    {
        "slug": "pharmaciens",
        "label": "Pharmaciens",
        "sub": "V2X93",
        "titles": ["pharmacien"],
        "main": ("Pharmaciens_RPPS_2012-2026.xlsx", RPPS),
        "drivers": "Surtout les règles des pharmacies (nombre d'officines, prix et remboursement "
        "des médicaments) et le nombre d'étudiants admis. Deux tiers travaillent en pharmacie.",
        "official_projection": {
            "who": "DREES, Les dossiers de la DREES n° 76",
            "when": "mars 2021",
            "url": DD76,
            "what": "72 600 pharmaciens actifs en 2020, un creux vers 71 000 en 2027, puis "
            "76 600 en 2040 et 81 100 en 2050 (+12 %) si rien ne change.",
        },
    },
    {
        "slug": "sages-femmes",
        "label": "Sages-femmes",
        "sub": "V1X80",
        "titles": ["sage-femme", "sage femme", "maïeuticien"],
        "main": ("Sages-femmes_RPPS_2012-2026.xlsx", RPPS),
        "drivers": "Surtout les budgets des hôpitaux (plus de la moitié y travaille) et, en "
        "libéral, les tarifs de l'Assurance maladie ; aussi le nombre de naissances.",
        "official_projection": {
            "who": "DREES, Les dossiers de la DREES n° 76",
            "when": "mars 2021",
            "url": DD76,
            "what": "23 000 sages-femmes actives en 2020, 26 200 en 2030, 28 600 en 2040 et "
            "29 300 en 2050 (+27 %) si rien ne change.",
        },
    },
    {
        "slug": "psychologues",
        "label": "Psychologues",
        "sub": "V3X90",
        "titles": ["psychologue"],
        "main": ("Psychologues_ADELI_2012-2024.xlsx", ADELI),
        "drivers": "Pour les deux tiers, des salariés d'hôpitaux et d'établissements "
        "(budgets publics) ; le libéral grandit, avec des séances en partie remboursées "
        "depuis 2022 (« Mon soutien psy »).",
    },
    {
        "slug": "pedicures-podologues",
        "label": "Pédicures-podologues",
        "sub": "V3X80",
        "titles": ["pédicure", "podologue"],
        "main": ("P_dicures-podologues_RPPS_2018-2026.xlsx", RPPS),
        "other": ("P_dicures_podologues_ADELI_2012-2017.xlsx", ADELI),
        "drivers": "Presque tous libéraux : surtout les tarifs, avec peu de soins remboursés "
        "(sauf pour certains patients, comme les diabétiques).",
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
    data = read_drees_national(_file(raw_dir, file))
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
        other = read_drees_national(_file(raw_dir, ofile))["total"]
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


def _file(raw_dir: Path, name: str) -> Path:
    found = find_latest(raw_dir, name)
    if found is None:
        raise FileNotFoundError(name)
    return found


def update_registry(registry: Path, raw_dir: Path) -> list[str]:
    """Remplace dans le registre les professions décrites ici ; renvoie leurs identifiants."""
    data = json.loads(registry.read_text(encoding="utf-8"))
    new = [build_entry(s, raw_dir) for s in SPECS if find_latest(raw_dir, s["main"][0])]
    by_slug = {e["slug"]: e for e in new}
    known = {p["slug"] for p in data["professions"]}
    data["professions"] = [by_slug.get(p["slug"], p) for p in data["professions"]] + [
        e for e in new if e["slug"] not in known
    ]
    slugs = set(by_slug)
    registry.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return sorted(slugs)


DATAGOUV_DATASET = "https://www.data.gouv.fr/api/1/datasets/la-demographie-des-professionnels-de-sante-depuis-2012/"


def fetch_latest(dest: Path) -> list[str]:
    """Télécharge, d'après le catalogue data.gouv, la dernière version de chaque fichier utile.
    Ne lève pas d'erreur si le site de la DREES refuse : renvoie ce qui a pu être téléchargé."""
    import shutil
    import time
    import urllib.parse
    import urllib.request

    from futurmetiers.manual_files import pick_latest
    from futurmetiers.sources import http_get

    resources = json.loads(http_get(DATAGOUV_DATASET))["resources"]
    url_of = {r["title"]: r["url"] for r in resources}
    wanted = [spec[k][0] for spec in SPECS for k in ("main", "other") if k in spec]
    dest.mkdir(parents=True, exist_ok=True)
    got = []
    for ref in wanted:
        title = pick_latest(list(url_of), ref)
        if not title or (dest / title).exists():
            continue
        url = urllib.parse.quote(url_of[title], safe=":/?&=%")  # espaces dans certains noms
        req = urllib.request.Request(url, headers={"User-Agent": "futur-metiers"})
        for attempt in range(3):
            try:
                with (
                    urllib.request.urlopen(req, timeout=300) as r,
                    (dest / title).open("wb") as out,
                ):
                    shutil.copyfileobj(r, out, 1 << 20)
                got.append(title)
                break
            except OSError as err:
                (dest / title).unlink(missing_ok=True)
                if attempt == 2:
                    print(f"DREES : {title} non téléchargé ({err})")
                time.sleep(5 * (attempt + 1))
    return got
