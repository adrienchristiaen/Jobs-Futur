"""Pré-enregistrement : le test final ne tourne que sur un modèle figé dans Git.

Règle : HEAD doit porter un tag `prereg-*` et l'arbre de travail doit être propre.
Ainsi, impossible d'ajuster le modèle après avoir vu le résultat sans que ça se voie.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

TAG_PREFIX = "prereg-"


class NotPreregisteredError(RuntimeError):
    pass


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise NotPreregisteredError(f"git {' '.join(args)} a échoué : {result.stderr.strip()}")
    return result.stdout


def check_preregistered(repo: Path) -> str:
    """Renvoie le tag de pré-enregistrement, ou lève une erreur explicite."""
    if _git(repo, "status", "--porcelain").strip():
        raise NotPreregisteredError(
            "des modifications non commitées existent : le modèle n'est pas figé"
        )
    tags = [t for t in _git(repo, "tag", "--points-at", "HEAD").split() if t.startswith(TAG_PREFIX)]
    if not tags:
        raise NotPreregisteredError(
            f"HEAD ne porte aucun tag {TAG_PREFIX}* : créez-le AVANT de lancer le test final"
        )
    return sorted(tags)[0]
