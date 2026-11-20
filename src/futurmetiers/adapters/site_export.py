"""Prépare le fichier de données du site.

Les parts projetées sont converties en nombre de personnes **à emploi total constant**
(celui de la dernière année connue) : c'est une hypothèse, affichée comme telle sur le site.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from futurmetiers.domain.outlook import OutlookPoint
from futurmetiers.domain.panel import EmploymentPanel


@dataclass(frozen=True, slots=True)
class FamilyInfo:
    label: str
    domain: str
    keywords: tuple[str, ...]
    senior_share: float | None  # part des 55 ans et plus
    young_share: float | None  # part des moins de 30 ans


def build_payload(
    panel: EmploymentPanel,
    outlook: Mapping[str, Sequence[OutlookPoint]],
    families: Mapping[str, FamilyInfo],
    domains: Mapping[str, str],
    validation: Sequence[Mapping[str, object]],
    meta: Mapping[str, object],
) -> dict[str, object]:
    last = max(panel.years())
    total = panel.total(last)
    rows = []
    for code, info in families.items():
        if code not in outlook:
            raise ValueError(f"pas de projection pour {code}")
        history = [
            [year, panel.employment(code, year)]
            for year in panel.years()
            if code in panel.occupations_in(year)
        ]
        rows.append(
            {
                "code": code,
                "label": info.label,
                "domain": info.domain,
                "keywords": list(info.keywords),
                "senior_share": info.senior_share,
                "young_share": info.young_share,
                "history": history,
                "outlook": [
                    [p.year, round(p.share * total), round(p.lower * total), round(p.upper * total)]
                    for p in outlook[code]
                ],
            }
        )
    rows.sort(key=lambda r: -panel.employment(str(r["code"]), last))
    return {
        "meta": {**meta, "last_year": last, "total_last_year": total},
        "domains": dict(domains),
        "validation": list(validation),
        "families": rows,
    }
