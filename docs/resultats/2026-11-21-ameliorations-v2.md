# Résultat — améliorations v2 : la zone probable par métier est adoptée

Pré-enregistrement : `docs/preregistration/2026-11-21-ameliorations-v2.md`
(tag `prereg-2026-11-21-ameliorations-v2`). Détail : `2026-11-21-ameliorations-v2.json`.

## Test pré-enregistré (13 origines communes à tous les candidats, FAP 2009, 2000–2008, horizons 5 et 10 ans)

| candidat | erreur (pp) | couverture | score d'intervalle | métiers tranchés |
|---|---|---|---|---|
| actuel | 10,44 | 79,0 % | 0,717 | 5,8 % |
| zone par métier | 10,44 | 83,2 % | 0,649 | 0,7 % |
| rétrécissement | 10,45 | 77,9 % | 0,712 | 4,2 % |
| rétrécissement + zone | 10,45 | 82,2 % | 0,648 | 0,7 % |
| combinaison + zone | **9,95** | 81,0 % | **0,643** | 0,3 % |

Règle : passent `zone par métier` et `combinaison + zone`. Le score le plus bas est celui de la
combinaison, mais `zone par métier` est à moins de 1 % (0,6491 contre 0,6496) : la règle retient
le plus simple. **Adopté : zone par métier.** Le rétrécissement est rejeté (projection un peu
moins juste).

## Limites et contrôle exploratoire (non décisionnel)
- La règle « origines communes à tous » a réduit le test à 13 origines d'une seule série : la
  combinaison demande 10 ans d'historique, ce qui exclut la série FAP 2021 et les débuts de la
  FAP 2009. C'est une faiblesse du protocole, signalée.
- Sans la combinaison, 31 origines communes (deux séries, 5, 10 et 15 ans) : la zone par métier
  améliore le score d'intervalle partout (5 ans FAP 2009 : 0,605 → 0,560 ; 10 ans : 0,912 →
  0,817 ; 15 ans : 1,13 → 1,04 ; 5 ans FAP 2021 : 0,718 → 0,675), couverture 83–84 %.
- **Effet inattendu, à dire clairement :** la zone par métier fait *moins* trancher le site
  (0,7 % de métiers tranchés au lieu de 5,8 %). Les métiers stables ont une zone plus étroite,
  mais leur tendance est faible ; les métiers instables, qui donnaient les verdicts, ont une
  zone plus large. Les anciens verdicts « hausse probable » reposaient surtout sur une zone
  trop étroite pour ces métiers-là.
- La combinaison garde une projection nettement plus juste (9,95 contre 10,44) : à retester
  sur plus d'origines quand la contrainte des 10 ans sera levée.
