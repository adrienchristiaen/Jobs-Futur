# Test de confirmation — séries FAP 2009 d'époque (20 novembre 2026)

Pré-enregistrement : `docs/preregistration/2026-11-20-confirmation-fap2009.md`.
Code figé : tag `prereg-2026-11-20-confirmation-fap2009` (domaine identique au tag
`prereg-2026-11-20-damped5`).

- Données : Dares, FAP 2009, 84 familles, 1983–2013 (années centrales des moyennes sur 3 ans).
  SHA-256 du fichier brut `60733de5…1c43`, du CSV converti `bfdaf3ca…666e`.
- Horizon 5 ans, délai d'information 1 an.

## Test principal (données jamais vues) : GO

| données connues → cible | erreur naïf (pp) | erreur tendance amortie (pp) | sens juste | rang | couverture 80 % |
|---|---|---|---|---|---|
| 1994 → 2000 | 10,58 | **9,77** | 55 % | 0,30 | 82 % |
| 1995 → 2001 | 10,84 | **9,72** | 64 % | 0,34 | 80 % |
| 1996 → 2002 | 10,54 | **9,27** | 68 % | 0,42 | 83 % |

## Test secondaire (indicatif, 14 périodes de 1995 à 2008)

- La tendance amortie bat le naïf sur **13 périodes sur 14**. Seule exception : 2003 → 2008,
  perdue de justesse (8,93 contre 8,88 pp).
- Erreur réduite de 8 % à 17 % selon les périodes.
- Fourchettes bien calibrées : 76 % à 88 % des valeurs réelles dedans (cible 80 %).
- Classement des métiers : corrélation de rang de 0,25 à 0,52.

## Bilan des tests finaux à ce jour

| test | période | verdict | point faible |
|---|---|---|---|
| FAP 2021 rétropolée | 2019 → 2024 | NO-GO | fourchettes à 69,8 % (cible 70–90 %) |
| FAP 2009 d'époque | 1995 → 2002 | **GO** | — |

Lecture : la tendance amortie bat régulièrement « rien ne change », et ses fourchettes sont
en général bien calibrées. L'échec de 2019 → 2024 est le seul, il est de justesse, et il
tombe sur une période exceptionnelle (COVID, changement de nomenclature, séries rétropolées).
Comme prévu dans le pré-enregistrement, il reste inscrit : le modèle ne sera publié qu'après
un nouveau test réussi sur des données futures (2025 et après).
