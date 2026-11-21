# Pré-enregistrement — améliorations v2 de la projection

Rédigé le 2026-11-21, avant tout calcul sur ces candidats. Tag : `prereg-2026-11-21-ameliorations-v2`.
Code des candidats : `src/futurmetiers/domain/improvements.py`, évaluation : `src/futurmetiers/improvements_build.py`.

## Candidats (paramètres fixés ici, pas réglés sur les résultats)

| nom | projection | zone probable |
|---|---|---|
| `actuel` | tendance amortie, 5 ans, φ = 0,8 | erreurs passées au même horizon jusqu'à 6 ans, puis erreurs à 6 ans × √(h/6) |
| `zone-par-metier` | idem | erreurs à 6 ans × √(h/6) × instabilité relative du métier (écart-type des variations annuelles sur 10 ans ÷ médiane des métiers, borné entre 0,5 et 2,5) ; jamais sous 1 pour les métiers publics (codes P, V, W, T2A, T2B) |
| `retrecissement` | tendance amortie dont la pente est rapprochée de celle du domaine (première lettre du code) : poids τ² / (τ² + bruit), τ² estimé par les moments et jamais sous la moitié de la dispersion observée, centre pondéré par la précision | comme `actuel` |
| `retrecissement+zone` | comme `retrecissement` | comme `zone-par-metier` |
| `combinaison+zone` | moyenne géométrique de : part constante, tendance amortie 5 ans (φ 0,8), tendance amortie 10 ans (φ 0,9) | comme `zone-par-metier` |

Rappel : la combinaison « part constante + tendance 5 ans » a déjà été testée le 2026-11-20
et finissait à égalité avec la tendance amortie (10,54 contre 10,53).

## Données et protocole
- Séries Dares FAP 2009 (1983–2013) et FAP 2021 (2004–2024), délai d'information 1 an.
- Horizons 5, 10 et 15 ans ; toutes les origines où la cible existe et où chaque candidat
  peut calibrer sa zone. Seules les origines communes à tous les candidats sont comparées.
- Mesures, en moyenne sur toutes les origines : erreur de la projection (somme des écarts de
  parts, en points), part des vraies valeurs dans la zone (couverture), **score d'intervalle**
  (Gneiting et Raftery 2007, α = 0,2, sur le log des parts : récompense une zone étroite,
  pénalise fortement les sorties), et part des métiers « tranchés ».

## Règle d'adoption
Un candidat remplace `actuel` seulement si, toutes origines réunies :
1. son erreur moyenne de projection n'est pas plus grande ;
2. son score d'intervalle moyen est plus petit ;
3. sa couverture moyenne reste entre 70 et 90 %.
Parmi les candidats qui passent, on retient le score d'intervalle le plus bas ; à moins de 1 %
d'écart, le plus simple. Si aucun ne passe, on garde `actuel` et on publie l'échec.

## Hors test : métiers financés par l'argent public (scénarios)
Pour les enseignants, le besoin (nombre d'élèves, projections DEPP à 2035) et trois choix
budgétaires (suivre la démographie, faire comme le budget 2027 : 38 % de la baisse répercutée,
maintenir les postes) donnent des **scénarios**, pas une prévision : pas de série historique
d'élèves dans le dépôt pour les tester sur le passé. Ils sont affichés comme tels.
