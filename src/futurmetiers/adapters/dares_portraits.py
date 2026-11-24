"""Dares, « Portraits statistiques des métiers » (FAP 2021, 341 métiers), fichiers open data.
Le site de la Dares est fermé aux robots : les fichiers sont déposés à la main dans
data/manuel/dares (une fois par an, voir data/manuel/README.md) ; sans eux, le site
fonctionne quand même."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from pathlib import Path
from typing import Any

Row = Sequence[Any]


def read_rows(path: Path) -> list[list[Any]]:
    from python_calamine import CalamineWorkbook

    return [
        list(r) for r in CalamineWorkbook.from_path(str(path)).get_sheet_by_index(0).to_python()[1:]
    ]


def series_from_rows(rows: Sequence[Row]) -> dict[str, dict[int, float]]:
    """« Dynamique de l'emploi » : année, code FAP, libellé, effectif."""
    out: dict[str, dict[int, float]] = defaultdict(dict)
    for year, code, _, n in rows:
        if code and n not in (None, ""):
            out[str(code)][int(year)] = float(n)
    return dict(out)


def _latest(rows: Sequence[Row], period_col: int) -> str:
    return max(str(r[period_col]) for r in rows)


def _share(rows: Sequence[Row], keep: set[str], period: str) -> dict[str, float]:
    out: dict[str, float] = defaultdict(float)
    for code, _, kind, p, pct, *_ in rows:
        if p == period and kind in keep:
            out[str(code)] += float(pct)
    return {c: round(v, 3) for c, v in out.items()}


def _reference(rows: Sequence[Row], keep: set[str], period: str) -> float:
    """Part pour l'ensemble des métiers, sur les grands domaines (codes d'une lettre) :
    l'emploi total de chaque domaine se déduit d'une ligne (effectif / pourcentage)."""
    num: dict[str, float] = defaultdict(float)
    total: dict[str, float] = {}
    for code, _, kind, p, pct, n in rows:
        if p != period or len(str(code)) != 1 or not pct:
            continue
        total.setdefault(str(code), float(n) / float(pct))
        if kind in keep:
            num[str(code)] += float(n)
    den = sum(total.values())
    return round(sum(num.values()) / den, 3) if den else 0.0


def quality_from_rows(
    wish: Sequence[Row], status: Sequence[Row], hours: Sequence[Row], salary: Sequence[Row]
) -> dict[str, Any]:
    period = _latest(wish, 3)
    stay = {"Ne souhaite pas changer"}
    cdi = {"CDI"}
    short = {"CDD", "Intérimaires"}
    sat = {"Travail le samedi"}
    parts: dict[str, dict[str, float]] = {
        "stay": _share(wish, stay, period),
        "cdi": _share(status, cdi, period),
        "short": _share(status, short, period),
        "saturday": _share(hours, sat, period),
        "salary": {str(c): round(float(v)) for c, _, p, v in salary if p == period and v},
    }
    groups: dict[str, dict[str, float]] = defaultdict(dict)
    for key, values in parts.items():
        for code, v in values.items():
            groups[code][key] = v
    ref = {
        "stay": _reference(wish, stay, period),
        "cdi": _reference(status, cdi, period),
        "short": _reference(status, short, period),
        "saturday": _reference(hours, sat, period),
    }
    return {"period": period, "groups": dict(groups), "all": ref}


KEYWORDS = {
    "effectifs": "Dynamique_de_lemploi",
    "souhait": "souhait_de_changement",
    "statut": "structure_par_statut",
    "horaires": "horaires_de_travail_atypiques",
    "salaire_median": "salaire_mensuel_net_m",
}


def load(folder: Path) -> tuple[dict[str, dict[int, float]], dict[str, Any] | None]:
    """(effectifs par groupe, indicateurs de qualité) ; vides si les fichiers manquent."""
    from futurmetiers.manual_files import find_named

    f = {k: find_named(folder, kw) for k, kw in KEYWORDS.items()} if folder.exists() else {}
    eff = f.get("effectifs")
    series = series_from_rows(read_rows(eff)) if eff else {}
    if not all(f.get(k) for k in ("souhait", "statut", "horaires", "salaire_median")):
        return series, None
    q = quality_from_rows(
        wish=read_rows(f["souhait"]),  # type: ignore[arg-type]
        status=read_rows(f["statut"]),  # type: ignore[arg-type]
        hours=read_rows(f["horaires"]),  # type: ignore[arg-type]
        salary=read_rows(f["salaire_median"]),  # type: ignore[arg-type]
    )
    return series, q
