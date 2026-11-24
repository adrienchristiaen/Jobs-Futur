# futur-metiers

Site « Futurs des métiers » : pour un métier précis, combien de personnes l'exercent, comment
son marché du travail évolue, et ce que disent des projections testées sur le passé.

## Zéro maintenance

Chaque lundi, `.github/workflows/mise-a-jour.yml` :
1. cherche les nouvelles éditions de chaque source (catalogues Insee, data.gouv, API France
   Travail) et ne télécharge que ce qui a changé ;
2. recalcule tout, lance les tests et les garde-fous (`check-site`) ;
3. publie sur GitHub Pages. En cas d'échec, le site en ligne ne change pas et un ticket
   s'ouvre ; il se ferme seul au prochain succès.

Données gardées dans le dépôt : seulement des agrégats légers (`data/cache/`), jamais les
fichiers bruts. Secrets facultatifs : `FT_CLIENT_ID`, `FT_CLIENT_SECRET` (francetravail.io).
Seul point manuel : les fichiers de la Dares (site fermé aux robots), une fois par an.
**Mode d'emploi : [`data/manuel/README.md`](data/manuel/README.md)** (quoi télécharger, où, comment
le déposer).

## Moteur de backtest

Socle du site « futur des métiers ». Avant de dessiner la moindre courbe de futur, ce
moteur répond à une seule question : **notre méthode aurait-elle bien prédit 2000–2020 ?**
Si la réponse est non, le site ne publie pas de projection.

## Ce que fait le moteur

1. Charge un panel d'emploi par métier et par année (CSV long).
2. Se place « comme en » une année d'origine : le modèle ne reçoit **que** les années
   ≤ origine (`EmploymentPanel.until`). La triche temporelle est rendue impossible par
   construction, et un test espion le vérifie.
3. Projette la **part** de chaque métier dans l'emploi à l'horizon (convention du BLS).
4. Note la projection face à la réalité :
   - **erreur** : somme des écarts absolus de part, en points de pourcentage ;
   - **sens juste** : hausse / stable / baisse bien prévus ;
   - **rang (Spearman)** : les métiers sont-ils bien classés du plus au moins dynamique ;
   - **couverture** : part des valeurs réelles tombées dans la fourchette annoncée.
5. Applique la **règle go / no-go** (`domain/gate.py`) contre la référence naïve.

## La règle go / no-go

Un modèle candidat passe seulement si, à la fois :

- son erreur est **inférieure à celle du modèle naïf sur chaque période** (pas seulement en moyenne) ;
- sa corrélation de rang moyenne est **strictement positive** ;
- ses fourchettes à 80 % contiennent **entre 70 % et 90 %** des valeurs réelles.

## Règle anti-triche : le pré-enregistrement

- Ajustez librement en **mode exploratoire** sur la période d'apprentissage (ex. origines ≤ 2005).
- Quand le modèle est prêt : commitez, puis taguez `prereg-AAAA-MM-JJ`.
- Lancez le test final avec `--holdout`. La commande **refuse de tourner** si l'arbre de
  travail est modifié ou si HEAD ne porte pas de tag `prereg-*`.
- Publiez le résultat quel qu'il soit, avec l'empreinte SHA-256 des données affichée.
- Toute modification ultérieure = nouvelle version, nouveau tag, l'ancien résultat reste public.

## Utilisation

```bash
pip install -e ".[dev]"
pytest && ruff check . && mypy

# exploration
futurmetiers backtest --data data/panel.csv --origins 2000,2005 --horizon 10 --candidate trend5

# test final (après tag prereg-*)
futurmetiers backtest --data data/panel.csv --origins 2010 --horizon 10 --candidate trend5 --holdout
```

Codes de sortie : `0` GO, `1` NO-GO, `2` erreur ou modèle non pré-enregistré.

La fourchette d'un modèle est calibrée sur ses propres erreurs passées, **dans l'historique
uniquement**. Il faut donc un historique long : pour une origine 2000 à 10 ans avec
`trend5`, il faut des données dès 1985 environ. Sinon le moteur refuse plutôt que d'inventer.

## Architecture (hexagonale)

```
src/futurmetiers/
  domain/        # pur, sans I/O, 100 % testé
    panel.py       données immuables + troncature temporelle
    forecast.py    projection + fourchette validée
    ports.py       interfaces ProjectionModel, EmploymentSource
    baselines.py   naive, trendN, EmpiricalBand (décorateur de fourchette)
    metrics.py     erreur, sens, Spearman, couverture
    backtest.py    orchestration d'un backtest
    gate.py        règle go / no-go
  adapters/      # le monde extérieur
    csv_source.py      lecture CSV + empreinte SHA-256
    preregistration.py vérification Git du pré-enregistrement
  cli.py
```

Ajouter un modèle = écrire une classe respectant `ProjectionModel`, sans toucher au moteur.

## Limites assumées

- Entre 2000 et 2020, l'IA générative n'existait pas : le backtest valide la **méthode**
  sur les technologies passées (logiciels, robots, délocalisations), pas l'effet de l'IA
  générative. Le passage de l'un à l'autre reste une hypothèse affichée sur le site.
- Les changements de nomenclature font disparaître des métiers : ils sont listés à part,
  jamais cachés. La qualité des tables de correspondance conditionne tout le reste.

## Le site (`site/`)

JavaScript sans dépendance, modules testés avec `node --test`, assemblés en une seule page.

```bash
# 1. données du site (fichiers Dares dans data/raw/)
futurmetiers export-site --fap2021 data/raw/dynamique_emploi_2004_2024.xlsx \
  --ages data/raw/structure_age.xlsx --fap2009 data/raw/fap2009_dynamique_emploi.xls \
  --out site/data/site-data.json \
  --ilo data/raw/ilo_wp140.pdf --insee-isco data/raw/insee_pcs2020_isco08.csv \
  --dares-pcs data/raw/pcs2020_fap2021.xlsx --bascule data/raw/bascule_fap2009_fap2021.xlsx \
  --census chemin/vers/recensement-2022/   # scénarios IA, crises, budgets (facultatif)
# 2. tests et assemblage
cd site && npm test && npm run build   # → site/dist/index.html + site-data.json
```

Le modèle affiché est exactement celui des tests (`site_build.published_model`), et les scores
de validation de la page sont recalculés à chaque export, jamais recopiés à la main.

Voir `data/README.md` pour les sources de données à brancher.

## Scénarios « et si… »

Règles écrites avant calcul : `docs/preregistration/2026-11-20-scenarios-ia-crises-budgets.md`.
Code : `domain/exposure.py`, `domain/scenarios.py`, `scenario_build.py`. Le recensement 2022 de
l'Insee (fichiers détail « individus localisés à la région », 5 fichiers régionaux) n'est pas
versionné : il se télécharge sur insee.fr (page 8590183).
