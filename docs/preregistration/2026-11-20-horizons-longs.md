# Pré-enregistrement — peut-on afficher un chiffre au-delà de 2030 ?

Rédigé le 2026-11-20, avant tout calcul. Tag : `prereg-2026-11-20-horizons-longs`.

## Question
La projection du site (tendance amortie, φ = 0,8, 5 ans d'historique, fourchette à 80 %) a été
testée à 5 ans. Garde-t-elle un intérêt à 10 et 15 ans, c'est-à-dire pour 2035 et 2040 ?

## Données
- Dares, séries FAP 2009 d'époque, 1983–2013 (moyennes sur 3 ans centrées).
- Dares, séries FAP 2021, 2004–2024 (rétropolées).
- Délai d'information de 1 an dans les deux cas (`data_lag = 1`), comme les tests précédents.

## Protocole
- Horizons h = 5 (référence), 10 et 15 ans après l'origine.
- Toutes les origines possibles : cible dans la série, et au moins une fenêtre passée de
  6 ans (5 + 1 de délai) avant la date connue pour calibrer la fourchette.
- Fourchette au-delà de la fenêtre de calibrage : erreurs passées à 6 ans, élargies d'un facteur
  (horizon / 6)^p. **Loi principale : p = 0,5** (racine carrée), fixée ici. La loi linéaire
  (p = 1) est rapportée à titre d'information seulement.
- Pour la série FAP 2021, aucune fourchette n'est calibrable à 10 ans ou plus (trop courte) :
  seuls la justesse et le classement y sont mesurés.
- Les origines se chevauchent : les résultats ne sont pas indépendants. On le dit.

## Règle d'affichage, par horizon (toutes séries réunies)
Un chiffre (projection + fourchette) n'est affiché pour l'horizon h que si **toutes** ces
conditions tiennent :
1. la projection bat « rien ne change » (naïf) sur au moins 2 origines sur 3 ;
2. le classement des métiers est meilleur que le hasard (corrélation de rang moyenne > 0) ;
3. la fourchette (loi principale) contient la valeur réelle entre 70 % et 90 % des fois en
   moyenne ;
4. la fourchette reste utile : pour le métier médian, le haut ne dépasse pas 2 fois le bas.

Sinon, le site n'affiche pas de chiffre pour cet horizon, seulement des scénarios et ce qui est
quasi certain (les départs en fin de carrière).
