"""Fichiers déposés à la main (sites fermés aux robots). Les noms changent d'une édition à
l'autre (années, préfixe ajouté au téléchargement, suffixe « _1 ») : on les reconnaît par leur
nom de base et on prend toujours l'édition la plus récente."""

from __future__ import annotations

import re
from pathlib import Path


def _base(name: str) -> str:
    """Nom sans années, préfixe d'envoi, « _1 », accents ni ponctuation : « Kinésithérapeutes
    RPPS 2017-2026.xlsx » et « Kin_sith_rapeutes_RPPS_2017-2027_1.xlsx » donnent la même base."""
    name = re.sub(r"^[0-9a-f]{8}-", "", name.strip())  # préfixe ajouté par certains envois
    name = re.sub(r"_\d\.xlsx$", ".xlsx", name)  # « _1 » des doublons de téléchargement
    name = re.sub(r"\d{4}", "", name.lower())
    return re.sub(r"[^a-z0-9]+", "_", name).strip("_")


def _years(name: str) -> tuple[int, ...]:
    return tuple(
        sorted((int(y) for y in re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", name)), reverse=True)
    )


def find_latest(folder: Path, reference: str) -> Path | None:
    """Même famille que `reference` (mêmes mots, années quelconques), la plus récente."""
    hits = [p for p in folder.glob("*.xlsx") if _base(p.name) == _base(reference)]
    return max(hits, key=lambda p: _years(p.name), default=None)


def find_named(folder: Path, keyword: str) -> Path | None:
    """Fichier dont le nom contient `keyword`, le plus récent."""
    hits = [p for p in folder.glob("*.xlsx") if keyword.lower() in p.name.lower()]
    return max(hits, key=lambda p: _years(p.name), default=None)


def pick_latest(titles: list[str], reference: str) -> str | None:
    """Parmi des noms de fichiers (catalogue en ligne), le plus récent de la famille."""
    hits = [t for t in titles if _base(t) == _base(reference)]
    return max(hits, key=_years, default=None)
