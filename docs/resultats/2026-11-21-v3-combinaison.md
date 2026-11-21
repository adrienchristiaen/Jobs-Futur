# Résultat — v3 : la moyenne de trois méthodes est adoptée (gain modeste)

Pré-enregistrement : `docs/preregistration/2026-11-21-v3-combinaison-et-age.md` (tag
`prereg-2026-11-21-v3`). Détail : `2026-11-21-v3-combinaison.json`.

31 origines communes (FAP 2009 : 14 à 5 ans, 9 à 10 ans, 4 à 15 ans ; FAP 2021 : 4 à 5 ans).

| | erreur (pp) | couverture | score d'intervalle |
|---|---|---|---|
| v2 (tendance amortie, zone par métier) | 11,67 | 83,5 % | 0,712 |
| v3 (moyenne de trois méthodes, même zone) | **11,44** | 84,2 % | **0,706** |

Les trois conditions sont remplies : **adoptée**. Gain d'environ 2 % sur l'erreur. Par série et
horizon : mieux à 5 ans (8,89 → 8,59 ; 10,66 → 10,27) et à 10 ans (13,68 → 13,42), un peu
moins bien à 15 ans (17,92 → 18,12, sur 4 origines seulement).

Effet sur le site : 0 hausse probable, 0 baisse probable, 79 familles où l'on ne peut pas
trancher, 7 aux chiffres trop fragiles. La méthode est plus juste, mais elle ne tranche pas.

## B. Scénarios « personnes âgées » (non testés, affichés comme scénarios)
Personnes de 85 ans et plus (Insee, scénario central) : 2,38 millions en 2024, 3,80 millions
en 2040 (+60 %). Rythme observé 2004–2024 : élasticité 0,42 pour les aides à domicile, 0,52
pour les aides-soignants. Aides à domicile en 2040 : 502 000 (gel), 610 000 (comme 2004–2024),
801 000 (suit le besoin) ; la tendance seule donnait 475 000, ce qui montre l'intérêt de
raisonner par le besoin pour ces métiers.
