"""Banque de données macroéconomiques de l'Insee (SDMX, sans clé) : PIB trimestriel.

Résistant aux changements de base : le jeu de données le plus récent est choisi par son nom
(CNT-<base>-PIB-EQB-RF) et la série par son intitulé, jamais par un numéro écrit en dur."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from futurmetiers.sources import Fetch, http_get

BDM = "https://bdm.insee.fr/series/sdmx"
LEVEL = (
    "Produit intérieur brut total - Volume aux prix de l'année précédente chaînés - Série CVS-CJO"
)
GROWTH = "Évolution du " + LEVEL


def latest_dataflow(ids: list[str]) -> str:
    cands = [i for i in ids if re.fullmatch(r"CNT-\d{4}-PIB-EQB-RF", i)]
    return max(cands, key=lambda i: int(i.split("-")[1]))


def parse_series(xml: str) -> list[dict[str, Any]]:
    out = []
    for m in re.finditer(r"<Series ([^>]*)>(.*?)</Series>", xml, re.S):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
        obs = re.findall(r'TIME_PERIOD="(\d{4})-Q(\d)"[^>]*?OBS_VALUE="([^"]+)"', m.group(2))
        out.append(
            {"title": attrs.get("TITLE_FR", ""), "obs": {f"{y}T{q}": float(v) for y, q, v in obs}}
        )
    return out


def pick(series: list[dict[str, Any]], title: str, exact: bool = False) -> dict[str, float]:
    """Série dont l'intitulé est `title` (exact) ou se termine par `title` (préfixe de base)."""
    for s in series:
        if (s["title"] == title) if exact else s["title"].endswith(title):
            return dict(s["obs"])
    raise LookupError(title)


def fetch_gdp(fetch: Fetch = http_get, last: int = 40) -> dict[str, Any]:
    flows = re.findall(
        r'<str:Dataflow[^>]*id="([^"]+)"', fetch(f"{BDM}/dataflow/FR1/all").decode("utf-8")
    )
    flow = latest_dataflow(flows)
    xml = fetch(f"{BDM}/data/{flow}?lastNObservations={last}").decode("utf-8")
    series = parse_series(xml)
    return {
        "dataflow": flow,
        "growth": pick(series, GROWTH),
        "level": pick(series, LEVEL, exact=True),
    }


def update(cache: Path, fetch: Fetch = http_get) -> bool:
    """Met à jour le cache ; garde l'ancien si l'Insee ne répond pas ou change de format."""
    try:
        data = fetch_gdp(fetch)
    except (OSError, LookupError, ValueError) as err:
        print(f"PIB : Insee injoignable ou format changé ({err}), cache conservé.")
        return False
    cache.write_text(json.dumps(data, sort_keys=True, indent=1), encoding="utf-8")
    print(f"PIB : {data['dataflow']}, dernier trimestre {max(data['growth'])}.")
    return True
