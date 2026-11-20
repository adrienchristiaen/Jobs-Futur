# Données à brancher

Le moteur attend un CSV long : `occupation,year,employment` (autres colonnes ignorées).
Aucune donnée réelle n'est incluse : seules des données synthétiques servent aux tests.

## Priorité 1 — séries longues et nomenclature stable

Le backtest a besoin de séries **longues** (dès les années 1980) avec une nomenclature
**cohérente dans le temps**. C'est le point le plus difficile.

| Pays | Source | Intérêt | À vérifier |
|---|---|---|---|
| États-Unis | IPUMS USA / IPUMS CPS, variable harmonisée `OCC1990` | Codes métiers harmonisés de 1980 à aujourd'hui : évite les ruptures SOC 2000/2010/2018 | Inscription gratuite obligatoire, conditions de citation |
| États-Unis | BLS Occupational Employment and Wage Statistics (OEWS) | Source officielle, détaillée | Ruptures de nomenclature, tables de passage SOC du BLS |
| France | Dares, séries par familles professionnelles (FAP) issues de l'enquête Emploi de l'Insee | Séries longues françaises | Format et profondeur exacts des fichiers, changements FAP 2009 / 2021 |

## Priorité 2 — exposition des tâches (pour les modèles candidats)

- O*NET (descriptions de tâches, versions archivées par année : utiliser la version
  disponible à la date d'origine, jamais la plus récente).
- Indice d'exposition de Webb (brevets), Felten et al. (AIOE), OIT 2025.
- Pour les origines anciennes, des mesures de tâches routinières (Autor, Levy, Murnane).

## Règles

- Conserver chaque fichier brut avec sa date de téléchargement et son URL.
- La transformation brut → CSV long doit être un script versionné et testé.
- Ne jamais utiliser une donnée publiée après l'année d'origine pour une projection.

## Offres d'emploi (Indeed Hiring Lab)
- `job_postings_by_sector_FR.csv` : https://raw.githubusercontent.com/hiring-lab/job_postings_tracker/master/FR/job_postings_by_sector_FR.csv (CC BY 4.0, mise à jour chaque semaine).
- Correspondance vers la FAP 86 : `data/mappings/indeed_categories_fap86.csv` (versionnée, faite à la main).
- Mise à jour seule : `python -m futurmetiers.cli update-postings --data site/data/site-data.json --indeed <csv> --indeed-map data/mappings/indeed_categories_fap86.csv` ; le workflow `pouls-hebdo.yml` le fait chaque lundi.

## Intitulés de métiers (ROME 4.0, France Travail)
- `rome_appellations_v462.csv` (référentiel des appellations) : sert à la recherche par intitulé (`--titles-out`).
