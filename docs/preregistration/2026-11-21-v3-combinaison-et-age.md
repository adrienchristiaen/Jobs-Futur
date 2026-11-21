# Pré-enregistrement — v3 : combinaison retestée, scénarios « personnes âgées »

Rédigé le 2026-11-21, avant calcul. Tag : `prereg-2026-11-21-v3`.

## A. Combinaison retestée sur plus d'origines (test, décisionnel)
En v2, la combinaison n'était testable que sur 13 origines, parce qu'elle calibrait aussi sa
zone (10 ans d'historique + fenêtres de 6 ans). Ici, la **combinaison projette** (moyenne
géométrique : part constante, tendance amortie 5 ans φ 0,8, tendance amortie 10 ans φ 0,9) et
la **zone est calibrée sur les erreurs de la tendance amortie**, puis ajustée par métier comme en v2.

- Comparée à : le modèle publié (v2, zone par métier).
- Séries FAP 2009 et FAP 2021, horizons 5, 10, 15 ans, toutes les origines communes, délai 1 an.
- **Adoptée seulement si** : erreur de projection strictement plus petite, score d'intervalle
  pas plus grand, couverture entre 70 et 90 %. Sinon on garde v2 et on publie l'échec.

## B. Aides à domicile (T2A) et aides-soignants (V0X) : besoin × financement (scénarios)
- Besoin : personnes de 85 ans et plus, Insee, projections de population 2021-2070, scénario
  central (fichier `00_central.xlsx`), même source pour 2004–2024 et pour la suite.
- Emplois = emplois 2024 × (85 ans et plus à l'année t ÷ 2024) ^ e, avec trois valeurs de e :
  1 (l'emploi suit le besoin), l'élasticité observée 2004–2024 pour la famille (rapport des
  variations en log), 0 (gel).
- Ce sont des scénarios, pas une prévision : non testés sur le passé, affichés comme tels.
