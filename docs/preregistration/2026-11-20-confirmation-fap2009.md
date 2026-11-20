# Pré-enregistrement : test de confirmation sur les séries d'époque FAP 2009 (20 novembre 2026)

Écrit **avant** tout calcul sur ces données.

## Pourquoi ce test

Le test final du 20/11 (2019 → 2024) a échoué de justesse sur la calibration des fourchettes
(69,8 % pour une cible de 70 à 90 %). Ce test dit si l'échec est un accident ou un défaut
systématique, sur des données que le modèle n'a **jamais vues**.

## Données

- Dares, portraits statistiques des métiers, fichier « Dynamique de l'emploi » (FAP 2009),
  moyennes sur 3 ans de 1982-1984 à 2012-2014, fichier enregistré en avril 2016 :
  **séries d'époque, non rétropolées**.
- Année retenue : année centrale (1982-1984 → 1983). Délai d'information : 1 an.
- Règles fixées à l'avance :
  - T6Z et X0Z exclues (aucune donnée publiée) ;
  - T2A et T2B (séparées seulement à partir du milieu des années 1990) sont additionnées
    dans T2Z sur toute la période, pour une série continue.

## Modèle testé

**Exactement le modèle figé** au tag `prereg-2026-11-20-damped5` : tendance amortie sur 5 ans,
φ = 0,8, fourchette empirique à 80 %. Aucune modification du code du domaine.

## Test principal (données jamais vues)

- Horizon 5 ans, origines **1995, 1996, 1997** (cibles 2000, 2001, 2002). Ces cibles s'arrêtent
  en 2001-2003, avant toute année présente dans le fichier FAP 2021 déjà exploité.
- Règle go/no-go inchangée.

## Test secondaire (indicatif seulement)

Mêmes réglages, toutes les origines possibles de 1995 à 2008. Ces périodes recoupent des
années déjà vues dans l'autre nomenclature : résultat **indicatif, pas décisionnel**.

## Comment on lira le résultat

- Si le test principal passe : l'échec de 2019 → 2024 ressemble à un accident (période COVID),
  mais il reste enregistré. Le modèle reste non publiable tant qu'un nouveau test final,
  sur des données futures (2025 et après), ne l'a pas validé.
- S'il échoue aussi sur les fourchettes : le défaut est systématique, et il faudra élargir les
  fourchettes dans une version 2, à valider sur des données encore jamais vues.
