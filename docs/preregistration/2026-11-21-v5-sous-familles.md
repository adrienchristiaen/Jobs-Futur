# Pré-enregistrement — v5 : descendre aux 225 sous-familles de métiers

Rédigé le 2026-11-21, avant tout calcul de projection à ce niveau. Tag : `prereg-2026-11-21-v5`.

## Pourquoi
Les 86 familles mélangent des métiers aux avenirs différents (ex. juristes et cadres RH dans
L5X ; kinés, orthophonistes et autres rééducateurs dans V3X). La Dares publie les mêmes
séries 2004–2024 pour 225 sous-familles (codes à 5 caractères, ex. L5X91 « Juristes et
avocats »). Seul ce comptage a été regardé avant ce texte : 224 à 227 sous-familles selon
l'année, leur somme couvre 99,97 % de l'emploi, 75 comptent moins de 50 000 personnes en 2024,
23 familles n'ont qu'une sous-famille.

## Données
Dares FAP 2021, 2004–2024, niveau sous-famille, `data_lag=1`. Les anciennes séries FAP 2009
n'existent qu'au niveau des familles : pas de test sur données jamais vues à ce niveau
(limite affichée sur le site).

## Deux candidats, mêmes origines
- **A « tendance propre »** : le modèle publié v3 appliqué directement aux sous-familles.
- **B « part dans la famille »** : le modèle publié v3 projette la famille (somme de ses
  sous-familles) ; chaque sous-famille garde sa part dans la famille à la dernière année
  connue (zone probable mise à la même échelle).
Horizons 5, 10 et 15 ans, toutes les origines où les deux candidats peuvent tourner.

## Règle de décision (figée)
A est adopté seulement si, en moyenne sur les mêmes essais : erreur strictement plus petite
que B, score d'intervalle pas plus grand, et couverture de A entre 70 et 90 %.
Sinon B est utilisé. Si moins de 3 essais sont possibles, B est utilisé par défaut.
La couverture du candidat retenu est publiée ; si elle sort de 70–90 %, le site le dit.

## Affichage (quel que soit le résultat)
- Une fiche famille liste ses sous-familles quand elle en a au moins deux : effectif 2024,
  évolution 2004–2024, projection du candidat retenu.
- Même règle de fragilité qu'aux familles (moins de 50 000 personnes ou saut de plus de 15 %
  sur un an dans les 10 dernières années) : pas de verdict, mention « chiffres fragiles ».
- La recherche par intitulé de poste mène à la sous-famille quand le lien ROME → sous-famille
  existe.

## Additif v5b (rédigé après le test v5, avant tout calcul de v5b) — tag `prereg-2026-11-21-v5b`
Constat v5 : B retenu (erreur 14,01 contre 14,20, 4 essais à 5 ans), mais sa zone ne couvre
que 59 % des cas : elle ignore que la part d'une sous-famille dans sa famille bouge aussi.
Candidat **B+zone** : centre de B ; zone de A (rapports bas/centre et haut/centre de A appliqués
au centre de B). Mêmes essais. Adopté seulement si : couverture entre 70 et 90 % et score
d'intervalle plus petit que B. Sinon B reste, avec sa couverture de 59 % affichée.
