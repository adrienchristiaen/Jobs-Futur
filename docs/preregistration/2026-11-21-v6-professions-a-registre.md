# Pré-enregistrement — v6 : professions suivies par un registre officiel

Rédigé le 2026-11-21, avant tout calcul de projection pour ces professions.
Tag : `prereg-2026-11-21-v6`.

## Pourquoi
Même au niveau des 225 sous-familles, des métiers aux avenirs différents restent ensemble
(kinés et orthophonistes dans V3X80 ; avocats et juristes d'entreprise dans L5X91). Certaines
professions ont un registre officiel qui donne leur effectif exact chaque année.

## Données
- Fichier `data/professions/registre.json`, rempli à la main depuis les publications
  officielles, une source citée par profession (lien, date de consultation, tableau utilisé).
- Avocats : ministère de la Justice (DACS), inscrits au 1er janvier, 2000–2024
  (Infostat 109 pour 2000–2010, statistiques annuelles 2014 et 2024 pour la suite).
- Santé : DREES (RPPS / Adeli), quand les fichiers seront disponibles ; mêmes règles.
- Convention : l'effectif au 1er janvier de l'année N est rattaché à l'année N − 1 de la
  Dares (moyenne annuelle), soit la fin de l'année précédente.
- Seules les années communes avec la Dares (2004–2024) servent au test.

## Ce qu'on teste
Pour chaque profession, sa sous-famille Dares est coupée en deux : la profession et « le reste
de la sous-famille ». Si le registre dépasse la sous-famille une seule année, la profession est
écartée du test et affichée sans projection (définitions incompatibles).
- **B « part dans la sous-famille »** : modèle des sous-familles (v5b) pour la sous-famille,
  puis part de la profession à la dernière année connue, zone de la tendance propre.
- **A « tendance propre »** : modèle publié v3 appliqué directement à la profession.
Erreur, couverture et score d'intervalle calculés **sur les professions seulement**, horizons
5, 10 et 15 ans, toutes origines communes, `data_lag=1`, toutes professions regroupées.

## Règle de décision (figée)
A est adopté seulement si : erreur strictement plus petite que B, score d'intervalle pas plus
grand, couverture de A entre 70 et 90 %. Sinon B. Moins de 5 essais : B par défaut.
Le test est relancé quand une profession est ajoutée ; le résultat affiché est toujours le
dernier, avec la liste des professions incluses.

## Affichage (quel que soit le résultat)
- Effectifs du registre, année par année, avec la source.
- Mode d'exercice (libéral, salarié…) et ce qui fait varier le métier (marché, tarifs de la
  Sécurité sociale, budget public), tels que donnés par la source.
- Projection officielle quand elle existe, à côté de la nôtre, jamais mélangée.
- « Ce que disent les études » : chaque étude lue, citée et datée.
