# Pré-enregistrement : premiers signaux de l'IA générative chez les jeunes (20 novembre 2026)

Écrit **avant** tout calcul sur ces données.

## Question

Depuis l'arrivée de ChatGPT (30 novembre 2022), l'emploi des jeunes a-t-il moins progressé
dans les métiers exposés à l'IA générative que dans les métiers peu exposés, en France ?
C'est la question qu'ont posée Brynjolfsson, Chandar et Chen (Stanford, « Canaries in the
Coal Mine », 2025) sur les données américaines.

## Données

- Insee, enquête Emploi en continu, fichiers détail 2021 à 2025 (les seules années où figure la
  profession au format international ISCO-08 à 2 chiffres, variable `ISCO2`).
- Personnes en emploi au sens du BIT (`ACTEU = 1`), pondération `EXTRIAN`, par trimestre (`TRIM`).
- Jeunes : 15-24 ans (`AGE6 = 15`). Comparaison : 25-49 ans (`AGE6 = 25`).
- **Apprentis et stagiaires exclus** (`STATUTDET = 24`) : l'apprentissage a explosé depuis 2019
  et touche les métiers de façon inégale ; le garder brouillerait la mesure.

## Exposition

- Exposition de chaque groupe ISCO à 2 chiffres : moyenne, pondérée par l'emploi (recensement
  2022 → PCS 2020 → ISCO-08 à 4 chiffres, Insee), du niveau de l'OIT ramené entre 0 et 1.
- Groupes « exposés » : le tiers de l'emploi le plus exposé ; « peu exposés » : le tiers le moins
  exposé (tiers calculés sur l'emploi de 2021-2022).

## Mesure

Pour chaque trimestre t :
`D(t) = ln(jeunes exposés / 25-49 ans exposés) − ln(jeunes peu exposés / 25-49 ans peu exposés)`,
moins sa moyenne sur les 8 trimestres de 2021-2022 (avant ChatGPT).

Un D négatif veut dire que la part des jeunes a reculé dans les métiers exposés par rapport aux
métiers peu exposés.

## Lecture (fixée à l'avance)

- Bruit habituel : la plage [min, max] de D sur les 8 trimestres d'avant ChatGPT.
- **Signal** si la moyenne de D sur les 4 trimestres de 2025 est sous le minimum de cette plage.
- **Pas de signal** si elle reste dans la plage. Au-dessus du maximum : signal inverse.
- Quel que soit le résultat, il est publié sur le site, avec ses limites : séries courtes,
  catégories à 2 chiffres assez larges, 15-24 ans plus larges que les 22-25 ans de Stanford.
