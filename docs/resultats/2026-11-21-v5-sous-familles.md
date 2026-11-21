# Résultats — v5 : sous-familles (225)

Protocole : `docs/preregistration/2026-11-21-v5-sous-familles.md` (tags `prereg-2026-11-21-v5`,
`prereg-2026-11-21-v5b`). Données Dares FAP 2021, 2004–2024. 4 essais possibles (horizon
5 ans, origines 2016–2019) : les méthodes ont besoin de 10 ans d'historique, et l'historique
2004–2024 ne permet donc pas de tester les horizons 10 et 15 ans à ce niveau.

| Candidat | Erreur (pp) | Couverture | Score d'intervalle |
|---|---|---|---|
| A tendance propre | 14,20 | 78 % | 0,937 |
| B part dans la famille | **14,01** | 59 % | 1,091 |
| B + zone de A (v5b) | **14,01** | **78 %** | **0,914** |

- v5 : A n'est pas plus juste que B → B retenu (règle figée). Sa zone est trop étroite (59 %).
- v5b : centre de B, zone de A → couverture 78 %, meilleur score → **adopté**.

En clair : pour une sous-famille, on part de l'avenir projeté de sa famille et de son poids
actuel dans cette famille ; la marge d'incertitude tient compte du fait que ce poids bouge.

Limites : 4 essais seulement, tous à 5 ans, sur séries rétropolées ; pas de test sur données
jamais vues (les séries d'époque n'existent qu'au niveau des familles). Au-delà de 5 ans, la
zone est élargie selon la même loi qu'aux familles, mais non vérifiée à ce niveau.
