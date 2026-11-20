"""Garde-fou avant mise en ligne : si les données semblent cassées, on ne publie pas."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

EXPECTED_FAMILIES = 86


def _finite(value: Any) -> bool:
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, dict):
        return all(_finite(v) for v in value.values())
    if isinstance(value, list):
        return all(_finite(v) for v in value)
    return True


def check_site_data(data: dict[str, Any], previous: dict[str, Any] | None = None) -> list[str]:
    problems = []
    families = data.get("families", [])
    if len(families) != EXPECTED_FAMILIES:
        problems.append(f"{len(families)} familles au lieu de {EXPECTED_FAMILIES}")
    for f in families:
        if not f.get("history") or not f.get("outlook"):
            problems.append(f"{f.get('code')} : série ou projection manquante")
    if not _finite(data):
        problems.append("valeur non finie (NaN ou infini) dans les données")
    if previous:

        def total(d: dict[str, Any]) -> float:
            return float(
                sum(f["history"][-1][1] for f in d.get("families", []) if f.get("history"))
            )

        old, new = total(previous), total(data)
        if old and abs(new / old - 1) > 0.15:
            problems.append(f"emploi total passé de {old:.0f} à {new:.0f} : écart suspect")
        for key in ("scenarios", "extras", "postings"):
            if key in previous.get("meta", {}) and key not in data.get("meta", {}):
                problems.append(f"bloc « {key} » disparu")
    return problems


def check_file(path: Path, previous: Path | None = None) -> list[str]:
    data = json.loads(path.read_text(encoding="utf-8"))
    old = (
        json.loads(previous.read_text(encoding="utf-8")) if previous and previous.exists() else None
    )
    return check_site_data(data, old)
