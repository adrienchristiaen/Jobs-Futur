"""Calcule les scénarios « et si… » de chaque famille, selon le pré-enregistrement
docs/preregistration/2026-11-20-scenarios-ia-crises-budgets.md."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from futurmetiers.adapters.census import read_census
from futurmetiers.adapters.exposure_sources import (
    read_dares_pcs_fap,
    read_ilo_pdf,
    read_insee_pcs_isco,
)
from futurmetiers.adapters.labour_survey import read_survey
from futurmetiers.adapters.rome import read_dares_rome_fap, read_mobilities
from futurmetiers.dashboard import crisis_start
from futurmetiers.domain.ai_pace import AiPace, diffusion_effect
from futurmetiers.domain.early_signal import (
    did_series,
    group_exposure,
    read_signal,
    tercile_groups,
)
from futurmetiers.domain.exposure import Exposure, convert_values, family_exposure
from futurmetiers.domain.metrics import spearman
from futurmetiers.domain.panel import EmploymentPanel
from futurmetiers.domain.pathways import family_links, rank_pathways
from futurmetiers.domain.scenarios import (
    OECD_ANNUAL_GAP,
    beta_from_reference,
    crisis_deviation,
    mass_unemployment_rate_on_paths,
    normal_deviation_band,
    quartile_gap,
)
from futurmetiers.domain.tech import standardize

AI_SPEEDS = {"ia-passe": 1, "ia-2x": 2, "ia-rupture": 4}
MASS_DROP, MASS_YEARS, MASS_START = 0.10, 5, 2026
SHOWN = ["ia-rythme", "crise-2008", "ia-chomage"]  # quatre scénarios avec la tendance (v8)
# Vague informatique en France, 1983-2013 : pente de la croissance annuelle des parts sur
# l'indice de tâches routinières centré-réduit (docs/resultats/2026-11-21-v4-vague-informatique.md).
HISTORICAL_SLOPE = -0.0097
# « IA au rythme actuel » (docs/scenarios/ia-rythme-actuel.md) :
# informatique : 50,9 % des salariés l'utilisent en 1998, 71,1 % en 2013 (Dares, Conditions
# de travail) ; IA générative au travail en France : 18,4 % des 16-74 ans en 2025 (Eurostat),
# +68 % entre 2024 et 2025 dans l'UE (OCDE) → 10,95 % en 2024.
AI_2025 = 18.4
AI_GROWTH_2025 = 0.68
AI_PACE = AiPace(
    computer_pp_per_year=(71.1 - 50.9) / 15,
    ai_level_base=AI_2025 / (1 + AI_GROWTH_2025),
    ai_pp_per_year=AI_2025 - AI_2025 / (1 + AI_GROWTH_2025),
    cap=71.1,
)
OLD_CRISIS_YEARS = [*range(1991, 1995), *range(2007, 2011)]
RGPP_RATE = -0.0135


def _definition(key: str, group: str, title: str, text: str) -> dict[str, str]:
    return {"key": key, "group": group, "title": title, "text": text}


DEFINITIONS = [
    _definition(
        "ia-passe",
        "IA",
        "IA : comme les vagues passées",
        "Les métiers exposés à l'IA perdent du terrain au rythme mesuré en France pendant la "
        "vague informatique (1983-2013) : les métiers les plus routiniers y ont perdu environ "
        "1 % de part par an par rapport aux autres.",
    ),
    _definition(
        "ia-rythme",
        "IA",
        "IA : au rythme actuel",
        "L'IA se diffuse au travail au rythme mesuré aujourd'hui en France (environ 7 points "
        "de plus par an), et chaque point de diffusion pèse sur les métiers exposés autant "
        "qu'un point de diffusion de l'informatique entre 1983 et 2013. L'effet s'arrête "
        "quand l'IA atteint le niveau de l'informatique en 2013 (71 % des salariés).",
    ),
    _definition(
        "ia-2x",
        "IA",
        "IA : deux fois plus vite",
        "Même mécanisme, deux fois plus rapide. Hypothèse : aucune vague passée n'a été "
        "mesurée à ce rythme.",
    ),
    _definition(
        "ia-rupture",
        "IA",
        "IA : rupture",
        "Quatre fois le rythme observé par l'OCDE pour l'automatisation en 2012-2019. "
        "Hypothèse extrême, pour donner l'ordre de grandeur d'un choc inédit.",
    ),
    _definition(
        "ia-chomage",
        "IA",
        "IA : rupture et chômage de masse",
        "La thèse de dirigeants de la tech : l'IA remplace une grande part du travail exposé, sans "
        "nouveaux emplois pour compenser. Calé pour que l'emploi total baisse de 10 % en 5 ans "
        "(2026-2031), borne basse de la prévision de Dario Amodei (Anthropic, mai 2025). Aucun "
        "précédent : hypothèse, pas prévision.",
    ),
    _definition(
        "crise-1993",
        "Crise",
        "Récession comme en 1993",
        "L'écart à la tendance observé 3 ans après la récession de 1993, appliqué à partir "
        "de 2027.",
    ),
    _definition(
        "crise-2008",
        "Crise",
        "Récession comme en 2008",
        "L'écart à la tendance observé 3 ans après la crise de 2008, appliqué à partir de 2027.",
    ),
    _definition(
        "crise-covid",
        "Crise",
        "Choc comme le COVID",
        "L'écart à la tendance observé 2 ans après 2019, appliqué à partir de 2027. Écart "
        "brut : le bruit habituel n'a pas pu être mesuré.",
    ),
    _definition(
        "budget-gel",
        "Budget",
        "Gel des emplois publics",
        "La part du métier exercée dans l'administration, l'enseignement, la santé et "
        "l'action sociale cesse de croître.",
    ),
    _definition(
        "budget-rgpp",
        "Budget",
        "Rigueur comme la RGPP",
        "Cette même part baisse de 1,35 % par an, le rythme des suppressions de postes de "
        "l'État en 2009-2012.",
    ),
]


@dataclass(frozen=True)
class ScenarioInputs:
    ilo_pdf: Path
    insee_matrix: Path
    dares_pcs_fap: Path
    census: tuple[Path, ...]
    bascule: Path
    survey: tuple[tuple[str, Path], ...] = ()  # enquête Emploi : (année, fichier)
    rome_fap: Path | None = None  # Dares, table ROME × qualification → FAP 2021
    rome_mobility: Path | None = None  # France Travail, ROME 4.0, rubrique mobilité
    rome_codes: Path | None = None  # France Travail, ROME 4.0, référentiel des codes


def _old_to_new_split(bascule: Path) -> dict[str, dict[str, float]]:
    """FAP 2009 (87 familles) → FAP 2021 (86) : sous-familles à parts égales (pré-enregistré)."""
    from python_calamine import CalamineWorkbook

    rows = (
        CalamineWorkbook.from_path(str(bascule)).get_sheet_by_name("FAP2009_FAP86").to_python()[1:]
    )
    acc: dict[str, dict[str, float]] = defaultdict(lambda: defaultdict(float))
    subs: dict[str, set[str]] = defaultdict(set)
    for r in rows:
        code = str(r[0]).strip()
        fam = "T2Z" if code[:3] in ("T2A", "T2B") else code[:3]
        acc[fam][str(r[2]).strip()] += float(str(r[4]))
        subs[fam].add(code)
    return {f: {n: v / len(subs[f]) for n, v in d.items()} for f, d in acc.items()}


def _crisis(
    old: EmploymentPanel,
    known: int,
    split: Mapping[str, Mapping[str, float]],
    weights: Mapping[str, float],
) -> tuple[dict[str, float], dict[str, bool]]:
    d = crisis_deviation(old, known, 3)
    band = normal_deviation_band(old, 3, exclude=OLD_CRISIS_YEARS)
    new = convert_values(d, split, weights)
    lo = convert_values({o: b[0] for o, b in band.items()}, split, weights)
    hi = convert_values({o: b[1] for o, b in band.items()}, split, weights)
    net = {c: not (lo.get(c, 0) <= v <= hi.get(c, 0)) for c, v in new.items()}
    return new, net


def build_scenarios(
    panel: EmploymentPanel,
    old: EmploymentPanel,
    outlook_people: Mapping[str, list[list[float]]],
    inputs: ScenarioInputs,
) -> tuple[dict[str, dict[str, object]], dict[str, object]]:
    pcs_fap = read_dares_pcs_fap(inputs.dares_pcs_fap)
    counts, public_by_pcs = read_census(inputs.census)
    pcs_isco = read_insee_pcs_isco(inputs.insee_matrix)
    gradients = read_ilo_pdf(inputs.ilo_pdf)
    exposure: dict[str, Exposure] = family_exposure(counts, pcs_fap, pcs_isco, gradients)
    public = convert_values(public_by_pcs, pcs_fap, counts)
    last = max(panel.years())
    codes = sorted(panel.occupations_in(last))
    weights = {c: panel.employment(c, last) for c in codes}
    index = {c: exposure[c].index for c in codes}
    beta = beta_from_reference(index, weights)
    mean = sum(index[c] * weights[c] for c in codes) / sum(weights.values())
    z_ai = standardize(index)

    split = _old_to_new_split(inputs.bascule)
    old_weights = {o: old.employment(o, 2006) for o in old.occupations_in(2006)}
    c1993, n1993 = _crisis(old, 1991, split, old_weights)
    c2008, n2008 = _crisis(old, 2007, split, old_weights)
    covid = crisis_deviation(panel, 2019, 2)

    growth = {
        c: math.log(panel.share(c, 2019) / panel.share(c, 2004))
        for c in codes
        if panel.share(c, 2004) > 0
    }
    rho = spearman([index[c] for c in growth], list(growth.values()))

    # v10 : la crise démarre l'année de la récession constatée par l'Insee (sinon 2027).
    gdp_cache = Path("data/cache/insee_pib.json")
    crisis_from = crisis_start(
        json.loads(gdp_cache.read_text(encoding="utf-8"))["growth"] if gdp_cache.exists() else None
    )
    per_family: dict[str, dict[str, object]] = {}
    for c in codes:
        now = weights[c]
        path = outlook_people[c]
        scen: dict[str, object] = {}
        gap = index[c] - mean
        for key, speed in AI_SPEEDS.items():
            # « comme les vagues passées » et « deux fois plus vite » : rythme français mesuré ;
            # « rupture » : référence OCDE × 4 (pré-enregistrement v4, Q3)
            rate = (
                HISTORICAL_SLOPE * speed * z_ai[c] if key != "ia-rupture" else -beta * speed * gap
            )
            scen[key] = {"path": [[y, round(v * math.exp(rate * (y - last)))] for y, v, *_ in path]}
        scen["ia-rythme"] = {
            "path": [
                [
                    y,
                    round(
                        v
                        * math.exp(
                            diffusion_effect(AI_PACE, HISTORICAL_SLOPE, z_ai[c], int(y), last)
                        )
                    ),
                ]
                for y, v, *_ in path
            ]
        }
        for key, d, net in [
            ("crise-1993", c1993, n1993),
            ("crise-2008", c2008, n2008),
            ("crise-covid", covid, None),
        ]:
            if c not in d:
                continue
            k = d[c]
            scen[key] = {
                "path": [[y, round(v * (1 + k) if y >= crisis_from else v)] for y, v, *_ in path],
                "net": None if net is None else bool(net.get(c, False)),
            }
        share = public.get(c, 0.0)
        for key, rate in [("budget-gel", 0.0), ("budget-rgpp", RGPP_RATE)]:
            scen[key] = {
                "path": [
                    [y, round((1 - share) * v + share * now * (1 + rate) ** (y - last))]
                    for y, v, *_ in path
                ]
            }
        e = exposure[c]
        per_family[c] = {
            "exposure": {
                "index": round(e.index, 3),
                "share_exposed": round(e.share_exposed, 3),
                "share_high": round(e.share_high, 3),
                "public_share": round(share, 3),
            },
            "scenarios": scen,
        }
    meta: dict[str, object] = {
        "definitions": DEFINITIONS,
        "shown": SHOWN,
        "ai": {
            "beta": round(beta, 4),
            "historical_slope": HISTORICAL_SLOPE,
            "pace": {
                "computer_pp_per_year": round(AI_PACE.computer_pp_per_year, 3),
                "ai_level_base": round(AI_PACE.ai_level_base, 2),
                "ai_pp_per_year": round(AI_PACE.ai_pp_per_year, 2),
                "cap": AI_PACE.cap,
                "cap_year": next(
                    y for y in range(last, last + 100) if AI_PACE.level(y, last) >= AI_PACE.cap
                ),
            },
            "oecd_annual_gap": round(OECD_ANNUAL_GAP, 4),
            "quartile_gap": round(quartile_gap(index, weights), 3),
            "mean_exposure": round(mean, 3),
            "check_rank_2004_2019": None if rho is None else round(rho, 3),
            "census_people": round(sum(counts.values())),
        },
        "crises": {
            "net_1993": sum(n1993.values()),
            "net_2008": sum(n2008.values()),
            "families": len(codes),
        },
    }
    if inputs.rome_fap and inputs.rome_mobility and inputs.rome_codes:
        links = family_links(
            read_mobilities(inputs.rome_mobility, inputs.rome_codes),
            read_dares_rome_fap(inputs.rome_fap),
        )
        for c in codes:
            per_family[c]["pathways"] = [
                {"code": p.code, "strength": round(p.strength, 2), "less_exposed": p.less_exposed}
                for p in rank_pathways(links, index, c)
                if p.code in index
            ]
    if inputs.survey:
        meta["early_signal"] = early_signal(dict(inputs.survey), counts, pcs_isco, gradients)
    _add_mass_unemployment(per_family, index)
    return per_family, meta


def _add_mass_unemployment(
    per_family: dict[str, dict[str, Any]], index: Mapping[str, float]
) -> None:
    """Rupture IA (v8, définition v11) : trajectoire « IA au rythme actuel » × baisse liée à
    l'exposition, calée pour que l'emploi total baisse de 10 % de 2026 à 2031."""
    end = MASS_START + MASS_YEARS

    def at(path: list[list[float]], year: int) -> float:
        return next(v for y, v in path if y == year)

    rythme = {
        c: f["scenarios"]["ia-rythme"]["path"]
        for c, f in per_family.items()
        if "ia-rythme" in f.get("scenarios", {})
    }
    paths = {c: (at(p, MASS_START), at(p, end)) for c, p in rythme.items()}
    k = mass_unemployment_rate_on_paths(paths, index, drop=MASS_DROP, years=MASS_YEARS)
    for c, p in rythme.items():
        per_family[c]["scenarios"]["ia-chomage"] = {
            "path": [[y, round(v * math.exp(-k * index[c] * max(0, y - MASS_START)))] for y, v in p]
        }


FIRST_SURVEY_YEAR = 2021
PRE = [f"{y}T{q}" for y in (2021, 2022) for q in (1, 2, 3, 4)]
POST = [f"2025T{q}" for q in (1, 2, 3, 4)]


def early_signal(
    survey: Mapping[str, Path],
    counts: Mapping[str, float],
    pcs_isco: Mapping[str, Mapping[str, float]],
    gradients: Mapping[str, int],
) -> dict[str, object]:
    """Pré-enregistré : docs/preregistration/2026-11-20-signaux-precoces-ia.md."""
    cells = read_survey(dict(survey))
    isco4: dict[str, float] = defaultdict(float)
    for pcs, n in counts.items():
        for code, p in pcs_isco.get(pcs, {}).items():
            isco4[code] += n * p
    index = group_exposure(isco4, gradients, digits=2)
    weights: dict[str, float] = defaultdict(float)
    for (t, g, _), v in cells.items():
        if t in PRE:
            weights[g] += v
    groups = tercile_groups({g: index.get(g, 0.0) for g in weights}, weights)
    agg: dict[tuple[str, str, str], float] = defaultdict(float)
    for (t, g, age), v in cells.items():
        if groups.get(g) in ("high", "low"):
            agg[(t, groups[g], age)] += v
    series = did_series(agg, baseline=PRE)
    result = read_signal(series, pre=PRE, post=POST)
    return {
        **{k: round(v, 4) if isinstance(v, float) else v for k, v in result.items()},
        "series": [[t, round(v, 4)] for t, v in sorted(series.items())],
        "young_exposed_2025": round(sum(agg[(t, "high", "young")] for t in POST) / len(POST)),
        "groups_high": sorted(g for g, k in groups.items() if k == "high"),
    }


def census_files(folder: Path) -> tuple[Path, ...]:
    """Fichiers de données du recensement (FD_*.csv), sans les fichiers de description."""
    files: Iterable[Path] = sorted(folder.glob("**/FD_*.csv")) or sorted(folder.glob("*.parquet"))
    return tuple(files)


def survey_files(folder: Path) -> tuple[tuple[str, Path], ...]:
    """Fichiers détail de l'enquête Emploi rangés par année : dossier yAAAA/…/FD*.csv.
    Seules les années 2021 et suivantes ont la profession internationale (pré-enregistré)."""
    found = []
    for year_dir in sorted(folder.glob("y20[2-9][0-9]")):
        if int(year_dir.name[1:]) < FIRST_SURVEY_YEAR:
            continue
        data = [p for p in year_dir.glob("**/*.csv") if p.name.upper().startswith("FD")]
        if data:
            found.append((year_dir.name[1:], data[0]))
    return tuple(found)
