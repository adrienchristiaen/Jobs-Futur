"""Source CSV au format long : une ligne = (métier, année, effectif).

Colonnes obligatoires : occupation, year, employment. Les autres sont ignorées.
"""

from __future__ import annotations

import csv
import hashlib
from collections.abc import Iterator
from pathlib import Path

from futurmetiers.domain.panel import EmploymentPanel

REQUIRED = ("occupation", "year", "employment")


class CsvFormatError(ValueError):
    pass


class CsvEmploymentSource:
    def __init__(self, path: Path) -> None:
        self._path = path

    def fingerprint(self) -> str:
        """Empreinte SHA-256 du fichier : prouve sur quelles données un résultat a été obtenu."""
        return hashlib.sha256(self._path.read_bytes()).hexdigest()

    def _records(self) -> Iterator[tuple[str, int, float]]:
        with self._path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
            if missing:
                raise CsvFormatError(f"colonnes manquantes : {', '.join(missing)}")
            for line_no, row in enumerate(reader, start=2):
                try:
                    yield row["occupation"].strip(), int(row["year"]), float(row["employment"])
                except (TypeError, ValueError) as exc:
                    raise CsvFormatError(f"ligne {line_no} illisible : {row}") from exc

    def load(self) -> EmploymentPanel:
        return EmploymentPanel.from_records(self._records())
